# panorama.py
from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
import time
from collections import Counter
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from bot.config import (
    CHROME_BINARY,
    PANORAMA_CACHE_TTL_SECONDS,
    PANORAMA_URL,
)
from bot.color_classifier import UniversalColorClassifier

logger = logging.getLogger("nurburgring_bot.panorama")

ACTIONS_PATH = Path(__file__).resolve().parent / "data" / "recorded_actions.json"

MAX_PANORAMA_WAIT_SECONDS = 4
PANORAMA_POLL_INTERVAL_SECONDS = 0.15
FINAL_WAIT_SECONDS = 0.6
WINDOW_WIDTH = 1920
WINDOW_HEIGHT = 1080
REPLAY_SPEED_MULTIPLIER = 6.0

MIN_MOVE_DISTANCE = 12

MAX_STEP_DELAY_MS = 40
MIN_STEP_DELAY_MS = 4

WHEEL_COALESCE_WINDOW_MS = 15.0

REPLAY_PROGRESS_LOG_INTERVAL = 1000

CAPTURE_TIMEOUT_SECONDS = 90

PAGE_LOAD_TIMEOUT_SECONDS = 30

ROTATION_RESET_WAIT_SECONDS = 0.5
ROTATION_BUTTON_SELECTOR = ".rotation.hovering .ro-button, .rotation .ro-button, .ro-button"
ROTATION_BUTTON_WAIT_SECONDS = 3
ROTATION_BUTTON_POLL_INTERVAL_SECONDS = 0.15
TIME_CROP_BOX = (855, 1015, 1065, 1047)
PIT_CROP_BOX = (255, 376, 352, 430)  # PIT IN board (car numbers) crop coordinates
PANORAMA_READY_SELECTORS = ["canvas", ".spot", ".pnlm-container", "#panorama"]

PANORAMA_LOADING_TEXT = "Loading panorama"
PANORAMA_LOADING_WAIT_SECONDS = 8
PANORAMA_LOADING_POLL_INTERVAL_SECONDS = 0.15

PANORAMA_LOADING_CHECK_SCRIPT = """
    const text = arguments[0];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
        if (node.nodeValue && node.nodeValue.includes(text)) {
            const el = node.parentElement;
            if (el && el.offsetParent !== null) {
                return false;
            }
        }
    }
    return true;
"""

# Site uses the PANOMAX viewer; readiness is determined via canvas #pano-display
PANOMAX_READY_SCRIPT = """
    const canvas = document.querySelector('#pano-display');

    if (!canvas) {
        return false;
    }

    const rect = canvas.getBoundingClientRect();

    return (
        rect.width > 500 &&
        rect.height > 300 &&
        canvas.width > 500 &&
        canvas.height > 300
    );
"""

PANOMAX_READY_TIMEOUT_SECONDS = 30.0
PANOMAX_READY_POLL_INTERVAL_SECONDS = 0.25

CHROMEDRIVER_BINARY = os.environ.get("CHROMEDRIVER_BINARY", "")

_classifier = UniversalColorClassifier()


@dataclass(frozen=True)
class TrackShots:
    full: bytes
    time: bytes
    pit: bytes
    pit_color: str


_lock = asyncio.Lock()
_cached: TrackShots | None = None
_cached_at: float = 0.0

_active_driver: webdriver.Chrome | None = None
_active_driver_lock = threading.Lock()

_cancel_event = threading.Event()


def load_recorded_actions(path: Path) -> list:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def describe_actions(actions: list) -> Counter:
    return Counter(action["type"] for action in actions)


def simplify_actions(actions: list, min_move_distance: float) -> list:
    simplified = []
    last_move_x = None
    last_move_y = None

    for action in actions:
        if action["type"] != "mousemove":
            simplified.append(action)
            last_move_x = action["clientX"]
            last_move_y = action["clientY"]
            continue

        x = action["clientX"]
        y = action["clientY"]

        if last_move_x is None or last_move_y is None:
            simplified.append(action)
            last_move_x = x
            last_move_y = y
            continue

        distance = ((x - last_move_x) ** 2 + (y - last_move_y) ** 2) ** 0.5
        if distance >= min_move_distance:
            simplified.append(action)
            last_move_x = x
            last_move_y = y

    return simplified


