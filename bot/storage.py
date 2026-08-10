from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import aiosqlite

from bot.config import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES

logger = logging.getLogger("nurburgring_bot.storage")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class UserRow:
    chat_id: int
    language: str
    created_at: str
    updated_at: str
    subs_count: int
    first_name: str | None = None
    last_name: str | None = None
    username: str | None = None


@dataclass
class UserDetails:
    chat_id: int
    language: str
    created_at: str
    updated_at: str
    subscriptions: list[str]
    first_name: str | None = None
    last_name: str | None = None
    username: str | None = None


@dataclass
class TrackState:
    track_key: str
    opened: bool
    status: str | None
    periods: list[dict[str, str]]


class Storage:
    """SQLite persistence for users, subscriptions, and last-seen track state."""

    def __init__(self, db: aiosqlite.Connection) -> None:
        self._db = db

    @classmethod
    async def connect(cls, path: str) -> Storage:
        db = await aiosqlite.connect(path)
        db.row_factory = aiosqlite.Row
        storage = cls(db)
        await storage.init_schema()
        return storage

    async def close(self) -> None:
        await self._db.close()

    async def init_schema(self) -> None:
        await self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                chat_id INTEGER PRIMARY KEY,
                language TEXT NOT NULL DEFAULT 'en',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS subscriptions (
                chat_id INTEGER NOT NULL,
                track_key TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (chat_id, track_key),
                FOREIGN KEY (chat_id) REFERENCES users(chat_id)
            );
            CREATE TABLE IF NOT EXISTS track_state (
                track_key TEXT PRIMARY KEY,
                opened INTEGER NOT NULL,
                status TEXT,
                periods_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            );
            """
        )
        await self._db.commit()
        await self._migrate_schema()

    async def _migrate_schema(self) -> None:
        async with self._db.execute("PRAGMA table_info(users)") as cursor:
            rows = await cursor.fetchall()
        columns = {str(row[1]) for row in rows}
        for column in ("first_name", "last_name", "username"):
            if column not in columns:
                await self._db.execute(f"ALTER TABLE users ADD COLUMN {column} TEXT")
        await self._db.commit()

    async def upsert_user(
        self,
        chat_id: int,
        language: str | None = None,
        *,
        first_name: str | None = None,
        last_name: str | None = None,
        username: str | None = None,
    ) -> None:
        now = _utc_now()
        lang = language if language in SUPPORTED_LANGUAGES else None
        existing = await self.get_language(chat_id)
        if existing is None:
            await self._db.execute(
                """
                INSERT INTO users (
                    chat_id, language, created_at, updated_at,
                    first_name, last_name, username
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chat_id,
                    lang or DEFAULT_LANGUAGE,
                    now,
                    now,
                    first_name,
                    last_name,
                    username,
                ),
            )
        else:
            updates: list[str] = ["updated_at = ?"]
            params: list[object] = [now]
            if lang:
                updates.append("language = ?")
                params.append(lang)
            if first_name is not None:
                updates.append("first_name = ?")
                params.append(first_name)
            if last_name is not None:
                updates.append("last_name = ?")
                params.append(last_name)
            if username is not None:
                updates.append("username = ?")
                params.append(username)
            params.append(chat_id)
            await self._db.execute(
                f"UPDATE users SET {', '.join(updates)} WHERE chat_id = ?",
                params,
            )
        await self._db.commit()

    async def get_language(self, chat_id: int) -> str | None:
        async with self._db.execute(
            "SELECT language FROM users WHERE chat_id = ?", (chat_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return str(row["language"]) if row else None

    async def set_language(self, chat_id: int, language: str) -> None:
        if language not in SUPPORTED_LANGUAGES:
            language = DEFAULT_LANGUAGE
        await self.upsert_user(chat_id, language)

    async def subscribe(self, chat_id: int, track_key: str) -> None:
        await self.upsert_user(chat_id)
        await self._db.execute(
            "INSERT OR IGNORE INTO subscriptions (chat_id, track_key, created_at) VALUES (?, ?, ?)",
            (chat_id, track_key, _utc_now()),
        )
        await self._db.commit()

    async def unsubscribe(self, chat_id: int, track_key: str) -> None:
        await self._db.execute(
            "DELETE FROM subscriptions WHERE chat_id = ? AND track_key = ?",
            (chat_id, track_key),
        )
        await self._db.commit()

    async def is_subscribed(self, chat_id: int, track_key: str) -> bool:
        async with self._db.execute(
            "SELECT 1 FROM subscriptions WHERE chat_id = ? AND track_key = ?",
            (chat_id, track_key),
        ) as cursor:
            return await cursor.fetchone() is not None

    async def list_subscribers(self, track_key: str) -> list[tuple[int, str]]:
        async with self._db.execute(
            """
            SELECT s.chat_id, COALESCE(u.language, 'en') AS language
            FROM subscriptions s
            LEFT JOIN users u ON u.chat_id = s.chat_id
            WHERE s.track_key = ?
            """,
            (track_key,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [(int(r["chat_id"]), str(r["language"])) for r in rows]

    async def all_chat_ids(self) -> list[int]:
        async with self._db.execute("SELECT chat_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [int(r["chat_id"]) for r in rows]

    async def total_users(self) -> int:
        async with self._db.execute("SELECT COUNT(*) AS cnt FROM users") as cursor:
            row = await cursor.fetchone()
            return int(row["cnt"]) if row else 0

    async def total_subscriptions(self) -> int:
        async with self._db.execute(
            "SELECT COUNT(*) AS cnt FROM subscriptions"
        ) as cursor:
            row = await cursor.fetchone()
            return int(row["cnt"]) if row else 0

    async def total_subscribers_for_track(self, track_key: str) -> int:
        async with self._db.execute(
            "SELECT COUNT(*) AS cnt FROM subscriptions WHERE track_key = ?",
            (track_key,),
        ) as cursor:
            row = await cursor.fetchone()
            return int(row["cnt"]) if row else 0

    async def recent_users(self, limit: int = 8, offset: int = 0) -> list[UserRow]:
        safe_limit = max(1, min(limit, 20))
        safe_offset = max(0, offset)
        async with self._db.execute(
            """
            SELECT
                u.chat_id,
                u.language,
                u.created_at,
                u.updated_at,
                u.first_name,
                u.last_name,
                u.username,
                COUNT(s.track_key) AS subs_count
            FROM users u
            LEFT JOIN subscriptions s ON s.chat_id = u.chat_id
            GROUP BY
                u.chat_id, u.language, u.created_at, u.updated_at,
                u.first_name, u.last_name, u.username
            ORDER BY u.updated_at DESC
            LIMIT ? OFFSET ?
            """,
            (safe_limit, safe_offset),
        ) as cursor:
            rows = await cursor.fetchall()
            return [
                UserRow(
                    chat_id=int(r["chat_id"]),
                    language=str(r["language"]),
                    created_at=str(r["created_at"]),
                    updated_at=str(r["updated_at"]),
                    subs_count=int(r["subs_count"]),
                    first_name=r["first_name"],
                    last_name=r["last_name"],
                    username=r["username"],
                )
                for r in rows
            ]

    async def user_details(self, chat_id: int) -> UserDetails | None:
        async with self._db.execute(
            """
            SELECT chat_id, language, created_at, updated_at,
                   first_name, last_name, username
            FROM users
            WHERE chat_id = ?
            """,
            (chat_id,),
        ) as cursor:
            user_row = await cursor.fetchone()

        if user_row is None:
            return None

        async with self._db.execute(
            """
            SELECT track_key
            FROM subscriptions
            WHERE chat_id = ?
            ORDER BY track_key
            """,
            (chat_id,),
        ) as cursor:
            sub_rows = await cursor.fetchall()

        return UserDetails(
            chat_id=int(user_row["chat_id"]),
            language=str(user_row["language"]),
            created_at=str(user_row["created_at"]),
            updated_at=str(user_row["updated_at"]),
            subscriptions=[str(r["track_key"]) for r in sub_rows],
            first_name=user_row["first_name"],
            last_name=user_row["last_name"],
            username=user_row["username"],
        )

    async def get_track_state(self, track_key: str) -> TrackState | None:
        async with self._db.execute(
            "SELECT track_key, opened, status, periods_json FROM track_state WHERE track_key = ?",
            (track_key,),
        ) as cursor:
            row = await cursor.fetchone()
            if row is None:
                return None
            periods: list[dict[str, str]] = json.loads(row["periods_json"] or "[]")
            return TrackState(
                track_key=str(row["track_key"]),
                opened=bool(row["opened"]),
                status=row["status"],
                periods=periods,
            )

    async def set_track_state(
        self,
        track_key: str,
        opened: bool,
        status: str | None,
        periods: list[dict[str, Any]],
    ) -> None:
        await self._db.execute(
            """
            INSERT INTO track_state (track_key, opened, status, periods_json, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(track_key) DO UPDATE SET
                opened = excluded.opened,
                status = excluded.status,
                periods_json = excluded.periods_json,
                updated_at = excluded.updated_at
            """,
            (track_key, int(opened), status, json.dumps(periods), _utc_now()),
        )
        await self._db.commit()
