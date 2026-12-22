# ============================================================
# FILE: bot/i18n.py
# ============================================================
from __future__ import annotations

from bot.config import (
    DEFAULT_LANGUAGE,
    DIVIDER,
    SUPPORTED_LANGUAGES,
    TRACK_GP,
    TRACK_LABELS,
    TRACK_NORDSCHLEIFE,
)

# Stable button keys used internally; labels come from catalogs.
BTN_TRACK_STATUS = "track_status"
BTN_TODAY_ALL = "today_all"
BTN_TODAY_NORD = "today_nord"
BTN_TODAY_GP = "today_gp"
BTN_WEEK_NORD = "week_nord"
BTN_WEEK_GP = "week_gp"
BTN_NEXT_NORD = "next_nord"
BTN_NEXT_GP = "next_gp"
BTN_NOTIFY_NORD = "notify_nord"
BTN_NOTIFY_GP = "notify_gp"
BTN_HELP = "help"
BTN_LANGUAGE = "language"

BUTTON_KEYS: tuple[str, ...] = (
    BTN_TRACK_STATUS,
    BTN_TODAY_ALL,
    BTN_TODAY_NORD,
    BTN_TODAY_GP,
    BTN_WEEK_NORD,
    BTN_WEEK_GP,
    BTN_NEXT_NORD,
    BTN_NEXT_GP,
    BTN_NOTIFY_NORD,
    BTN_NOTIFY_GP,
    BTN_HELP,
    BTN_LANGUAGE,
)

TRACK_FOR_BUTTON: dict[str, str] = {
    BTN_TODAY_NORD: TRACK_NORDSCHLEIFE,
    BTN_TODAY_GP: TRACK_GP,
    BTN_WEEK_NORD: TRACK_NORDSCHLEIFE,
    BTN_WEEK_GP: TRACK_GP,
    BTN_NEXT_NORD: TRACK_NORDSCHLEIFE,
    BTN_NEXT_GP: TRACK_GP,
    BTN_NOTIFY_NORD: TRACK_NORDSCHLEIFE,
    BTN_NOTIFY_GP: TRACK_GP,
}

