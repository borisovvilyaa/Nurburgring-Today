from __future__ import annotations

import html
from datetime import datetime, timedelta
from typing import Any

from bot.config import DIVIDER, TIMEZONE, TRACK_GP, TRACK_NORDSCHLEIFE, WEEKLY_DAYS
from bot.i18n import t, track_label
from bot.weather import (
    ForecastSlot,
    WeatherInfo,
    format_forecast_block,
    format_weather_block,
)


def date_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d")


def get_entry_for_date(
    data: dict[str, Any], track_key: str, dt: datetime
) -> dict[str, Any] | None:
    track = data.get(track_key)
    if not track:
        return None
    year_schedule = track.get("year_schedule", {})
    return year_schedule.get(date_key(dt))


def resolve_entry_fields(
    entry: dict[str, Any],
) -> tuple[str | None, bool, list[dict[str, str]], dict[str, str | None]]:
    """Resolve status/opened/periods/message from an entry, preferring exclusion."""
    exclusion = entry.get("exclusion")
    if exclusion is not None:
        status = exclusion.get("status")
        opened = exclusion.get("opened", False)
        periods = exclusion.get("periods", [])
        message_texts = exclusion.get("message", {})
    else:
        status = entry.get("status")
        opened = entry.get("opened", False)
        periods = entry.get("periods", [])
        message_texts = entry.get("message", {})
    return status, opened, periods, message_texts


def format_periods(periods: list[dict[str, str]]) -> str:
    if not periods:
        return "—"
    return ", ".join(
        f"{html.escape(str(p.get('start')))}–{html.escape(str(p.get('end')))}"
        for p in periods
    )


def staleness_note(is_stale: bool, lang: str | None = "en") -> str:
    return t(lang, "stale_note") if is_stale else ""


def format_queue_info(entry: dict[str, Any] | None, lang: str | None = "en") -> str | None:
    """Surface tourist-lap queue/occupancy when the ring proxy exposes it.

    The current schedule payload has no known queue fields. When the proxy adds
    something like ``queue_length``, ``occupancy``, or ``waiting_time_min``,
    return a short localized line; otherwise return None (no UI noise).
    """
    if not entry:
        return None
    # Probe common future field names without inventing fake values.
    for key in ("queue_length", "queue", "occupancy", "waiting_time_min", "tourist_queue"):
        if key in entry and entry[key] is not None:
            value = html.escape(str(entry[key]))
            return f"👥 Queue: {value}"
    exclusion = entry.get("exclusion")
    if isinstance(exclusion, dict):
        for key in ("queue_length", "queue", "occupancy", "waiting_time_min"):
            if key in exclusion and exclusion[key] is not None:
                value = html.escape(str(exclusion[key]))
                return f"👥 Queue: {value}"
    return None


def _unavailable(lang: str | None) -> str:
    return f"{t(lang, 'status_unavailable')}\n{t(lang, 'schedule_unreachable')}"


def build_track_today_message(
    data: dict[str, Any] | None,
    track_key: str,
    is_stale: bool,
    weather: WeatherInfo | None,
    weather_stale: bool,
    lang: str | None = "en",
    forecast: list[ForecastSlot] | None = None,
) -> str:
    label = track_label(track_key)

    if data is None:
        return _unavailable(lang)

    now = datetime.now(TIMEZONE)
    entry = get_entry_for_date(data, track_key, now)

    if entry is None:
        return f"{t(lang, 'status_unavailable')}\n{t(lang, 'no_schedule_today', track=label)}"

    status, opened, periods, message_texts = resolve_entry_fields(entry)
    date_str = now.strftime("%A, %d %B %Y")
    time_str = now.strftime("%H:%M")

    lines: list[str] = [staleness_note(is_stale, lang)] if is_stale else []
    lines.append(f"🏁 <b>{label}</b>")
    lines.append(DIVIDER)

    if opened and status == "opened":
        note = None
        if isinstance(message_texts, dict):
            note = message_texts.get(lang or "en") or message_texts.get("en")
        lines += [
            t(lang, "open_today"),
            "",
            f"📅 {date_str}",
            f"🕒 {format_periods(periods)}",
        ]
        if note:
            lines.append(f"ℹ️ {html.escape(str(note))}")
    elif status == "closed":
        lines += [t(lang, "closed_today"), "", f"📅 {date_str}"]
    else:
        lines += [
            t(lang, "status_unavailable"),
            "",
            f"📅 {date_str}",
            t(lang, "status_unknown_today", track=label),
        ]

    queue_line = format_queue_info(entry, lang)
    if queue_line:
        lines.append(queue_line)

    lines.append(DIVIDER)
    lines.append(format_weather_block(weather, weather_stale, lang))
    if forecast is not None:
        lines.append("")
        lines.append(format_forecast_block(forecast, lang))
    lines.append(DIVIDER)
    lines.append(t(lang, "last_checked", time=time_str))

    return "\n".join(line for line in lines if line != "")


