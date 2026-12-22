from __future__ import annotations

import os
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.environ.get("BOT_TOKEN", "")
RING_PROXY_URL: str = os.environ.get(
    "RING_PROXY_URL",
)
OPENWEATHER_API_KEY: str = os.environ.get("OPENWEATHER_API_KEY", "")
LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
LOG_FILE: str = os.environ.get("LOG_FILE", "bot.log")

SQLITE_PATH: str = os.environ.get("SQLITE_PATH", "./bot.db")
BOT_MODE: str = os.environ.get("BOT_MODE", "polling").lower()  # polling | webhook
WEBHOOK_URL: str = os.environ.get("WEBHOOK_URL", "")
WEBHOOK_PATH: str = os.environ.get("WEBHOOK_PATH", "/webhook")
PORT: int = int(os.environ.get("PORT", "8080"))
METRICS_PORT: int | None = (
    int(os.environ["METRICS_PORT"]) if os.environ.get("METRICS_PORT") else None
)
RATE_LIMIT_SECONDS: float = float(os.environ.get("RATE_LIMIT_SECONDS", "2.0"))
NOTIFY_POLL_SECONDS: int = int(os.environ.get("NOTIFY_POLL_SECONDS", "90"))

_admin_raw = os.environ.get("ADMIN_CHAT_IDS", "")
ADMIN_CHAT_IDS: set[int] = {
    int(part.strip()) for part in _admin_raw.split(",") if part.strip().isdigit()
}

TIMEZONE = ZoneInfo("Europe/Berlin")
WEEKLY_DAYS: int = 7

NURBURG_LAT: float = 50.3330
NURBURG_LON: float = 6.9472

RING_CACHE_TTL_SECONDS: int = 90
WEATHER_CACHE_TTL_SECONDS: int = 24 * 60 * 60
FORECAST_CACHE_TTL_SECONDS: int = 3 * 60 * 60
PANORAMA_CACHE_TTL_SECONDS: int = int(
    os.environ.get("PANORAMA_CACHE_TTL_SECONDS", "60")
)
PANORAMA_URL: str = os.environ.get(
    "PANORAMA_URL",
    "https://panorama.nuerburgring.de/nordschleife-start",
)
CHROME_BINARY: str = os.environ.get("CHROME_BINARY", "")

TRACK_NORDSCHLEIFE: str = "nordschleife"
TRACK_GP: str = "ring_kartbahn"

TRACK_LABELS: dict[str, str] = {
    TRACK_NORDSCHLEIFE: "Nordschleife",
    TRACK_GP: "GP-Strecke",
}

DIVIDER: str = "━━━━━━━━━━━━━━━━━━━"

SUPPORTED_LANGUAGES: tuple[str, ...] = ("en", "ru", "uk", "de")
DEFAULT_LANGUAGE: str = "en"
