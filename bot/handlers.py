from __future__ import annotations

import asyncio
import logging

import httpx
from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.filters import BaseFilter, Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message, ReplyKeyboardMarkup

from bot.config import ADMIN_CHAT_IDS, TRACK_GP, TRACK_NORDSCHLEIFE
from bot.http_fetch import fetch_ring_data, fetch_weather_data, fetch_weather_forecast
from bot.i18n import (
    BTN_HELP,
    BTN_LANGUAGE,
    BTN_NEXT_GP,
    BTN_NEXT_NORD,
    BTN_NOTIFY_GP,
    BTN_NOTIFY_NORD,
    BTN_TODAY_ALL,
    BTN_TODAY_GP,
    BTN_TODAY_NORD,
    BTN_WEEK_GP,
    BTN_WEEK_NORD,
    TRACK_FOR_BUTTON,
    button_key_from_text,
    normalize_lang,
    t,
    track_label,
)
from bot.keyboards import language_keyboard, main_menu_keyboard
from bot.schedule import (
    build_combined_today_message,
    build_next_open_message,
    build_track_today_message,
    build_weekly_message,
)
from bot.storage import Storage
from bot.weather import normalize_forecast, normalize_weather

logger = logging.getLogger("nurburgring_bot.handlers")

router = Router()


class ButtonKey(BaseFilter):
    """Match reply-keyboard text across all language catalogs."""

    def __init__(self, *keys: str) -> None:
        self.keys = set(keys)

    async def __call__(self, message: Message) -> bool | dict:
        key = button_key_from_text(message.text or "")
        if key in self.keys:
            return {"button_key": key}
        return False


