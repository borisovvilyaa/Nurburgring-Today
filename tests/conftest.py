from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def ring_data() -> dict:
    return json.loads((FIXTURES / "ring_schedule.json").read_text(encoding="utf-8"))


@pytest.fixture
def weather_raw() -> dict:
    return json.loads((FIXTURES / "weather_current.json").read_text(encoding="utf-8"))


@pytest.fixture
def forecast_raw() -> dict:
    return json.loads((FIXTURES / "weather_forecast.json").read_text(encoding="utf-8"))
