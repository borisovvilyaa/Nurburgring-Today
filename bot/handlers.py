from __future__ import annotations

import asyncio
import logging
from html import escape

import httpx
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.filters import BaseFilter, Command, CommandObject, CommandStart
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InputMediaPhoto,
    InlineKeyboardMarkup,
    Message,
    ReplyKeyboardMarkup,
)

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
    BTN_TRACK_STATUS,
    BTN_WEEK_GP,
    BTN_WEEK_NORD,
    TRACK_FOR_BUTTON,
    button_key_from_text,
    normalize_lang,
    t,
    track_label,
)
from bot.keyboards import (
    admin_stats_keyboard,
    admin_user_keyboard,
    admin_users_keyboard,
    language_keyboard,
    main_menu_keyboard,
)
from bot.schedule import (
    build_combined_today_message,
    build_next_open_message,
    build_track_today_message,
    build_weekly_message,
)
from bot.panorama import capture_track_shots
from bot.storage import Storage, UserDetails, UserRow
from bot.weather import normalize_forecast, normalize_weather

logger = logging.getLogger("nurburgring_bot.handlers")

router = Router()

ADMIN_USERS_PAGE_SIZE = 8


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
    message: Message,
    text: str,
    reply_markup: ReplyKeyboardMarkup | InlineKeyboardMarkup | None = None,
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


