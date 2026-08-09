from __future__ import annotations

from bot.weather import (
    WeatherInfo,
    estimate_track_condition,
    normalize_forecast,
    normalize_weather,
)


def test_normalize_weather(weather_raw: dict) -> None:
    weather = normalize_weather(weather_raw)
    assert weather is not None
    assert weather.temperature_c == 18.5
    assert weather.condition_main == "Clouds"
    assert weather.humidity == 72
    assert weather.wind_speed == 3.2
    assert weather.rain_last_hour_mm == 0.0


def test_normalize_weather_none() -> None:
    assert normalize_weather(None) is None


def test_estimate_track_condition_dry() -> None:
    weather = WeatherInfo(18.0, "clear", "Clear", 50, 2.0, 0.0)
    assert "DRY" in estimate_track_condition(weather, "en")


def test_estimate_track_condition_damp() -> None:
    weather = WeatherInfo(16.0, "drizzle", "Drizzle", 80, 2.0, 0.2)
    assert "DAMP" in estimate_track_condition(weather, "en")


def test_estimate_track_condition_wet() -> None:
    weather = WeatherInfo(14.0, "rain", "Rain", 90, 4.0, 2.5)
    assert "WET" in estimate_track_condition(weather, "en")


def test_estimate_track_condition_unknown() -> None:
    assert "Unknown" in estimate_track_condition(None, "en")


def test_normalize_forecast(forecast_raw: dict) -> None:
    slots = normalize_forecast(forecast_raw, limit=8)
    assert len(slots) == 2
    assert slots[0].condition_main == "Rain"
    assert slots[0].rain_mm == 1.2
    assert slots[1].temperature_c == 19.0
