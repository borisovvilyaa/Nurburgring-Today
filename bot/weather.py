from __future__ import annotations

import html
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from bot.config import TIMEZONE
from bot.i18n import t

logger = logging.getLogger("nurburgring_bot.weather")


@dataclass
class WeatherInfo:
    """Normalized weather data used for display and track condition estimation."""

    temperature_c: float
    condition: str
    condition_main: str
    humidity: float
    wind_speed: float
    rain_last_hour_mm: float


@dataclass
class ForecastSlot:
    at: datetime
    temperature_c: float
    condition: str
    condition_main: str
    rain_mm: float


def normalize_weather(raw: dict[str, Any] | None) -> WeatherInfo | None:
    if raw is None:
        return None

    try:
        main = raw.get("main", {})
        weather_list = raw.get("weather", [])
        wind = raw.get("wind", {})
        rain = raw.get("rain", {})

        condition_main = weather_list[0].get("main", "Unknown") if weather_list else "Unknown"
        condition_desc = (
            weather_list[0].get("description", "unknown") if weather_list else "unknown"
        )

        return WeatherInfo(
            temperature_c=float(main.get("temp", 0.0)),
            condition=condition_desc,
            condition_main=condition_main,
            humidity=float(main.get("humidity", 0.0)),
            wind_speed=float(wind.get("speed", 0.0)),
            rain_last_hour_mm=float(rain.get("1h", 0.0)),
        )
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        logger.error("Failed to normalize weather data: %s", exc)
        return None


def normalize_forecast(raw: dict[str, Any] | None, limit: int = 8) -> list[ForecastSlot]:
    """Parse OWM 5-day/3-hour forecast JSON into upcoming slots."""
    if not raw:
        return []
    slots: list[ForecastSlot] = []
    try:
        for item in raw.get("list", [])[:limit]:
            weather_list = item.get("weather", [])
            main = item.get("main", {})
            rain = item.get("rain", {}) or {}
            condition_main = weather_list[0].get("main", "Unknown") if weather_list else "Unknown"
            condition_desc = (
                weather_list[0].get("description", "unknown") if weather_list else "unknown"
            )
            ts = int(item.get("dt", 0))
            at = datetime.fromtimestamp(ts, tz=TIMEZONE)
            slots.append(
                ForecastSlot(
                    at=at,
                    temperature_c=float(main.get("temp", 0.0)),
                    condition=condition_desc,
                    condition_main=condition_main,
                    rain_mm=float(rain.get("3h", 0.0)),
                )
            )
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        logger.error("Failed to normalize forecast data: %s", exc)
        return []
    return slots


def estimate_track_condition(weather: WeatherInfo | None, lang: str | None = "en") -> str:
    if weather is None:
        return t(lang, "condition_unknown")

    if weather.rain_last_hour_mm >= 1.0 or weather.condition_main in ("Thunderstorm", "Rain"):
        return t(lang, "condition_wet")

    if weather.rain_last_hour_mm > 0.0 or weather.condition_main == "Drizzle":
        return t(lang, "condition_damp")

    return t(lang, "condition_dry")


def weather_emoji(condition_main: str) -> str:
    mapping = {
        "Clear": "☀️",
        "Clouds": "☁️",
        "Rain": "🌧",
        "Drizzle": "🌦",
        "Thunderstorm": "⛈",
        "Snow": "❄️",
        "Mist": "🌫",
        "Fog": "🌫",
    }
    return mapping.get(condition_main, "🌡")


def format_weather_block(
    weather: WeatherInfo | None,
    weather_stale: bool,
    lang: str | None = "en",
) -> str:
    if weather is None:
        return t(lang, "weather_unavailable")

    emoji = weather_emoji(weather.condition_main)
    condition_escaped = html.escape(weather.condition)
    lines = [
        t(lang, "weather_title"),
        f"{emoji} {weather.temperature_c:.0f}°C, {condition_escaped}",
        t(lang, "humidity_wind", humidity=weather.humidity, wind=weather.wind_speed),
        t(
            lang,
            "track_condition",
            condition=estimate_track_condition(weather, lang),
        ),
    ]
    if weather_stale:
        lines.append(t(lang, "weather_stale"))
    return "\n".join(lines)


def format_forecast_block(slots: list[ForecastSlot], lang: str | None = "en") -> str:
    lines = [t(lang, "forecast_title")]
    if not slots:
        lines.append(t(lang, "forecast_empty"))
        return "\n".join(lines)
    for slot in slots:
        emoji = weather_emoji(slot.condition_main)
        when = slot.at.strftime("%H:%M")
        rain = f", 🌧 {slot.rain_mm:.1f}mm" if slot.rain_mm > 0 else ""
        lines.append(
            f"{when}  {emoji} {slot.temperature_c:.0f}°C, {html.escape(slot.condition)}{rain}"
        )
    return "\n".join(lines)
