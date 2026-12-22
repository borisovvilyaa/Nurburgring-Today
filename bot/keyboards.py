from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.config import SUPPORTED_LANGUAGES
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
    button_label,
    t,
)
from bot.storage import UserRow


def main_menu_keyboard(lang: str | None = "en") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=button_label(lang, BTN_TRACK_STATUS))],
            [KeyboardButton(text=button_label(lang, BTN_TODAY_ALL))],
            [
                KeyboardButton(text=button_label(lang, BTN_TODAY_NORD)),
                KeyboardButton(text=button_label(lang, BTN_TODAY_GP)),
            ],
            [
                KeyboardButton(text=button_label(lang, BTN_WEEK_NORD)),
                KeyboardButton(text=button_label(lang, BTN_WEEK_GP)),
            ],
            [
                KeyboardButton(text=button_label(lang, BTN_NEXT_NORD)),
                KeyboardButton(text=button_label(lang, BTN_NEXT_GP)),
            ],
            [
                KeyboardButton(text=button_label(lang, BTN_NOTIFY_NORD)),
                KeyboardButton(text=button_label(lang, BTN_NOTIFY_GP)),
            ],
            [
                KeyboardButton(text=button_label(lang, BTN_HELP)),
                KeyboardButton(text=button_label(lang, BTN_LANGUAGE)),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=t(lang, "placeholder"),
    )


def language_keyboard(lang: str | None = "en") -> InlineKeyboardMarkup:
    rows = []
    for code in SUPPORTED_LANGUAGES:
        rows.append(
            [
                InlineKeyboardButton(
                    text=t(lang, f"lang_{code}"),
                    callback_data=f"lang:{code}",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_users_keyboard(
    users: list[UserRow],
    page: int,
    total_pages: int,
    lang: str | None = "en",
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for user in users:
        rows.append(
            [
                InlineKeyboardButton(
                    text=_admin_user_button_label(user),
                    callback_data=f"admin:user:{user.chat_id}:{page}",
                )
            ]
        )

    if total_pages > 1:
        nav: list[InlineKeyboardButton] = []
        if page > 0:
            nav.append(
                InlineKeyboardButton(
                    text=t(lang, "admin_btn_prev"),
                    callback_data=f"admin:users:{page - 1}",
                )
            )
        if page + 1 < total_pages:
            nav.append(
                InlineKeyboardButton(
                    text=t(lang, "admin_btn_next"),
                    callback_data=f"admin:users:{page + 1}",
                )
            )
        if nav:
            rows.append(nav)

    rows.append(
        [
            InlineKeyboardButton(
                text=t(lang, "admin_btn_refresh"),
                callback_data=f"admin:users:{page}",
            ),
            InlineKeyboardButton(
                text=t(lang, "admin_btn_stats"),
                callback_data=f"admin:stats:{page}",
            ),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_stats_keyboard(page: int, lang: str | None = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "admin_btn_back_users"),
                    callback_data=f"admin:users:{page}",
                ),
            ],
        ]
    )


def admin_user_keyboard(chat_id: int, page: int, lang: str | None = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "admin_btn_open_profile"),
                    url=f"tg://user?id={chat_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "admin_btn_back_users"),
                    callback_data=f"admin:users:{page}",
                ),
                InlineKeyboardButton(
                    text=t(lang, "admin_btn_stats"),
                    callback_data=f"admin:stats:{page}",
                ),
            ],
        ]
    )


def _admin_user_button_label(user: UserRow, max_len: int = 58) -> str:
    if user.first_name:
        label = user.first_name
        if user.username:
            label += f" (@{user.username})"
    elif user.username:
        label = f"@{user.username}"
    else:
        label = str(user.chat_id)
    label = f"{label} · {user.subs_count}"
    if len(label) > max_len:
        label = label[: max_len - 1] + "…"
    return f"👤 {label}"