def coalesce_wheel_events(actions: list, window_ms: float) -> list:
    result = []
    pending = None

    def flush():
        if pending is not None:
            result.append(pending)

    for action in actions:
        if action["type"] != "wheel":
            flush()
            pending = None
            result.append(action)
            continue

        if pending is None:
            pending = dict(action)
            continue

        gap = action["time"] - pending["time"]
        if gap <= window_ms:
            pending["deltaX"] = pending.get("deltaX", 0) + action.get("deltaX", 0)
            pending["deltaY"] = pending.get("deltaY", 0) + action.get("deltaY", 0)
            pending["time"] = action["time"]
            pending["clientX"] = action["clientX"]
            pending["clientY"] = action["clientY"]
        else:
            result.append(pending)
            pending = dict(action)

    if pending is not None:
        result.append(pending)

    return result


def compress_timing(actions: list, min_delay_ms: float, max_delay_ms: float) -> list:
    compressed = []
    last_original_time = None
    new_time = 0.0

    for action in actions:
        original_time = action["time"]

        if last_original_time is None:
            delay = 0.0
        else:
            delay = original_time - last_original_time
            delay = max(min_delay_ms, min(delay, max_delay_ms))

        new_time += delay
        new_action = dict(action)
        new_action["time"] = new_time
        compressed.append(new_action)
        last_original_time = original_time

    return compressed


def wait_for_panamax_ready(driver, timeout: float = PANOMAX_READY_TIMEOUT_SECONDS) -> bool:
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        if _cancel_event.is_set():
            return False

        try:
            if driver.execute_script(PANOMAX_READY_SCRIPT):
                return True
        except Exception:
            pass

        time.sleep(PANOMAX_READY_POLL_INTERVAL_SECONDS)

    return False


def force_fixed_viewport(driver, width: int, height: int) -> None:
    driver.set_window_size(width, height)
    try:
        driver.execute_cdp_cmd(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": width,
                "height": height,
                "deviceScaleFactor": 1,
                "mobile": False,
            },
        )
    except Exception as exc:
        logger.warning("PANORAMA: failed to force viewport via CDP: %s", exc)


def normalize_screenshot_size(png_bytes: bytes, width: int, height: int) -> bytes:
    image = Image.open(BytesIO(png_bytes)).convert("RGB")
    if image.size == (width, height):
        return png_bytes

    canvas = Image.new("RGB", (width, height), (0, 0, 0))
    crop_box = (0, 0, min(image.width, width), min(image.height, height))
    canvas.paste(image.crop(crop_box), (0, 0))

    buf = BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()


def wait_for_panorama_ready(driver, selectors: list, timeout: float, poll_interval: float) -> None:
    script = """
        const selectors = arguments[0];
        for (const sel of selectors) {
            if (document.querySelector(sel)) {
                return true;
            }
        }
        return false;
    """

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _cancel_event.is_set():
            return
        try:
            if driver.execute_script(script, selectors):
                return
        except Exception:
            pass
        time.sleep(poll_interval)


