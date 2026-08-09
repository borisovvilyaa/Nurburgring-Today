from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx
from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter

from bot.config import NOTIFY_POLL_SECONDS, TRACK_GP, TRACK_NORDSCHLEIFE
from bot.http_fetch import fetch_ring_data
from bot.i18n import t, track_label
from bot.metrics import metrics
from bot.schedule import format_periods, snapshot_today_state
from bot.storage import Storage, TrackState

logger = logging.getLogger("nurburgring_bot.notify")

TRACKS = (TRACK_NORDSCHLEIFE, TRACK_GP)


def _states_equal(
    previous: TrackState | None,
    opened: bool,
    status: str | None,
    periods: list[dict[str, Any]],
) -> bool:
    if previous is None:
        return False
    return (
        previous.opened == opened
        and previous.status == status
        and previous.periods == periods
    )


def build_notify_text(
    track_key: str,
    opened: bool,
    status: str | None,
    periods: list[dict[str, str]],
    lang: str,
) -> str:
    label = track_label(track_key)
    if opened and status == "opened":
        return t(lang, "notify_opened", track=label, periods=format_periods(periods))
    if status == "closed":
        return t(lang, "notify_closed", track=label)
    return t(lang, "notify_changed", track=label, status=status or "unknown")


async def _send_safe(bot: Bot, chat_id: int, text: str) -> bool:
    try:
        await bot.send_message(chat_id, text)
        metrics.notify_sent += 1
        return True
    except TelegramRetryAfter as exc:
        await asyncio.sleep(exc.retry_after)
        try:
            await bot.send_message(chat_id, text)
            metrics.notify_sent += 1
            return True
        except Exception as retry_exc:
            metrics.notify_fail += 1
            logger.warning("Notify retry failed for %s: %s", chat_id, retry_exc)
            return False
    except TelegramForbiddenError:
        metrics.notify_fail += 1
        logger.info("User %s blocked the bot; skipping.", chat_id)
        return False
    except Exception as exc:
        metrics.notify_fail += 1
        logger.warning("Notify failed for %s: %s", chat_id, exc)
        return False


async def check_and_notify(
    bot: Bot,
    storage: Storage,
    http_client: httpx.AsyncClient,
) -> None:
    data, _ = await fetch_ring_data(http_client)
    if data is None:
        return

    for track_key in TRACKS:
        snap = snapshot_today_state(data, track_key)
        if snap is None:
            continue
        opened, status, periods = snap
        previous = await storage.get_track_state(track_key)

        if previous is None:
            await storage.set_track_state(track_key, opened, status, periods)
            continue

        if _states_equal(previous, opened, status, periods):
            continue

        await storage.set_track_state(track_key, opened, status, periods)
        subscribers = await storage.list_subscribers(track_key)
        logger.info(
            "Status change for %s: opened=%s status=%s → notifying %d users",
            track_key,
            opened,
            status,
            len(subscribers),
        )
        for chat_id, lang in subscribers:
            text = build_notify_text(track_key, opened, status, periods, lang)
            await _send_safe(bot, chat_id, text)
            await asyncio.sleep(0.05)


async def notify_loop(
    bot: Bot,
    storage: Storage,
    http_client: httpx.AsyncClient,
    stop_event: asyncio.Event,
    interval: int = NOTIFY_POLL_SECONDS,
) -> None:
    logger.info("Notify loop started (interval=%ss)", interval)
    while not stop_event.is_set():
        try:
            await check_and_notify(bot, storage, http_client)
        except Exception as exc:
            logger.exception("Notify loop error: %s", exc)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
    logger.info("Notify loop stopped")