def build_combined_today_message(
    data: dict[str, Any] | None,
    is_stale: bool,
    weather: WeatherInfo | None,
    weather_stale: bool,
    lang: str | None = "en",
    forecast: list[ForecastSlot] | None = None,
) -> str:
    if data is None:
        return _unavailable(lang)

    now = datetime.now(TIMEZONE)
    date_str = now.strftime("%A, %d %B %Y")
    time_str = now.strftime("%H:%M")

    lines: list[str] = []
    if is_stale:
        lines.append(staleness_note(is_stale, lang))

    lines.append("🏁 <b>Nürburgring</b>")
    lines.append(f"📅 {date_str}")
    lines.append(DIVIDER)

    for track_key in (TRACK_NORDSCHLEIFE, TRACK_GP):
        label = track_label(track_key)
        entry = get_entry_for_date(data, track_key, now)

        if entry is None:
            lines.append(f"⚪ <b>{label}</b>: {t(lang, 'status_unavailable_short')}")
            lines.append("")
            continue

        status, opened, periods, _ = resolve_entry_fields(entry)

        if opened and status == "opened":
            lines.append(f"🟢 <b>{label}</b>: {t(lang, 'open')}")
            lines.append(f"   🕒 {format_periods(periods)}")
        elif status == "closed":
            lines.append(f"🔴 <b>{label}</b>: {t(lang, 'closed')}")
        else:
            lines.append(f"⚪ <b>{label}</b>: {t(lang, 'status_unavailable_short')}")

        queue_line = format_queue_info(entry, lang)
        if queue_line:
            lines.append(f"   {queue_line}")
        lines.append("")

    lines.append(DIVIDER)
    lines.append(format_weather_block(weather, weather_stale, lang))
    if forecast is not None:
        lines.append("")
        lines.append(format_forecast_block(forecast, lang))
    lines.append(DIVIDER)
    lines.append(t(lang, "last_checked", time=time_str))

    return "\n".join(line for line in lines if line != "")


def day_status_emoji(
    entry: dict[str, Any] | None, lang: str | None = "en"
) -> tuple[str, str]:
    if entry is None:
        return "⚪", "—"

    status, opened, periods, _ = resolve_entry_fields(entry)

    if opened and status == "opened":
        return "🟢", format_periods(periods)
    if status == "closed":
        return "🔴", t(lang, "closed_day")
    return "⚪", t(lang, "unavailable_day")


def build_weekly_message(
    data: dict[str, Any] | None,
    track_key: str,
    is_stale: bool,
    lang: str | None = "en",
) -> str:
    label = track_label(track_key)

    if data is None:
        return _unavailable(lang)

    now = datetime.now(TIMEZONE)
    lines: list[str] = []
    if is_stale:
        lines.append(staleness_note(is_stale, lang))

    lines.append(t(lang, "weekly_title", track=label, days=WEEKLY_DAYS))
    lines.append(DIVIDER)

    for offset in range(WEEKLY_DAYS):
        day = now + timedelta(days=offset)
        entry = get_entry_for_date(data, track_key, day)
        emoji, hours_text = day_status_emoji(entry, lang)
        day_label = day.strftime("%a %d %b").upper()
        lines.append(f"<b>{day_label}</b>   {emoji} {hours_text}")

    lines.append(DIVIDER)
    lines.append(t(lang, "last_checked", time=now.strftime("%H:%M")))

    return "\n".join(line for line in lines if line != "")


def build_next_open_message(
    data: dict[str, Any] | None,
    track_key: str,
    is_stale: bool,
    lang: str | None = "en",
) -> str:
    label = track_label(track_key)

    if data is None:
        return _unavailable(lang)

    now = datetime.now(TIMEZONE)
    search_range_days = 30
    prefix = staleness_note(is_stale, lang)

    for offset in range(search_range_days):
        day = now + timedelta(days=offset)
        entry = get_entry_for_date(data, track_key, day)
        if entry is None:
            continue

        status, opened, periods, _ = resolve_entry_fields(entry)
        if opened and status == "opened":
            day_label = day.strftime("%A, %d %B %Y")
            if offset == 0:
                when = t(lang, "today")
            elif offset == 1:
                when = t(lang, "tomorrow")
            else:
                when = day_label
            return (
                f"{prefix}{t(lang, 'next_open_title', track=label)}\n"
                f"{DIVIDER}\n"
                f"🟢 📅 {when}\n"
                f"🕒 {format_periods(periods)}"
            )

    return (
        f"{prefix}{t(lang, 'next_open_title', track=label)}\n"
        f"{DIVIDER}\n"
        f"{t(lang, 'no_open_day', days=search_range_days)}"
    )


def snapshot_today_state(
    data: dict[str, Any], track_key: str
) -> tuple[bool, str | None, list[dict[str, str]]] | None:
    """Return (opened, status, periods) for today, or None if no entry."""
    entry = get_entry_for_date(data, track_key, datetime.now(TIMEZONE))
    if entry is None:
        return None
    status, opened, periods, _ = resolve_entry_fields(entry)
    return bool(opened), status, periods