CATALOGS: dict[str, dict[str, str]] = {
    "en": {
        "btn.track_status": "📹 Live Nordschleife",
        "btn.today_all": "🚦 Today — Both Tracks",
        "btn.today_nord": "🏁 Nordschleife Today",
        "btn.today_gp": "🏎 GP-Strecke Today",
        "btn.week_nord": "📅 Nordschleife Week",
        "btn.week_gp": "📅 GP-Strecke Week",
        "btn.next_nord": "⏭ Next Open — Nordschleife",
        "btn.next_gp": "⏭ Next Open — GP",
        "btn.notify_nord": "🔔 Notify Nordschleife",
        "btn.notify_gp": "🔔 Notify GP",
        "btn.help": "ℹ️ Help",
        "btn.language": "🌐 Language",
        "welcome": (
            "🏁 <b>Nürburgring Today Bot</b>\n"
            f"{DIVIDER}\n"
            "Choose what you'd like to check using the keyboard below 👇\n\n"
            "<i>Made by illiaborysov</i>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "help": (
            "🏁 <b>Nürburgring Today Bot — Help</b>\n"
            f"{DIVIDER}\n"
            "/start — open the main menu\n"
            "/help — show this help message\n"
            "/language — choose EN / RU / UK / DE\n"
            "/broadcast — admin announcements\n\n"
            "<b>Use the keyboard below for the live camera and PIT color, schedules, weather, and notifications.</b>\n\n"
            "<b>Legend</b>\n"
            "🟢 Open   🟡 Limited/Damp   🔴 Closed/Wet   ⚪ Unknown\n\n"
            "<i>Estimated track condition is a rough guess based on weather, not an official status.</i>\n\n"
            f"{DIVIDER}\n"
            "<b>About</b>\n"
            "Made by <b>illiaborysov</b>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "track_status_wait": "📹 Capturing the live Nordschleife camera… this can take 30–50 seconds.",
        "track_status_failed": "Could not capture the live track camera. Please try again later.",
        "track_status_caption": "📹 Nordschleife live · PIT {pit_color}",
        "pit_color_green": "🟢 Green",
        "pit_color_yellow": "🟡 Yellow",
        "pit_color_red": "🔴 Red",
        "pit_color_black": "⚫ Black",
        "please_wait": "⏳ Please wait a moment before the next request.",
        "status_unavailable": "⚪ <b>Status unavailable</b>",
        "schedule_unreachable": "Could not reach the Nürburgring schedule right now. Please try again later.",
        "no_schedule_today": "No schedule data found for <b>{track}</b> today.",
        "open_today": "🟢 <b>OPEN TODAY</b>",
        "closed_today": "🔴 <b>CLOSED TODAY</b>",
        "status_unknown_today": "Could not determine today's status for <b>{track}</b>.",
        "open": "OPEN",
        "closed": "CLOSED",
        "status_unavailable_short": "status unavailable",
        "weekly_title": "📅 <b>{track}</b> — Next {days} Days",
        "closed_day": "Closed",
        "unavailable_day": "Unavailable",
        "next_open_title": "⏭ <b>Next Open Day</b> — {track}",
        "today": "Today",
        "tomorrow": "Tomorrow",
        "no_open_day": "⚪ No open day found in the next {days} days.",
        "last_checked": "🔄 <i>Last checked: {time}</i>",
        "stale_note": "⚠️ <i>Showing cached data, live source is temporarily unavailable.</i>\n",
        "weather_title": "<b>Weather</b>",
        "weather_unavailable": "🌤 <i>Weather data temporarily unavailable.</i>",
        "weather_stale": "⚠️ <i>Weather data may be outdated.</i>",
        "humidity_wind": "💧 Humidity {humidity:.0f}%   💨 Wind {wind:.1f} m/s",
        "track_condition": "🛣 Track condition (estimate): {condition}",
        "condition_unknown": "⚪ <b>Unknown</b>",
        "condition_wet": "🔴 <b>WET</b>",
        "condition_damp": "🟡 <b>DAMP</b>",
        "condition_dry": "🟢 <b>DRY</b>",
        "forecast_title": "<b>Forecast (3h)</b>",
        "forecast_empty": "<i>No forecast slots available.</i>",
        "language_prompt": "🌐 Choose your language:",
        "language_set": "✅ Language set to <b>{language}</b>.",
        "subscribed": "✅ Subscribed to status alerts for <b>{track}</b>.",
        "unsubscribed": "🔕 Unsubscribed from alerts for <b>{track}</b>.",
        "notify_opened": "🟢 <b>{track}</b> is now <b>OPEN</b>\n🕒 {periods}",
        "notify_closed": "🔴 <b>{track}</b> is now <b>CLOSED</b>",
        "notify_changed": "⚪️ <b>{track}</b> status changed: {status}",
        "broadcast_usage": "Usage: /broadcast &lt;message&gt;",
        "broadcast_denied": "⛔ Not authorized.",
        "broadcast_done": "✅ Broadcast sent to {ok} chats ({fail} failed).",
        "broadcast_empty": "No known users to broadcast to.",
        "admin_help": (
            "🛠 <b>Admin panel</b>\n"
            f"{DIVIDER}\n"
            "/admin_stats — bot usage stats\n"
            "/admin_users [page] — user list with pagination\n"
            "/admin_user &lt;chat_id&gt; — details for a specific user\n"
            "/broadcast &lt;message&gt; — send to all known users\n"
            "\n"
            "Tip: use ◀️ ▶️ buttons to browse users."
        ),
        "admin_stats": (
            "📊 <b>Admin stats</b>\n"
            "Users: <b>{users}</b>\n"
            "Subscriptions total: <b>{subs_total}</b>\n"
            "Nordschleife subscribers: <b>{nord_subs}</b>\n"
            "GP-Strecke subscribers: <b>{gp_subs}</b>"
        ),
        "admin_users_usage": "Usage: /admin_users [page]",
        "admin_user_usage": "Usage: /admin_user &lt;chat_id&gt;",
        "admin_no_users": "No users found.",
        "admin_users_title": "👥 <b>Users</b>\nPage {page}/{pages} · total {total}",
        "admin_user_not_found": "User not found.",
        "admin_no_subs": "none",
        "admin_user_username": "Username: <b>{username}</b>",
        "admin_user_username_missing": "Username: <i>not set</i>",
        "admin_user_details": (
            "👤 <b>User profile</b>\n"
            f"{DIVIDER}\n"
            "Name: {profile_link}\n"
            "Chat ID: <code>{chat_id}</code>\n"
            "{username_line}\n"
            "Language: <b>{user_lang}</b>\n"
            "Created: {created_at}\n"
            "Updated: {updated_at}\n"
            "Subscriptions: {subscriptions}"
        ),
        "admin_btn_refresh": "🔄 Refresh",
        "admin_btn_stats": "📊 Stats",
        "admin_btn_prev": "◀️ Prev",
        "admin_btn_next": "Next ▶️",
        "admin_btn_open_profile": "🔗 Open Telegram profile",
        "admin_btn_back_users": "⬅️ Back to list",
        "placeholder": "Choose an option…",
        "lang_en": "English",
        "lang_ru": "Русский",
        "lang_uk": "Українська",
        "lang_de": "Deutsch",
    },
    "ru": {
        "btn.track_status": "📹 Камера Nordschleife",
        "btn.today_all": "🚦 Сегодня — Оба трека",
        "btn.today_nord": "🏁 Nordschleife сегодня",
        "btn.today_gp": "🏎 GP-Strecke сегодня",
        "btn.week_nord": "📅 Nordschleife неделя",
        "btn.week_gp": "📅 GP-Strecke неделя",
        "btn.next_nord": "⏭ След. открытие — Nordschleife",
        "btn.next_gp": "⏭ След. открытие — GP",
        "btn.notify_nord": "🔔 Уведомления Nordschleife",
        "btn.notify_gp": "🔔 Уведомления GP",
        "btn.help": "ℹ️ Помощь",
        "btn.language": "🌐 Язык",
        "welcome": (
            "🏁 <b>Nürburgring Today Bot</b>\n"
            f"{DIVIDER}\n"
            "Выберите действие на клавиатуре ниже 👇\n\n"
            "<i>Сделано illiaborysov</i>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "help": (
            "🏁 <b>Nürburgring Today Bot — Помощь</b>\n"
            f"{DIVIDER}\n"
            "/start — главное меню\n"
            "/help — эта справка\n"
            "/language — язык EN / RU / UK / DE\n\n"
            "<b>Клавиатура: живая камера с цветом PIT, расписание, погода и уведомления.</b>\n\n"
            "<b>Легенда</b>\n"
            "🟢 Открыто   🟡 Ограничено/Влажно   🔴 Закрыто/Мокро   ⚪ Неизвестно\n\n"
            f"{DIVIDER}\n"
            "<b>О боте</b>\n"
            "Сделано <b>illiaborysov</b>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "track_status_wait": "📹 Снимаю живую камеру Nordschleife… это может занять 30–50 секунд.",
        "track_status_failed": "Не удалось получить изображение трассы. Попробуйте позже.",
        "track_status_caption": "📹 Nordschleife live · PIT {pit_color}",
        "pit_color_green": "🟢 Зелёный",
        "pit_color_yellow": "🟡 Жёлтый",
        "pit_color_red": "🔴 Красный",
        "pit_color_black": "⚫ Чёрный",
        "please_wait": "⏳ Подождите немного перед следующим запросом.",
        "status_unavailable": "⚪ <b>Статус недоступен</b>",
        "schedule_unreachable": "Не удалось получить расписание Nürburgring. Попробуйте позже.",
        "no_schedule_today": "Нет данных расписания для <b>{track}</b> на сегодня.",
        "open_today": "🟢 <b>ОТКРЫТО СЕГОДНЯ</b>",
        "closed_today": "🔴 <b>ЗАКРЫТО СЕГОДНЯ</b>",
        "status_unknown_today": "Не удалось определить статус <b>{track}</b> на сегодня.",
        "open": "ОТКРЫТО",
        "closed": "ЗАКРЫТО",
        "status_unavailable_short": "статус недоступен",
        "weekly_title": "📅 <b>{track}</b> — След. {days} дней",
        "closed_day": "Закрыто",
        "unavailable_day": "Н/д",
        "next_open_title": "⏭ <b>Следующий открытый день</b> — {track}",
        "today": "Сегодня",
        "tomorrow": "Завтра",
        "no_open_day": "⚪ Нет открытого дня в ближайшие {days} дней.",
        "last_checked": "🔄 <i>Проверено: {time}</i>",
        "stale_note": "⚠️ <i>Показаны кэшированные данные, источник временно недоступен.</i>\n",
        "weather_title": "<b>Погода</b>",
        "weather_unavailable": "🌤 <i>Погода временно недоступна.</i>",
        "weather_stale": "⚠️ <i>Данные о погоде могут быть устаревшими.</i>",
        "humidity_wind": "💧 Влажность {humidity:.0f}%   💨 Ветер {wind:.1f} м/с",
        "track_condition": "🛣 Состояние трассы (оценка): {condition}",
        "condition_unknown": "⚪ <b>Неизвестно</b>",
        "condition_wet": "🔴 <b>МОКРО</b>",
        "condition_damp": "🟡 <b>ВЛАЖНО</b>",
        "condition_dry": "🟢 <b>СУХО</b>",
        "forecast_title": "<b>Прогноз (3ч)</b>",
        "forecast_empty": "<i>Нет данных прогноза.</i>",
        "language_prompt": "🌐 Выберите язык:",
        "language_set": "✅ Язык установлен: <b>{language}</b>.",
        "subscribed": "✅ Подписка на уведомления: <b>{track}</b>.",
        "unsubscribed": "🔕 Отписка от уведомлений: <b>{track}</b>.",
        "notify_opened": "🟢 <b>{track}</b> теперь <b>ОТКРЫТА</b>\n🕒 {periods}",
        "notify_closed": "🔴 <b>{track}</b> теперь <b>ЗАКРЫТА</b>",
        "notify_changed": "⚪️ <b>{track}</b> статус изменился: {status}",
        "broadcast_usage": "Использование: /broadcast &lt;сообщение&gt;",
        "broadcast_denied": "⛔ Нет доступа.",
        "broadcast_done": "✅ Рассылка: {ok} ок, {fail} ошибок.",
        "broadcast_empty": "Нет известных пользователей.",
        "admin_help": (
            "🛠 <b>Админка</b>\n"
            f"{DIVIDER}\n"
            "/admin_stats — статистика бота\n"
            "/admin_users [страница] — список пользователей с пагинацией\n"
            "/admin_user &lt;chat_id&gt; — детали по конкретному пользователю\n"
            "/broadcast &lt;сообщение&gt; — рассылка всем известным пользователям\n"
            "\n"
            "Подсказка: листайте список кнопками ◀️ ▶️."
        ),
        "admin_stats": (
            "📊 <b>Статистика админки</b>\n"
            "Пользователей: <b>{users}</b>\n"
            "Подписок всего: <b>{subs_total}</b>\n"
            "Подписано на Nordschleife: <b>{nord_subs}</b>\n"
            "Подписано на GP-Strecke: <b>{gp_subs}</b>"
        ),
        "admin_users_usage": "Использование: /admin_users [страница]",
        "admin_user_usage": "Использование: /admin_user &lt;chat_id&gt;",
        "admin_no_users": "Пользователи не найдены.",
        "admin_users_title": "👥 <b>Пользователи</b>\nСтр. {page}/{pages} · всего {total}",
        "admin_user_not_found": "Пользователь не найден.",
        "admin_no_subs": "нет",
        "admin_user_username": "Ник: <b>{username}</b>",
        "admin_user_username_missing": "Ник: <i>не указан</i>",
        "admin_user_details": (
            "👤 <b>Профиль пользователя</b>\n"
            f"{DIVIDER}\n"
            "Имя: {profile_link}\n"
            "Chat ID: <code>{chat_id}</code>\n"
            "{username_line}\n"
            "Язык: <b>{user_lang}</b>\n"
            "Создан: {created_at}\n"
            "Обновлён: {updated_at}\n"
            "Подписки: {subscriptions}"
        ),
        "admin_btn_refresh": "🔄 Обновить",
        "admin_btn_stats": "📊 Статистика",
        "admin_btn_prev": "◀️ Назад",
        "admin_btn_next": "Далее ▶️",
        "admin_btn_open_profile": "🔗 Открыть профиль",
        "admin_btn_back_users": "⬅️ К списку",
        "placeholder": "Выберите действие…",
        "lang_en": "English",
        "lang_ru": "Русский",
        "lang_uk": "Українська",
        "lang_de": "Deutsch",
    },
    "uk": {
        "btn.track_status": "📹 Камера Nordschleife",
        "btn.today_all": "🚦 Сьогодні — Обидві траси",
        "btn.today_nord": "🏁 Nordschleife сьогодні",
        "btn.today_gp": "🏎 GP-Strecke сьогодні",
        "btn.week_nord": "📅 Nordschleife тиждень",
        "btn.week_gp": "📅 GP-Strecke тиждень",
        "btn.next_nord": "⏭ Наст. відкриття — Nordschleife",
        "btn.next_gp": "⏭ Наст. відкриття — GP",
        "btn.notify_nord": "🔔 Сповіщення Nordschleife",
        "btn.notify_gp": "🔔 Сповіщення GP",
        "btn.help": "ℹ️ Допомога",
        "btn.language": "🌐 Мова",
        "welcome": (
            "🏁 <b>Nürburgring Today Bot</b>\n"
            f"{DIVIDER}\n"
            "Оберіть дію на клавіатурі нижче 👇\n\n"
            "<i>Зроблено illiaborysov</i>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "help": (
            "🏁 <b>Nürburgring Today Bot — Допомога</b>\n"
            f"{DIVIDER}\n"
            "/start — головне меню\n"
            "/help — ця довідка\n"
            "/language — мова EN / RU / UK / DE\n\n"
            "<b>Клавіатура: жива камера з кольором PIT, розклад, погода та сповіщення.</b>\n\n"
            "<b>Легенда</b>\n"
            "🟢 Відкрито   🟡 Обмежено/Волого   🔴 Закрито/Мокро   ⚪ Невідомо\n\n"
            f"{DIVIDER}\n"
            "<b>Про бота</b>\n"
            "Зроблено <b>illiaborysov</b>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "track_status_wait": "📹 Знімаю живу камеру Nordschleife… це може тривати 30–50 секунд.",
        "track_status_failed": "Не вдалося отримати зображення траси. Спробуйте пізніше.",
        "track_status_caption": "📹 Nordschleife live · PIT {pit_color}",
        "pit_color_green": "🟢 Зелений",
        "pit_color_yellow": "🟡 Жовтий",
        "pit_color_red": "🔴 Червоний",
        "pit_color_black": "⚫ Чорний",
        "please_wait": "⏳ Зачекайте трохи перед наступним запитом.",
        "status_unavailable": "⚪ <b>Статус недоступний</b>",
        "schedule_unreachable": "Не вдалося отримати розклад Nürburgring. Спробуйте пізніше.",
        "no_schedule_today": "Немає даних розкладу для <b>{track}</b> на сьогодні.",
        "open_today": "🟢 <b>ВІДКРИТО СЬОГОДНІ</b>",
        "closed_today": "🔴 <b>ЗАКРИТО СЬОГОДНІ</b>",
        "status_unknown_today": "Не вдалося визначити статус <b>{track}</b> на сьогодні.",
        "open": "ВІДКРИТО",
        "closed": "ЗАКРИТО",
        "status_unavailable_short": "статус недоступний",
        "weekly_title": "📅 <b>{track}</b> — Наст. {days} днів",
        "closed_day": "Закрито",
        "unavailable_day": "Н/д",
        "next_open_title": "⏭ <b>Наступний відкритий день</b> — {track}",
        "today": "Сьогодні",
        "tomorrow": "Завтра",
        "no_open_day": "⚪ Немає відкритого дня впродовж наступних {days} днів.",
        "last_checked": "🔄 <i>Перевірено: {time}</i>",
        "stale_note": "⚠️ <i>Показано кешовані дані, джерело тимчасово недоступне.</i>\n",
        "weather_title": "<b>Погода</b>",
        "weather_unavailable": "🌤 <i>Погода тимчасово недоступна.</i>",
        "weather_stale": "⚠️ <i>Дані про погоду можуть бути застарілими.</i>",
        "humidity_wind": "💧 Вологість {humidity:.0f}%   💨 Вітер {wind:.1f} м/с",
        "track_condition": "🛣 Стан траси (оцінка): {condition}",
        "condition_unknown": "⚪ <b>Невідомо</b>",
        "condition_wet": "🔴 <b>МОКРО</b>",
        "condition_damp": "🟡 <b>ВОЛОГО</b>",
        "condition_dry": "🟢 <b>СУХО</b>",
        "forecast_title": "<b>Прогноз (3г)</b>",
        "forecast_empty": "<i>Немає даних прогнозу.</i>",
        "language_prompt": "🌐 Оберіть мову:",
        "language_set": "✅ Мову встановлено: <b>{language}</b>.",
        "subscribed": "✅ Підписка на сповіщення: <b>{track}</b>.",
        "unsubscribed": "🔕 Відписка від сповіщень: <b>{track}</b>.",
        "notify_opened": "🟢 <b>{track}</b> тепер <b>ВІДКРИТА</b>\n🕒 {periods}",
        "notify_closed": "🔴 <b>{track}</b> тепер <b>ЗАКРИТА</b>",
        "notify_changed": "⚪️ <b>{track}</b> статус змінився: {status}",
        "broadcast_usage": "Використання: /broadcast &lt;повідомлення&gt;",
        "broadcast_denied": "⛔ Немає доступу.",
        "broadcast_done": "✅ Розсилка: {ok} ок, {fail} помилок.",
        "broadcast_empty": "Немає відомих користувачів.",
        "admin_help": (
            "🛠 <b>Адмін-панель</b>\n"
            f"{DIVIDER}\n"
            "/admin_stats — статистика бота\n"
            "/admin_users [сторінка] — список користувачів з пагінацією\n"
            "/admin_user &lt;chat_id&gt; — деталі конкретного користувача\n"
            "/broadcast &lt;повідомлення&gt; — розсилка всім відомим користувачам\n"
            "\n"
            "Підказка: гортайте список кнопками ◀️ ▶️."
        ),
        "admin_stats": (
            "📊 <b>Статистика адмінки</b>\n"
            "Користувачів: <b>{users}</b>\n"
            "Підписок усього: <b>{subs_total}</b>\n"
            "Підписано на Nordschleife: <b>{nord_subs}</b>\n"
            "Підписано на GP-Strecke: <b>{gp_subs}</b>"
        ),
        "admin_users_usage": "Використання: /admin_users [сторінка]",
        "admin_user_usage": "Використання: /admin_user &lt;chat_id&gt;",
        "admin_no_users": "Користувачів не знайдено.",
        "admin_users_title": "👥 <b>Користувачі</b>\nСтор. {page}/{pages} · усього {total}",
        "admin_user_not_found": "Користувача не знайдено.",
        "admin_no_subs": "немає",
        "admin_user_username": "Нік: <b>{username}</b>",
        "admin_user_username_missing": "Нік: <i>не вказано</i>",
        "admin_user_details": (
            "👤 <b>Профіль користувача</b>\n"
            f"{DIVIDER}\n"
            "Ім'я: {profile_link}\n"
            "Chat ID: <code>{chat_id}</code>\n"
            "{username_line}\n"
            "Мова: <b>{user_lang}</b>\n"
            "Створено: {created_at}\n"
            "Оновлено: {updated_at}\n"
            "Підписки: {subscriptions}"
        ),
        "admin_btn_refresh": "🔄 Оновити",
        "admin_btn_stats": "📊 Статистика",
        "admin_btn_prev": "◀️ Назад",
        "admin_btn_next": "Далі ▶️",
        "admin_btn_open_profile": "🔗 Відкрити профіль",
        "admin_btn_back_users": "⬅️ До списку",
        "placeholder": "Оберіть дію…",
        "lang_en": "English",
        "lang_ru": "Русский",
        "lang_uk": "Українська",
        "lang_de": "Deutsch",
    },
    "de": {
        "btn.track_status": "📹 Nordschleife Livebild",
        "btn.today_all": "🚦 Heute — Beide Strecken",
        "btn.today_nord": "🏁 Nordschleife Heute",
        "btn.today_gp": "🏎 GP-Strecke Heute",
        "btn.week_nord": "📅 Nordschleife Woche",
        "btn.week_gp": "📅 GP-Strecke Woche",
        "btn.next_nord": "⏭ Nächste Öffnung — Nordschleife",
        "btn.next_gp": "⏭ Nächste Öffnung — GP",
        "btn.notify_nord": "🔔 Notify Nordschleife",
        "btn.notify_gp": "🔔 Notify GP",
        "btn.help": "ℹ️ Hilfe",
        "btn.language": "🌐 Sprache",
        "welcome": (
            "🏁 <b>Nürburgring Today Bot</b>\n"
            f"{DIVIDER}\n"
            "Wähle eine Option über die Tastatur unten 👇\n\n"
            "<i>Made by illiaborysov</i>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "help": (
            "🏁 <b>Nürburgring Today Bot — Hilfe</b>\n"
            f"{DIVIDER}\n"
            "/start — Hauptmenü\n"
            "/help — diese Hilfe\n"
            "/language — Sprache EN / RU / UK / DE\n\n"
            "<b>Tastatur: Livebild mit PIT-Farbanzeige, Zeitplan, Wetter und Benachrichtigungen.</b>\n\n"
            "<b>Legende</b>\n"
            "🟢 Offen   🟡 Eingeschränkt/Feucht   🔴 Geschlossen/Nass   ⚪ Unbekannt\n\n"
            f"{DIVIDER}\n"
            "<b>Über</b>\n"
            "Made by <b>illiaborysov</b>\n"
            "<i>Data sourced from nuerburgring.de · Built for the track. Made for the Nordschleife.</i>"
        ),
        "track_status_wait": "📹 Nordschleife-Livebild wird aufgenommen… das kann 30–50 Sekunden dauern.",
        "track_status_failed": "Das Livebild der Strecke konnte nicht aufgenommen werden. Bitte später erneut versuchen.",
        "track_status_caption": "📹 Nordschleife live · PIT {pit_color}",
        "pit_color_green": "🟢 Grün",
        "pit_color_yellow": "🟡 Gelb",
        "pit_color_red": "🔴 Rot",
        "pit_color_black": "⚫ Schwarz",
        "please_wait": "⏳ Bitte warte kurz vor der nächsten Anfrage.",
        "status_unavailable": "⚪ <b>Status nicht verfügbar</b>",
        "schedule_unreachable": "Nürburgring-Zeitplan derzeit nicht erreichbar. Bitte später erneut versuchen.",
        "no_schedule_today": "Keine Zeitplandaten für <b>{track}</b> heute.",
        "open_today": "🟢 <b>HEUTE OFFEN</b>",
        "closed_today": "🔴 <b>HEUTE GESCHLOSSEN</b>",
        "status_unknown_today": "Status für <b>{track}</b> heute nicht bestimmbar.",
        "open": "OFFEN",
        "closed": "GESCHLOSSEN",
        "status_unavailable_short": "Status nicht verfügbar",
        "weekly_title": "📅 <b>{track}</b> — Nächste {days} Tage",
        "closed_day": "Geschlossen",
        "unavailable_day": "Nicht verfügbar",
        "next_open_title": "⏭ <b>Nächster Offener Tag</b> — {track}",
        "today": "Heute",
        "tomorrow": "Morgen",
        "no_open_day": "⚪ Kein offener Tag in den nächsten {days} Tagen.",
        "last_checked": "🔄 <i>Zuletzt geprüft: {time}</i>",
        "stale_note": "⚠️ <i>Zwischengespeicherte Daten, Quelle vorübergehend nicht erreichbar.</i>\n",
        "weather_title": "<b>Wetter</b>",
        "weather_unavailable": "🌤 <i>Wetterdaten vorübergehend nicht verfügbar.</i>",
        "weather_stale": "⚠️ <i>Wetterdaten könnten veraltet sein.</i>",
        "humidity_wind": "💧 Luftfeuchtigkeit {humidity:.0f}%   💨 Wind {wind:.1f} m/s",
        "track_condition": "🛣 Streckenzustand (Schätzung): {condition}",
        "condition_unknown": "⚪ <b>Unbekannt</b>",
        "condition_wet": "🔴 <b>NASS</b>",
        "condition_damp": "🟡 <b>FEUCHT</b>",
        "condition_dry": "🟢 <b>TROCKEN</b>",
        "forecast_title": "<b>Prognose (3h)</b>",
        "forecast_empty": "<i>Keine Prognosedaten verfügbar.</i>",
        "language_prompt": "🌐 Sprache wählen:",
        "language_set": "✅ Sprache gesetzt: <b>{language}</b>.",
        "subscribed": "✅ Benachrichtigungen aktiv für <b>{track}</b>.",
        "unsubscribed": "🔕 Benachrichtigungen aus für <b>{track}</b>.",
        "notify_opened": "🟢 <b>{track}</b> ist jetzt <b>OFFEN</b>\n🕒 {periods}",
        "notify_closed": "🔴 <b>{track}</b> ist jetzt <b>GESCHLOSSEN</b>",
        "notify_changed": "⚪️ <b>{track}</b> Status geändert: {status}",
        "broadcast_usage": "Nutzung: /broadcast &lt;Nachricht&gt;",
        "broadcast_denied": "⛔ Nicht autorisiert.",
        "broadcast_done": "✅ Broadcast an {ok} Chats ({fail} Fehler).",
        "broadcast_empty": "Keine bekannten Nutzer.",
        "admin_help": (
            "🛠 <b>Admin-Bereich</b>\n"
            f"{DIVIDER}\n"
            "/admin_stats — Bot-Statistik\n"
            "/admin_users [Seite] — Nutzerliste mit Pagination\n"
            "/admin_user &lt;chat_id&gt; — Details zu einem Nutzer\n"
            "/broadcast &lt;Nachricht&gt; — an alle bekannten Nutzer senden\n"
            "\n"
            "Tipp: mit ◀️ ▶️ durch die Liste blättern."
        ),
        "admin_stats": (
            "📊 <b>Admin-Statistik</b>\n"
            "Nutzer: <b>{users}</b>\n"
            "Abos gesamt: <b>{subs_total}</b>\n"
            "Nordschleife-Abonnenten: <b>{nord_subs}</b>\n"
            "GP-Strecke-Abonnenten: <b>{gp_subs}</b>"
        ),
        "admin_users_usage": "Nutzung: /admin_users [Seite]",
        "admin_user_usage": "Nutzung: /admin_user &lt;chat_id&gt;",
        "admin_no_users": "Keine Nutzer gefunden.",
        "admin_users_title": "👥 <b>Nutzer</b>\nSeite {page}/{pages} · gesamt {total}",
        "admin_user_not_found": "Nutzer nicht gefunden.",
        "admin_no_subs": "keine",
        "admin_user_username": "Username: <b>{username}</b>",
        "admin_user_username_missing": "Username: <i>nicht gesetzt</i>",
        "admin_user_details": (
            "👤 <b>Nutzerprofil</b>\n"
            f"{DIVIDER}\n"
            "Name: {profile_link}\n"
            "Chat ID: <code>{chat_id}</code>\n"
            "{username_line}\n"
            "Sprache: <b>{user_lang}</b>\n"
            "Erstellt: {created_at}\n"
            "Aktualisiert: {updated_at}\n"
            "Abos: {subscriptions}"
        ),
        "admin_btn_refresh": "🔄 Aktualisieren",
        "admin_btn_stats": "📊 Statistik",
        "admin_btn_prev": "◀️ Zurück",
        "admin_btn_next": "Weiter ▶️",
        "admin_btn_open_profile": "🔗 Profil öffnen",
        "admin_btn_back_users": "⬅️ Zur Liste",
        "placeholder": "Option wählen…",
        "lang_en": "English",
        "lang_ru": "Русский",
        "lang_uk": "Українська",
        "lang_de": "Deutsch",
    },
}


def normalize_lang(lang: str | None) -> str:
    if lang in SUPPORTED_LANGUAGES:
        return lang  # type: ignore[return-value]
    return DEFAULT_LANGUAGE


def t(lang: str | None, key: str, **kwargs: object) -> str:
    language = normalize_lang(lang)
    catalog = CATALOGS.get(language) or CATALOGS[DEFAULT_LANGUAGE]
    template = catalog.get(key) or CATALOGS[DEFAULT_LANGUAGE].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template


def button_label(lang: str | None, button_key: str) -> str:
    return t(lang, f"btn.{button_key}")


def button_key_from_text(text: str) -> str | None:
    for lang in SUPPORTED_LANGUAGES:
        for key in BUTTON_KEYS:
            if button_label(lang, key) == text:
                return key
    return None


def track_label(track_key: str) -> str:
    return TRACK_LABELS.get(track_key, track_key)
