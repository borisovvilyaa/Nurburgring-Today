from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from bot.cache import TTLCache
from bot.config import (
    FORECAST_CACHE_TTL_SECONDS,
    NURBURG_LAT,
    NURBURG_LON,
    OPENWEATHER_API_KEY,
    RING_CACHE_TTL_SECONDS,
    RING_PROXY_URL,
    WEATHER_CACHE_TTL_SECONDS,
)
from bot.metrics import metrics

logger = logging.getLogger("nurburgring_bot.fetch")

ring_cache = TTLCache(RING_CACHE_TTL_SECONDS)
weather_cache = TTLCache(WEATHER_CACHE_TTL_SECONDS)
forecast_cache = TTLCache(FORECAST_CACHE_TTL_SECONDS)


async def fetch_ring_data(
    http_client: httpx.AsyncClient,
) -> tuple[dict[str, Any] | None, bool]:
    if ring_cache.is_fresh():
        entry = ring_cache.get()
        assert entry is not None
        metrics.ring_cache_hits += 1
        return entry.value, False

    metrics.ring_cache_misses += 1
    started = time.perf_counter()
    try:
        response = await http_client.get(RING_PROXY_URL)
        response.raise_for_status()
        data = response.json()
        ring_cache.set(data)
        metrics.ring_fetch_ok += 1
        metrics.record_latency("ring", time.perf_counter() - started)
        return data, False
    except (httpx.HTTPError, ValueError) as exc:
        metrics.ring_fetch_fail += 1
        metrics.record_latency("ring", time.perf_counter() - started)
        logger.error("Failed to fetch ring proxy data: %s", exc)
        stale_entry = ring_cache.get()
        if stale_entry is not None:
            logger.warning("Serving stale ring schedule data from cache.")
            return stale_entry.value, True
        return None, False


async def fetch_weather_data(
    http_client: httpx.AsyncClient,
) -> tuple[dict[str, Any] | None, bool]:
    if not OPENWEATHER_API_KEY:
        return None, False

    if weather_cache.is_fresh():
        entry = weather_cache.get()
        assert entry is not None
        metrics.weather_cache_hits += 1
        return entry.value, False

    metrics.weather_cache_misses += 1
    params = {
        "lat": NURBURG_LAT,
        "lon": NURBURG_LON,
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
        "lang": "en",
    }

    started = time.perf_counter()
    try:
        response = await http_client.get(
            "https://api.openweathermap.org/data/2.5/weather", params=params
        )
        response.raise_for_status()
        data = response.json()
        weather_cache.set(data)
        metrics.weather_fetch_ok += 1
        metrics.record_latency("weather", time.perf_counter() - started)
        logger.info("Weather data refreshed from API.")
        return data, False
    except (httpx.HTTPError, ValueError) as exc:
        metrics.weather_fetch_fail += 1
        metrics.record_latency("weather", time.perf_counter() - started)
        logger.error("Failed to fetch weather data: %s", exc)
        stale_entry = weather_cache.get()
        if stale_entry is not None:
            logger.warning("Serving stale weather data from cache.")
            return stale_entry.value, True
        return None, False


async def fetch_weather_forecast(
    http_client: httpx.AsyncClient,
) -> tuple[dict[str, Any] | None, bool]:
    """Fetch OWM 5-day / 3-hour forecast (cached separately from current weather)."""
    if not OPENWEATHER_API_KEY:
        return None, False

    if forecast_cache.is_fresh():
        entry = forecast_cache.get()
        assert entry is not None
        metrics.forecast_cache_hits += 1
        return entry.value, False

    metrics.forecast_cache_misses += 1
    params = {
        "lat": NURBURG_LAT,
        "lon": NURBURG_LON,
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
        "lang": "en",
    }

    started = time.perf_counter()
    try:
        response = await http_client.get(
            "https://api.openweathermap.org/data/2.5/forecast", params=params
        )
        response.raise_for_status()
        data = response.json()
        forecast_cache.set(data)
        metrics.forecast_fetch_ok += 1
        metrics.record_latency("forecast", time.perf_counter() - started)
        logger.info("Forecast data refreshed from API.")
        return data, False
    except (httpx.HTTPError, ValueError) as exc:
        metrics.forecast_fetch_fail += 1
        metrics.record_latency("forecast", time.perf_counter() - started)
        logger.error("Failed to fetch forecast data: %s", exc)
        stale_entry = forecast_cache.get()
        if stale_entry is not None:
            return stale_entry.value, True
        return None, False
