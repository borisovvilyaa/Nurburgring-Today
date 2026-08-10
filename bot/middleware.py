from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot.config import RATE_LIMIT_SECONDS
from bot.i18n import t
from bot.keyboards import main_menu_keyboard
from bot.storage import Storage


def _chat_id(event: TelegramObject) -> int | None:
    if isinstance(event, Message) and event.chat:
        return event.chat.id
    if isinstance(event, CallbackQuery):
        if event.message and event.message.chat:
            return event.message.chat.id
        if event.from_user:
            return event.from_user.id
    return None


def _from_user(event: TelegramObject):
    if isinstance(event, Message) and event.from_user:
        return event.from_user
    if isinstance(event, CallbackQuery) and event.from_user:
        return event.from_user
    return None


class EnsureUserMiddleware(BaseMiddleware):
    """Upsert every interacting user into SQLite."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        chat_id = _chat_id(event)
        if chat_id is not None:
            storage: Storage | None = data.get("storage")
            if storage is not None:
                tg_user = _from_user(event)
                if tg_user is not None:
                    await storage.upsert_user(
                        chat_id,
                        first_name=tg_user.first_name,
                        last_name=tg_user.last_name,
                        username=tg_user.username,
                    )
                else:
                    await storage.upsert_user(chat_id)
                lang = await storage.get_language(chat_id)
                data["lang"] = lang or "en"
            else:
                data.setdefault("lang", "en")
        return await handler(event, data)


class RateLimitMiddleware(BaseMiddleware):
    """Per-user cooldown; skips fetch-heavy handlers when throttled."""

    def __init__(self, cooldown_seconds: float = RATE_LIMIT_SECONDS) -> None:
        self._cooldown = cooldown_seconds
        self._last: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or event.from_user is None:
            return await handler(event, data)

        text = (event.text or "").strip()
        if text.startswith(
            (
                "/start",
                "/help",
                "/language",
                "/broadcast",
                "/admin",
                "/admin_stats",
                "/admin_users",
                "/admin_user",
            )
        ):
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.monotonic()
        last = self._last.get(user_id)
        if last is not None and (now - last) < self._cooldown:
            lang = data.get("lang", "en")
            try:
                await event.answer(
                    t(lang, "please_wait"),
                    reply_markup=main_menu_keyboard(lang),
                )
            except Exception:
                pass
            return None

        self._last[user_id] = now
        return await handler(event, data)