async def safe_answer(
    message: Message, text: str, reply_markup: ReplyKeyboardMarkup
) -> None:
    try:
        await message.answer(text, reply_markup=reply_markup)
    except TelegramRetryAfter as exc:
        logger.warning("Flood control hit, retrying after %s seconds.", exc.retry_after)
        await asyncio.sleep(exc.retry_after)
        await message.answer(text, reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        logger.error("Failed to send message: %s", exc)


async def safe_answer_html(
    message: Message, text: str, reply_markup: ReplyKeyboardMarkup
) -> None:
    """Send a message with HTML parse mode enabled, required for tg://user profile links."""
    try:
        await message.answer(text, reply_markup=reply_markup, parse_mode="HTML")
    except TelegramRetryAfter as exc:
        logger.warning("Flood control hit, retrying after %s seconds.", exc.retry_after)
        await asyncio.sleep(exc.retry_after)
        await message.answer(text, reply_markup=reply_markup, parse_mode="HTML")
    except TelegramBadRequest as exc:
        logger.error("Failed to send message: %s", exc)


async def _lang(storage: Storage, chat_id: int, fallback: str = "en") -> str:
    stored = await storage.get_language(chat_id)
    return normalize_lang(stored or fallback)


def _is_admin(chat_id: int) -> bool:
    return chat_id in ADMIN_CHAT_IDS


def _profile_link(chat_id: int) -> str:
    """Build a tg://user deep link so tapping the chat_id opens the user's Telegram profile."""
    return f'<a href="tg://user?id={chat_id}">{chat_id}</a>'


@router.message(CommandStart())
async def handle_start(message: Message, storage: Storage, lang: str = "en") -> None:
    lang = await _lang(storage, message.chat.id, lang)
    await safe_answer(message, t(lang, "welcome"), main_menu_keyboard(lang))


@router.message(Command("help"))
@router.message(ButtonKey(BTN_HELP))
async def handle_help(message: Message, storage: Storage, lang: str = "en") -> None:
    lang = await _lang(storage, message.chat.id, lang)
    await safe_answer(message, t(lang, "help"), main_menu_keyboard(lang))


@router.message(Command("language"))
@router.message(ButtonKey(BTN_LANGUAGE))
async def handle_language_prompt(
    message: Message, storage: Storage, lang: str = "en"
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    await message.answer(t(lang, "language_prompt"), reply_markup=language_keyboard(lang))


@router.callback_query(F.data.startswith("lang:"))
async def handle_language_callback(query: CallbackQuery, storage: Storage) -> None:
    code = (query.data or "").split(":", 1)[-1]
    code = normalize_lang(code)
    chat_id = query.message.chat.id if query.message else query.from_user.id
    await storage.set_language(chat_id, code)
    await query.answer()
    if query.message:
        await query.message.answer(
            t(code, "language_set", language=t(code, f"lang_{code}")),
            reply_markup=main_menu_keyboard(code),
        )


@router.message(Command("broadcast"))
async def handle_broadcast(
    message: Message,
    command: CommandObject,
    storage: Storage,
    lang: str = "en",
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    if message.chat.id not in ADMIN_CHAT_IDS:
        await safe_answer(message, t(lang, "broadcast_denied"), main_menu_keyboard(lang))
        return

    text = (command.args or "").strip()
    if not text:
        await safe_answer(message, t(lang, "broadcast_usage"), main_menu_keyboard(lang))
        return

    chat_ids = await storage.all_chat_ids()
    if not chat_ids:
        await safe_answer(message, t(lang, "broadcast_empty"), main_menu_keyboard(lang))
        return

    ok = 0
    fail = 0
    for chat_id in chat_ids:
        try:
            await message.bot.send_message(chat_id, text)
            ok += 1
            await asyncio.sleep(0.05)
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after)
            try:
                await message.bot.send_message(chat_id, text)
                ok += 1
            except Exception:
                fail += 1
        except Exception as exc:
            logger.warning("Broadcast to %s failed: %s", chat_id, exc)
            fail += 1

    await safe_answer(
        message,
        t(lang, "broadcast_done", ok=ok, fail=fail),
        main_menu_keyboard(lang),
    )


@router.message(Command("admin"))
async def handle_admin(
    message: Message,
    storage: Storage,
    lang: str = "en",
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    if not _is_admin(message.chat.id):
        await safe_answer(message, t(lang, "broadcast_denied"), main_menu_keyboard(lang))
        return
    await safe_answer(message, t(lang, "admin_help"), main_menu_keyboard(lang))


@router.message(Command("admin_stats"))
async def handle_admin_stats(
    message: Message,
    storage: Storage,
    lang: str = "en",
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    if not _is_admin(message.chat.id):
        await safe_answer(message, t(lang, "broadcast_denied"), main_menu_keyboard(lang))
        return

    users = await storage.total_users()
    subs_total = await storage.total_subscriptions()
    nord_subs = await storage.total_subscribers_for_track(TRACK_NORDSCHLEIFE)
    gp_subs = await storage.total_subscribers_for_track(TRACK_GP)
    await safe_answer(
        message,
        t(
            lang,
            "admin_stats",
            users=users,
            subs_total=subs_total,
            nord_subs=nord_subs,
            gp_subs=gp_subs,
        ),
        main_menu_keyboard(lang),
    )


@router.message(Command("admin_users"))
async def handle_admin_users(
    message: Message,
    command: CommandObject,
    storage: Storage,
    lang: str = "en",
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    if not _is_admin(message.chat.id):
        await safe_answer(message, t(lang, "broadcast_denied"), main_menu_keyboard(lang))
        return

    raw_limit = (command.args or "").strip()
    limit = 20
    if raw_limit:
        try:
            limit = max(1, min(int(raw_limit), 100))
        except ValueError:
            await safe_answer(message, t(lang, "admin_users_usage"), main_menu_keyboard(lang))
            return

    users = await storage.recent_users(limit)
    if not users:
        await safe_answer(message, t(lang, "admin_no_users"), main_menu_keyboard(lang))
        return

    lines = [t(lang, "admin_users_title", limit=len(users))]
    for chat_id, user_lang, created_at, updated_at, subs_count in users:
        lines.append(
            t(
                lang,
                "admin_user_row",
                chat_id=_profile_link(chat_id),
                user_lang=user_lang,
                created_at=created_at,
                updated_at=updated_at,
                subs_count=subs_count,
            )
        )
    await safe_answer_html(message, "\n".join(lines), main_menu_keyboard(lang))


@router.message(Command("admin_user"))
async def handle_admin_user(
    message: Message,
    command: CommandObject,
    storage: Storage,
    lang: str = "en",
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    if not _is_admin(message.chat.id):
        await safe_answer(message, t(lang, "broadcast_denied"), main_menu_keyboard(lang))
        return

    raw_chat_id = (command.args or "").strip()
    if not raw_chat_id:
        await safe_answer(message, t(lang, "admin_user_usage"), main_menu_keyboard(lang))
        return
    try:
        target_chat_id = int(raw_chat_id)
    except ValueError:
        await safe_answer(message, t(lang, "admin_user_usage"), main_menu_keyboard(lang))
        return

    details = await storage.user_details(target_chat_id)
    if details is None:
        await safe_answer(message, t(lang, "admin_user_not_found"), main_menu_keyboard(lang))
        return

    chat_id, user_lang, created_at, updated_at, subscriptions = details
    subs = ", ".join(subscriptions) if subscriptions else t(lang, "admin_no_subs")
    await safe_answer_html(
        message,
        t(
            lang,
            "admin_user_details",
            chat_id=_profile_link(chat_id),
            user_lang=user_lang,
            created_at=created_at,
            updated_at=updated_at,
            subscriptions=subs,
        ),
        main_menu_keyboard(lang),
    )


@router.message(ButtonKey(BTN_TODAY_ALL))
async def handle_today_all(
    message: Message,
    http_client: httpx.AsyncClient,
    storage: Storage,
    lang: str = "en",
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    data, data_stale = await fetch_ring_data(http_client)
    raw_weather, weather_stale = await fetch_weather_data(http_client)
    raw_forecast, _ = await fetch_weather_forecast(http_client)
    weather = normalize_weather(raw_weather)
    forecast = normalize_forecast(raw_forecast, limit=8)
    text = build_combined_today_message(
        data, data_stale, weather, weather_stale, lang, forecast
    )
    await safe_answer(message, text, main_menu_keyboard(lang))


@router.message(ButtonKey(BTN_TODAY_NORD, BTN_TODAY_GP))
async def handle_today_track(
    message: Message,
    http_client: httpx.AsyncClient,
    storage: Storage,
    lang: str = "en",
    button_key: str = BTN_TODAY_NORD,
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    track_key = TRACK_FOR_BUTTON.get(button_key, TRACK_NORDSCHLEIFE)
    data, data_stale = await fetch_ring_data(http_client)
    raw_weather, weather_stale = await fetch_weather_data(http_client)
    raw_forecast, _ = await fetch_weather_forecast(http_client)
    weather = normalize_weather(raw_weather)
    forecast = normalize_forecast(raw_forecast, limit=8)
    text = build_track_today_message(
        data, track_key, data_stale, weather, weather_stale, lang, forecast
    )
    await safe_answer(message, text, main_menu_keyboard(lang))


@router.message(ButtonKey(BTN_WEEK_NORD, BTN_WEEK_GP))
async def handle_week_track(
    message: Message,
    http_client: httpx.AsyncClient,
    storage: Storage,
    lang: str = "en",
    button_key: str = BTN_WEEK_NORD,
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    track_key = TRACK_FOR_BUTTON.get(button_key, TRACK_NORDSCHLEIFE)
    data, data_stale = await fetch_ring_data(http_client)
    text = build_weekly_message(data, track_key, data_stale, lang)
    await safe_answer(message, text, main_menu_keyboard(lang))


@router.message(ButtonKey(BTN_NEXT_NORD, BTN_NEXT_GP))
async def handle_next_open_track(
    message: Message,
    http_client: httpx.AsyncClient,
    storage: Storage,
    lang: str = "en",
    button_key: str = BTN_NEXT_NORD,
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    track_key = TRACK_FOR_BUTTON.get(button_key, TRACK_NORDSCHLEIFE)
    data, data_stale = await fetch_ring_data(http_client)
    text = build_next_open_message(data, track_key, data_stale, lang)
    await safe_answer(message, text, main_menu_keyboard(lang))


@router.message(ButtonKey(BTN_NOTIFY_NORD, BTN_NOTIFY_GP))
async def handle_notify_toggle(
    message: Message,
    storage: Storage,
    lang: str = "en",
    button_key: str = BTN_NOTIFY_NORD,
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    track_key = TRACK_FOR_BUTTON.get(button_key, TRACK_NORDSCHLEIFE)
    chat_id = message.chat.id
    if await storage.is_subscribed(chat_id, track_key):
        await storage.unsubscribe(chat_id, track_key)
        text = t(lang, "unsubscribed", track=track_label(track_key))
    else:
        await storage.subscribe(chat_id, track_key)
        text = t(lang, "subscribed", track=track_label(track_key))
    await safe_answer(message, text, main_menu_keyboard(lang))


@router.message()
async def handle_fallback(message: Message, storage: Storage, lang: str = "en") -> None:
    lang = await _lang(storage, message.chat.id, lang)
    await safe_answer(message, t(lang, "welcome"), main_menu_keyboard(lang))