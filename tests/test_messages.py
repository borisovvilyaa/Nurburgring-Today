from __future__ import annotations

from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from bot.schedule import (
    build_combined_today_message,
    build_next_open_message,
    build_track_today_message,
    build_weekly_message,
)
from bot.weather import normalize_forecast, normalize_weather

TZ = ZoneInfo("Europe/Berlin")
FIXED_NOW = datetime(2026, 8, 9, 12, 0, tzinfo=TZ)


@patch("bot.schedule.datetime")
def test_build_track_today_open(mock_dt, ring_data: dict, weather_raw: dict, forecast_raw: dict) -> None:
    mock_dt.now.return_value = FIXED_NOW
    mock_dt.side_effect = lambda *a, **k: datetime(*a, **k)

    weather = normalize_weather(weather_raw)
    forecast = normalize_forecast(forecast_raw)
    text = build_track_today_message(
        ring_data, "nordschleife", False, weather, False, "en", forecast
    )
    assert "OPEN TODAY" in text
    assert "09:00–19:00" in text
    assert "Forecast (3h)" in text
    assert "Nordschleife" in text


@patch("bot.schedule.datetime")
def test_build_combined_today(mock_dt, ring_data: dict, weather_raw: dict) -> None:
    mock_dt.now.return_value = FIXED_NOW
    mock_dt.side_effect = lambda *a, **k: datetime(*a, **k)

    weather = normalize_weather(weather_raw)
    text = build_combined_today_message(ring_data, False, weather, False, "en")
    assert "Nordschleife" in text
    assert "GP-Strecke" in text
    assert "OPEN" in text
    assert "CLOSED" in text


@patch("bot.schedule.datetime")
def test_build_weekly_message(mock_dt, ring_data: dict) -> None:
    mock_dt.now.return_value = FIXED_NOW
    mock_dt.side_effect = lambda *a, **k: datetime(*a, **k)

    text = build_weekly_message(ring_data, "nordschleife", False, "en")
    assert "Next 7 Days" in text
    assert "Nordschleife" in text


@patch("bot.schedule.datetime")
def test_build_next_open_message(mock_dt, ring_data: dict) -> None:
    mock_dt.now.return_value = FIXED_NOW
    mock_dt.side_effect = lambda *a, **k: datetime(*a, **k)

    text = build_next_open_message(ring_data, "nordschleife", False, "en")
    assert "Next Open Day" in text
    assert "Today" in text


def test_build_unavailable() -> None:
    text = build_track_today_message(None, "nordschleife", False, None, False, "en")
    assert "Status unavailable" in text
