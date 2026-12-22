"""Render a sample Telegram reply offline using the schedule test fixtures."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from bot.schedule import build_combined_today_message
from bot.weather import normalize_weather


def sample(language: str) -> str:
    fixtures = Path(__file__).parent / "tests" / "fixtures"
    schedule = json.loads((fixtures / "ring_schedule.json").read_text(encoding="utf-8"))
    weather = json.loads((fixtures / "weather_current.json").read_text(encoding="utf-8"))
    with patch("bot.schedule.datetime", wraps=datetime) as clock:
        clock.now.return_value = datetime(2026, 8, 9, 12, tzinfo=ZoneInfo("Europe/Berlin"))
        return build_combined_today_message(
            schedule, False, normalize_weather(weather), False, language
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=["en", "de", "uk", "ru"], nargs="?", default="en")

    print(re.sub(r"</?[bi]>", "", sample(parser.parse_args().language)))
