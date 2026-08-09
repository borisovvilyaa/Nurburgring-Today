from __future__ import annotations

from bot.schedule import format_periods, format_queue_info, resolve_entry_fields


def test_resolve_entry_fields_plain(ring_data: dict) -> None:
    entry = ring_data["nordschleife"]["year_schedule"]["2026-08-09"]
    status, opened, periods, message = resolve_entry_fields(entry)
    assert status == "opened"
    assert opened is True
    assert periods == [{"start": "09:00", "end": "19:00"}]
    assert message["en"] == "Touristenfahrten"


def test_resolve_entry_fields_prefers_exclusion(ring_data: dict) -> None:
    entry = ring_data["nordschleife"]["year_schedule"]["2026-08-11"]
    status, opened, periods, message = resolve_entry_fields(entry)
    assert status == "closed"
    assert opened is False
    assert periods == []
    assert message["en"] == "Closed for event"


def test_format_periods_empty() -> None:
    assert format_periods([]) == "—"


def test_format_periods_joins() -> None:
    assert (
        format_periods([{"start": "09:00", "end": "12:00"}, {"start": "14:00", "end": "18:00"}])
        == "09:00–12:00, 14:00–18:00"
    )


def test_format_queue_info_absent(ring_data: dict) -> None:
    entry = ring_data["nordschleife"]["year_schedule"]["2026-08-09"]
    assert format_queue_info(entry) is None


def test_format_queue_info_present() -> None:
    entry = {"status": "opened", "opened": True, "queue_length": 42}
    assert format_queue_info(entry) == "👥 Queue: 42"
