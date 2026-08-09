from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from bot.config import TIMEZONE


@dataclass
class CacheEntry:
    """A single cached value with its fetch timestamp."""

    value: dict[str, Any]
    fetched_at: datetime


class TTLCache:
    """In-memory cache that keeps the last good value even after expiry."""

    def __init__(self, ttl_seconds: int) -> None:
        self._ttl = timedelta(seconds=ttl_seconds)
        self._entry: CacheEntry | None = None

    def is_fresh(self) -> bool:
        if self._entry is None:
            return False
        return datetime.now(TIMEZONE) - self._entry.fetched_at < self._ttl

    def get(self) -> CacheEntry | None:
        return self._entry

    def set(self, value: dict[str, Any]) -> None:
        self._entry = CacheEntry(value=value, fetched_at=datetime.now(TIMEZONE))