def wait_for_panorama_loading_finished(driver, timeout: float, poll_interval: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _cancel_event.is_set():
            return False
        try:
            if driver.execute_script(PANORAMA_LOADING_CHECK_SCRIPT, PANORAMA_LOADING_TEXT):
                return True
        except Exception:
            pass
        time.sleep(poll_interval)
    return False


def wait_for_rotation_button(driver, selector: str, timeout: float, poll_interval: float) -> bool:
    script = """
        const selector = arguments[0];
        return document.querySelector(selector) !== null;
    """

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _cancel_event.is_set():
            return False
        try:
            if driver.execute_script(script, selector):
                return True
        except Exception:
            pass
        time.sleep(poll_interval)

    return False


def reset_rotation_to_default(driver, selector: str, wait_seconds: float) -> None:
    script = """
        const selector = arguments[0];
        const btn = document.querySelector(selector);
        if (btn) {
            btn.click();
            return true;
        }
        return false;
    """

    button_present = wait_for_rotation_button(
        driver,
        selector,
        ROTATION_BUTTON_WAIT_SECONDS,
        ROTATION_BUTTON_POLL_INTERVAL_SECONDS,
    )

    if not button_present:
        logger.warning("Rotation reset button did not appear in time: %s", selector)
        return

    try:
        driver.execute_script(script, selector)
    except Exception as exc:
        logger.warning("Failed to click rotation reset button: %s", exc)

    time.sleep(wait_seconds)


def hide_hotspot_tooltips(driver) -> None:
    driver.execute_script(
        """
        const style = document.createElement('style');
        style.id = 'hide-hotspots-style';
        style.textContent = `
            .spot .label,
            .spot .bubble-container,
            .spot .bubble,
            .spot-pole {
                display: none !important;
                visibility: hidden !important;
            }
            .spot {
                pointer-events: none !important;
            }
        `;
        document.head.appendChild(style);
        """
    )


def dispatch_wheel_event(driver, x: int, y: int, delta_x: float, delta_y: float) -> None:
    driver.execute_cdp_cmd(
        "Input.dispatchMouseEvent",
        {
            "type": "mouseWheel",
            "x": x,
            "y": y,
            "deltaX": delta_x,
            "deltaY": delta_y,
            "pointerType": "mouse",
        },
    )


def dispatch_mouse_event(driver, event_type: str, x: int, y: int, button: str = "left") -> None:
    driver.execute_cdp_cmd(
        "Input.dispatchMouseEvent",
        {
            "type": event_type,
            "x": x,
            "y": y,
            "button": button,
            "buttons": 1 if event_type != "mouseReleased" else 0,
            "clickCount": 1,
            "pointerType": "mouse",
        },
    )


def get_panorama_rect(driver) -> dict:
    script = """
        const canvas = document.querySelector('#pano-display');
        if (!canvas) return null;

        const r = canvas.getBoundingClientRect();

        return {
            left: r.left,
            top: r.top,
            width: r.width,
            height: r.height
        };
    """

    rect = driver.execute_script(script)

    if not rect:
        raise RuntimeError("PANOMAX canvas #pano-display not found")

    return rect


def replay_actions(
    driver,
    actions: list,
    speed_multiplier: float,
    canvas_rect: dict,
) -> None:
    last_time = 0.0
    total = len(actions)

    canvas_left = canvas_rect["left"]
    canvas_top = canvas_rect["top"]
    canvas_width = canvas_rect["width"]
    canvas_height = canvas_rect["height"]

    for index, action in enumerate(actions, start=1):
        if _cancel_event.is_set():
            logger.warning(
                "PANORAMA: replay cancelled at action %d/%d (capture timed out)",
                index,
                total,
            )
            return

        delay_ms = (action["time"] - last_time) / speed_multiplier
        if delay_ms > 0:
            time.sleep(delay_ms / 1000.0)
        last_time = action["time"]

        old_x = float(action["clientX"])
        old_y = float(action["clientY"])

        x = int(canvas_left + (old_x / WINDOW_WIDTH) * canvas_width)
        y = int(canvas_top + (old_y / WINDOW_HEIGHT) * canvas_height)

        x = max(int(canvas_left), min(x, int(canvas_left + canvas_width - 1)))
        y = max(int(canvas_top), min(y, int(canvas_top + canvas_height - 1)))

        if action["type"] == "wheel":
            dispatch_wheel_event(driver, x, y, action["deltaX"], action["deltaY"])
        elif action["type"] == "mousedown":
            dispatch_mouse_event(driver, "mousePressed", x, y)
        elif action["type"] == "mousemove":
            dispatch_mouse_event(driver, "mouseMoved", x, y)
        elif action["type"] == "mouseup":
            dispatch_mouse_event(driver, "mouseReleased", x, y)

        if index % REPLAY_PROGRESS_LOG_INTERVAL == 0:
            logger.info("PANORAMA: replay progress %d/%d", index, total)


def classify_pit_color(pit_png: bytes) -> str:
    # Decode the pit crop PNG and classify its status frame color
    array = np.frombuffer(pit_png, dtype=np.uint8)
    frame_bgr = cv2.imdecode(array, cv2.IMREAD_COLOR)
    return _classifier.classify(frame_bgr)


def crop_track_shots(full_png: bytes) -> tuple[bytes, bytes, str]:
    full_image = Image.open(BytesIO(full_png))

    time_buf = BytesIO()
    full_image.crop(TIME_CROP_BOX).save(time_buf, format="PNG")
    time_png = time_buf.getvalue()

    pit_buf = BytesIO()
    full_image.crop(PIT_CROP_BOX).save(pit_buf, format="PNG")
    pit_png = pit_buf.getvalue()

    pit_color = classify_pit_color(pit_png)

    return time_png, pit_png, pit_color


def build_chrome_options() -> Options:
    chrome_options = Options()
    chrome_options.page_load_strategy = "eager"
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-background-timer-throttling")
    chrome_options.add_argument("--disable-backgrounding-occluded-windows")
    chrome_options.add_argument("--disable-renderer-backgrounding")
    chrome_options.add_argument("--disable-features=TranslateUI")
    chrome_options.add_argument("--no-first-run")
    chrome_options.add_argument("--no-default-browser-check")
    chrome_options.add_argument(f"--window-size={WINDOW_WIDTH},{WINDOW_HEIGHT}")
    if CHROME_BINARY:
        chrome_options.binary_location = CHROME_BINARY
    return chrome_options


def build_chrome_service() -> Service:
    if CHROMEDRIVER_BINARY:
        return Service(executable_path=CHROMEDRIVER_BINARY)

    logger.warning(
        "PANORAMA: CHROMEDRIVER_BINARY is not set - falling back to Selenium "
        "Manager auto-resolution, which requires outbound network access "
        "and may stall for a long time in restricted environments"
    )
    return Service()


def _register_active_driver(driver: webdriver.Chrome | None) -> None:
    global _active_driver
    with _active_driver_lock:
        _active_driver = driver


def force_quit_active_driver() -> None:
    global _active_driver

    _cancel_event.set()

    with _active_driver_lock:
        driver = _active_driver
        _active_driver = None

    if driver is not None:
        try:
            driver.quit()
            logger.warning("Force-quit stalled Chrome driver after capture timeout")
        except Exception as exc:
            logger.warning("Failed to force-quit stalled Chrome driver: %s", exc)


def capture_track_shots_sync() -> TrackShots:
    capture_started = time.monotonic()
    _cancel_event.clear()

    chrome_options = build_chrome_options()
    service = build_chrome_service()

    logger.info("PANORAMA: starting Chrome")
    driver = webdriver.Chrome(service=service, options=chrome_options)
    _register_active_driver(driver)

    try:
        force_fixed_viewport(driver, WINDOW_WIDTH, WINDOW_HEIGHT)
        driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT_SECONDS)

        driver.get(PANORAMA_URL)

        panomax_ready = wait_for_panamax_ready(
            driver,
            timeout=PANOMAX_READY_TIMEOUT_SECONDS,
        )
        logger.info("PANORAMA: PANOMAX ready=%s", panomax_ready)

        if not panomax_ready:
            raise RuntimeError(
                "PANOMAX viewer did not initialize: #pano-display is not ready"
            )

        wait_for_panorama_ready(
            driver,
            PANORAMA_READY_SELECTORS,
            MAX_PANORAMA_WAIT_SECONDS,
            PANORAMA_POLL_INTERVAL_SECONDS,
        )

        initial_loading_finished = wait_for_panorama_loading_finished(
            driver,
            PANORAMA_LOADING_WAIT_SECONDS,
            PANORAMA_LOADING_POLL_INTERVAL_SECONDS,
        )
        if not initial_loading_finished:
            logger.warning(
                "PANORAMA: 'Loading panorama...' still visible before replay "
                "after %.1fs, proceeding anyway",
                PANORAMA_LOADING_WAIT_SECONDS,
            )

        hide_hotspot_tooltips(driver)
        reset_rotation_to_default(
            driver, ROTATION_BUTTON_SELECTOR, ROTATION_RESET_WAIT_SECONDS
        )

        if _cancel_event.is_set():
            raise RuntimeError("PANORAMA: capture cancelled before replay started")

        actions = load_recorded_actions(ACTIONS_PATH)
        counts = describe_actions(actions)
        logger.info(
            "PANORAMA: loaded %d actions (mousemove=%d, mousedown=%d, "
            "mouseup=%d, wheel=%d)",
            len(actions),
            counts.get("mousemove", 0),
            counts.get("mousedown", 0),
            counts.get("mouseup", 0),
            counts.get("wheel", 0),
        )

        actions = simplify_actions(actions, MIN_MOVE_DISTANCE)
        actions = coalesce_wheel_events(actions, WHEEL_COALESCE_WINDOW_MS)
        actions = compress_timing(actions, MIN_STEP_DELAY_MS, MAX_STEP_DELAY_MS)

        canvas_rect = get_panorama_rect(driver)

        replay_started = time.monotonic()
        logger.info("PANORAMA: replay started (%d actions)", len(actions))
        replay_actions(driver, actions, REPLAY_SPEED_MULTIPLIER, canvas_rect)
        logger.info(
            "PANORAMA: replay finished in %.2fs",
            time.monotonic() - replay_started,
        )

        hide_hotspot_tooltips(driver)
        time.sleep(FINAL_WAIT_SECONDS)

        final_loading_finished = wait_for_panorama_loading_finished(
            driver,
            PANORAMA_LOADING_WAIT_SECONDS,
            PANORAMA_LOADING_POLL_INTERVAL_SECONDS,
        )
        if not final_loading_finished:
            logger.warning(
                "PANORAMA: 'Loading panorama...' still visible before screenshot "
                "after %.1fs, capturing anyway",
                PANORAMA_LOADING_WAIT_SECONDS,
            )

        full_png = driver.get_screenshot_as_png()
        full_png = normalize_screenshot_size(full_png, WINDOW_WIDTH, WINDOW_HEIGHT)
    finally:
        _register_active_driver(None)
        try:
            driver.quit()
        except Exception as exc:
            logger.debug("driver.quit() in finally block failed (likely already quit): %s", exc)

    time_png, pit_png, pit_color = crop_track_shots(full_png)

    logger.info(
        "PANORAMA: total capture time %.2fs, pit_color=%s",
        time.monotonic() - capture_started,
        pit_color,
    )
    return TrackShots(full=full_png, time=time_png, pit=pit_png, pit_color=pit_color)


async def capture_track_shots(*, force: bool = False) -> TrackShots:
    global _cached, _cached_at

    async with _lock:
        now = time.monotonic()
        if (
            not force
            and _cached is not None
            and (now - _cached_at) < PANORAMA_CACHE_TTL_SECONDS
        ):
            logger.info("Returning cached Nordschleife panorama shots")
            return _cached

        logger.info("Capturing live Nordschleife panorama")
        try:
            shots = await asyncio.wait_for(
                asyncio.to_thread(capture_track_shots_sync),
                timeout=CAPTURE_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            logger.error(
                "Nordschleife panorama capture timed out after %.1fs",
                CAPTURE_TIMEOUT_SECONDS,
            )
            force_quit_active_driver()
            raise

        _cached = shots
        _cached_at = time.monotonic()
        return shots