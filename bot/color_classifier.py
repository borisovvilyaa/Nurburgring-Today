# color_classifier.py
"""
Universal pit-lane status color classifier.

Detects the colored status frame (green/yellow/red/black) regardless of
where it sits in the photo. A candidate color is only accepted as the
frame color if it forms a rectangle that spans most of the image (width
and height), which distinguishes an actual border frame from a smaller
patch of that color inside the on-screen content. A small morphological
closing step bridges gaps caused by sun glare/reflections on the frame.
If no color qualifies, the frame is classified as black.
"""

import cv2
import numpy as np
from dataclasses import dataclass, field


@dataclass
class HSVRange:
    # OpenCV HSV scale: H 0-179, S 0-255, V 0-255
    lower: tuple
    upper: tuple

    def as_arrays(self):
        return np.array(self.lower, dtype=np.uint8), np.array(self.upper, dtype=np.uint8)


@dataclass
class ColorThresholds:
    green: HSVRange = field(default_factory=lambda: HSVRange((35, 60, 60), (85, 255, 255)))
    yellow: HSVRange = field(default_factory=lambda: HSVRange((20, 60, 60), (35, 255, 255)))
    # Upper hue bound widened to tolerate sun-glare color shift on the red frame
    red_low: HSVRange = field(default_factory=lambda: HSVRange((0, 60, 60), (12, 255, 255)))
    red_high: HSVRange = field(default_factory=lambda: HSVRange((170, 60, 60), (180, 255, 255)))


class UniversalColorClassifier:
    """Classifies the dominant frame color (green/yellow/red/black)."""

    def __init__(
        self,
        thresholds: ColorThresholds = None,
        min_span_ratio: float = 0.65,
        min_pixel_ratio: float = 0.02,
        close_kernel_size: int = 5,
    ):
        self.thresholds = thresholds or ColorThresholds()
        self.min_span_ratio = min_span_ratio
        self.min_pixel_ratio = min_pixel_ratio
        self._kernel = np.ones((close_kernel_size, close_kernel_size), np.uint8)

    def _mask_stats(self, mask: np.ndarray, img_w: int, img_h: int) -> dict:
        pixel_ratio = float(np.count_nonzero(mask)) / mask.size

        closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self._kernel)
        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            return {"pixel_ratio": pixel_ratio, "width_ratio": 0.0, "height_ratio": 0.0}

        largest = max(contours, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(largest)
        return {
            "pixel_ratio": pixel_ratio,
            "width_ratio": w / img_w,
            "height_ratio": h / img_h,
        }

    def classify(self, frame_bgr: np.ndarray) -> str:
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        img_h, img_w = frame_bgr.shape[:2]
        t = self.thresholds

        raw_masks = {
            "green": cv2.inRange(hsv, *t.green.as_arrays()),
            "yellow": cv2.inRange(hsv, *t.yellow.as_arrays()),
            "red": cv2.bitwise_or(
                cv2.inRange(hsv, *t.red_low.as_arrays()),
                cv2.inRange(hsv, *t.red_high.as_arrays()),
            ),
        }

        stats = {color: self._mask_stats(mask, img_w, img_h) for color, mask in raw_masks.items()}

        candidates = {
            color: s["pixel_ratio"]
            for color, s in stats.items()
            if s["width_ratio"] >= self.min_span_ratio
            and s["height_ratio"] >= self.min_span_ratio
            and s["pixel_ratio"] >= self.min_pixel_ratio
        }

        if not candidates:
            return "black"

        return max(candidates, key=candidates.get)