async def safe_edit_html(
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    try:
        await message.edit_text(text, reply_markup=reply_markup, parse_mode="HTML")
    except TelegramRetryAfter as exc:
        logger.warning("Flood control hit, retrying after %s seconds.", exc.retry_after)
        await asyncio.sleep(exc.retry_after)
        await message.edit_text(text, reply_markup=reply_markup, parse_mode="HTML")
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            logger.error("Failed to edit message: %s", exc)


async def _lang(storage: Storage, chat_id: int, fallback: str = "en") -> str:
    stored = await storage.get_language(chat_id)
    return normalize_lang(stored or fallback)


def _is_admin(chat_id: int) -> bool:
    return chat_id in ADMIN_CHAT_IDS


def _profile_link(
    chat_id: int,
    first_name: str | None = None,
    last_name: str | None = None,
    username: str | None = None,
) -> str:
    """Build a tg://user deep link with a human-readable label."""
    label = _user_display_label(chat_id, first_name, last_name, username)
    return f'<a href="tg://user?id={chat_id}">{label}</a>'


def _user_display_label(
    chat_id: int,
    first_name: str | None = None,
    last_name: str | None = None,
    username: str | None = None,
) -> str:
    parts: list[str] = []
    if first_name:
        name = escape(first_name)
        if last_name:
            name += f" {escape(last_name)}"
        parts.append(name)
    if username:
        parts.append(f"@{escape(username)}")
    if parts:
        return " ".join(parts)
    return str(chat_id)


def _username_line(lang: str, username: str | None) -> str:
    if username:
        return t(lang, "admin_user_username", username=f"@{escape(username)}")
    return t(lang, "admin_user_username_missing")


async def _refresh_user_profile(bot: Bot, storage: Storage, user: UserRow | UserDetails) -> UserRow | UserDetails:
    if user.first_name or user.username:
        return user
    try:
        chat = await bot.get_chat(user.chat_id)
    except Exception as exc:
        logger.debug("Could not fetch chat %s: %s", user.chat_id, exc)
        return user

    first_name = chat.first_name
    last_name = chat.last_name
    username = chat.username
    if not first_name and not username:
        return user

    await storage.upsert_user(
        user.chat_id,
        first_name=first_name,
        last_name=last_name,
        username=username,
    )
    user.first_name = first_name
    user.last_name = last_name
    user.username = username
    return user


def _admin_total_pages(total_users: int) -> int:
    if total_users <= 0:
        return 1
    return (total_users + ADMIN_USERS_PAGE_SIZE - 1) // ADMIN_USERS_PAGE_SIZE


def _build_admin_users_text(lang: str, page: int, total_users: int) -> str:
    total_pages = _admin_total_pages(total_users)
    safe_page = min(max(page, 0), max(total_pages - 1, 0))
    return t(
        lang,
        "admin_users_title",
        page=safe_page + 1,
        pages=total_pages,
        total=total_users,
    )


def _build_admin_user_text(lang: str, user: UserDetails) -> str:
    subs = ", ".join(user.subscriptions) if user.subscriptions else t(lang, "admin_no_subs")
    return t(
        lang,
        "admin_user_details",
        profile_link=_profile_link(
            user.chat_id, user.first_name, user.last_name, user.username
        ),
        chat_id=user.chat_id,
        username_line=_username_line(lang, user.username),
        user_lang=user.language,
        created_at=user.created_at,
        updated_at=user.updated_at,
        subscriptions=subs,
    )


async def _send_admin_users(
    message: Message,
    bot: Bot,
    storage: Storage,
    lang: str,
    page: int = 0,
    *,
    edit: bool = False,
) -> None:
    total_users = await storage.total_users()
    if total_users == 0:
        text = t(lang, "admin_no_users")
        markup = main_menu_keyboard(lang)
        if edit:
            await safe_edit_html(message, text)
        else:
            await safe_answer(message, text, markup)
        return

    total_pages = _admin_total_pages(total_users)
    safe_page = min(max(page, 0), total_pages - 1)
    offset = safe_page * ADMIN_USERS_PAGE_SIZE
    users = await storage.recent_users(ADMIN_USERS_PAGE_SIZE, offset)

    refreshed: list[UserRow] = []
    for user in users:
        refreshed.append(await _refresh_user_profile(bot, storage, user))  # type: ignore[arg-type]

    text = _build_admin_users_text(lang, safe_page, total_users)
    markup = admin_users_keyboard(refreshed, safe_page, total_pages, lang)
    if edit:
        await safe_edit_html(message, text, markup)
    else:
        await safe_answer_html(message, text, markup)


async def _send_admin_user(
    message: Message,
    bot: Bot,
    storage: Storage,
    lang: str,
    target_chat_id: int,
    page: int = 0,
    *,
    edit: bool = False,
) -> bool:
    details = await storage.user_details(target_chat_id)
    if details is None:
        text = t(lang, "admin_user_not_found")
        if edit:
            await safe_edit_html(message, text)
        else:
            await safe_answer(message, text, main_menu_keyboard(lang))
        return False

    details = await _refresh_user_profile(bot, storage, details)  # type: ignore[assignment]
    text = _build_admin_user_text(lang, details)
    markup = admin_user_keyboard(target_chat_id, page, lang)
    if edit:
        await safe_edit_html(message, text, markup)
    else:
        await safe_answer_html(message, text, markup)
    return True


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

    raw_page = (command.args or "").strip()
    page = 0
    if raw_page:
        try:
            page = max(0, int(raw_page) - 1)
        except ValueError:
            await safe_answer(message, t(lang, "admin_users_usage"), main_menu_keyboard(lang))
            return

    await _send_admin_users(message, message.bot, storage, lang, page)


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

    await _send_admin_user(message, message.bot, storage, lang, target_chat_id)


@router.callback_query(F.data.startswith("admin:"))
async def handle_admin_callback(
    query: CallbackQuery,
    storage: Storage,
    lang: str = "en",
) -> None:
    admin_chat_id = query.message.chat.id if query.message else query.from_user.id
    lang = await _lang(storage, admin_chat_id, lang)
    if not _is_admin(admin_chat_id):
        await query.answer(t(lang, "broadcast_denied"), show_alert=True)
        return

    data = (query.data or "").split(":")
    action = data[1] if len(data) > 1 else ""

    if action == "users":
        page = 0
        if len(data) > 2:
            try:
                page = max(0, int(data[2]))
            except ValueError:
                pass
        if query.message:
            await _send_admin_users(
                query.message, query.bot, storage, lang, page, edit=True
            )
        await query.answer()
        return

    if action == "user":
        if len(data) < 3:
            await query.answer()
            return
        try:
            target_chat_id = int(data[2])
        except ValueError:
            await query.answer()
            return
        page = 0
        if len(data) > 3:
            try:
                page = max(0, int(data[3]))
            except ValueError:
                pass
        if query.message:
            await _send_admin_user(
                query.message,
                query.bot,
                storage,
                lang,
                target_chat_id,
                page,
                edit=True,
            )
        await query.answer()
        return

    if action == "stats":
        page = 0
        if len(data) > 2:
            try:
                page = max(0, int(data[2]))
            except ValueError:
                pass
        users = await storage.total_users()
        subs_total = await storage.total_subscriptions()
        nord_subs = await storage.total_subscribers_for_track(TRACK_NORDSCHLEIFE)
        gp_subs = await storage.total_subscribers_for_track(TRACK_GP)
        text = t(
            lang,
            "admin_stats",
            users=users,
            subs_total=subs_total,
            nord_subs=nord_subs,
            gp_subs=gp_subs,
        )
        if query.message:
            await safe_edit_html(
                query.message,
                text,
                admin_stats_keyboard(page, lang),
            )
        await query.answer()
        return

    await query.answer()


@router.message(ButtonKey(BTN_TRACK_STATUS))
async def handle_track_status(
    message: Message,
    storage: Storage,
    lang: str = "en",
) -> None:
    lang = await _lang(storage, message.chat.id, lang)
    wait_msg = await message.answer(
        t(lang, "track_status_wait"),
        reply_markup=main_menu_keyboard(lang),
    )

    try:
        shots = await capture_track_shots()
    except Exception:
        logger.exception("Nordschleife panorama capture failed")
        await safe_answer(
            message,
            t(lang, "track_status_failed"),
            main_menu_keyboard(lang),
        )
        return
    finally:
        try:
            await wait_msg.delete()
        except Exception:
            pass

    pit_color = t(lang, f"pit_color_{shots.pit_color}")
    caption = t(lang, "track_status_caption", pit_color=pit_color)
    media = [
        InputMediaPhoto(
            media=BufferedInputFile(shots.pit, filename="pit.png"),
        ),
        InputMediaPhoto(
            media=BufferedInputFile(shots.time, filename="time.png"),
        ),
        InputMediaPhoto(
            media=BufferedInputFile(shots.full, filename="nordschleife.png"),
            caption=caption,
        ),
    ]

    try:
        await message.answer_media_group(media=media)
        await message.answer("👇", reply_markup=main_menu_keyboard(lang))
    except TelegramRetryAfter as exc:
        logger.warning(
            "Telegram flood control: retrying after %s seconds", exc.retry_after
        )
        await asyncio.sleep(exc.retry_after)
        await message.answer_media_group(media=media)
        await message.answer("👇", reply_markup=main_menu_keyboard(lang))
    except TelegramBadRequest as exc:
        logger.error("Failed to send track status photos: %s", exc)
        await safe_answer(
            message,
            t(lang, "track_status_failed"),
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
