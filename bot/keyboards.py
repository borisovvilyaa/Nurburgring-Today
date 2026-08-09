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
    BTN_WEEK_GP,
    BTN_WEEK_NORD,
    button_label,
    t,
)


def main_menu_keyboard(lang: str | None = "en") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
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
