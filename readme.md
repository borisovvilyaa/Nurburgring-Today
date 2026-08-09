# Nürburgring Today Bot

A Telegram bot for live Nürburgring track status (**Nordschleife** and **GP-Strecke**), weather, and open/closed notifications. UI languages: EN / RU / UK / DE.

## Features

- Today status (both tracks or each separately), 7-day schedule, next open day
- Weather at Nürburg with estimated track condition (dry / damp / wet) and a 3h forecast
- Subscriptions with automatic alerts on status change (open / closed)
- Reply keyboard localized to the user’s language
- Rate limiting and per-user provisioning in SQLite
- In-memory TTL cache: schedule 90s, weather 24h, forecast 3h
- Optional Prometheus `/metrics` endpoint
- Admin `/broadcast` command
- **Polling** (default) and **webhook** modes

Estimated track condition is a weather heuristic, not an official track status.

## Quick start

```bash
git clone git@github.com:borisovvilyaa/Nurburgring-Today.git
cd Nurburgring-Today
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Set at least `BOT_TOKEN` in `.env` (from [@BotFather](https://t.me/BotFather)), then:

```bash
python main.py
```

You should see polling start in the logs. No public URL is required.

## Commands & menu

| Action | How |
| --- | --- |
| Start / main menu | `/start` |
| Help | `/help` or Help button |
| Language | `/language` or Language → EN / RU / UK / DE |
| Today (both tracks) | Today button |
| Today / week / next open | Nordschleife / GP buttons |
| Notifications | Notify Nord / Notify GP (toggle) |
| Broadcast | `/broadcast <text>` — only chats listed in `ADMIN_CHAT_IDS` |

## Environment variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `BOT_TOKEN` | yes | — | Telegram Bot API token |
| `RING_PROXY_URL` | no | Cloud Run proxy in `bot/config.py` | Schedule JSON source |
| `OPENWEATHER_API_KEY` | no* | empty | Weather disabled if unset |
| `ADMIN_CHAT_IDS` | for broadcast | empty | Comma-separated chat IDs |
| `BOT_MODE` | no | `polling` | `polling` or `webhook` |
| `WEBHOOK_URL` | for webhook | — | Public HTTPS origin |
| `WEBHOOK_PATH` | no | `/webhook` | Webhook path |
| `PORT` | no | `8080` | aiohttp port (webhook) |
| `METRICS_PORT` | no | off | In polling: dedicated `/metrics` port |
| `SQLITE_PATH` | no | `./bot.db` | SQLite file path |
| `RATE_LIMIT_SECONDS` | no | `2.0` | Per-user rate limit |
| `NOTIFY_POLL_SECONDS` | no | `90` | Status check interval |
| `LOG_LEVEL` | no | `INFO` | Log level |
| `LOG_FILE` | no | `bot.log` | Rotating file log |

\* Without `OPENWEATHER_API_KEY` the bot still starts; weather blocks are skipped.

Minimal `.env` example:

```env
BOT_TOKEN=your_telegram_bot_token_here
OPENWEATHER_API_KEY=your_openweather_api_key_here
ADMIN_CHAT_IDS=123456789
LOG_LEVEL=INFO
LOG_FILE=bot.log
```

Full placeholder list: [`.env.example`](.env.example).

## Webhook mode

```env
BOT_MODE=webhook
WEBHOOK_URL=https://your-domain.example.com
# WEBHOOK_PATH=/webhook
# PORT=8080
```

```bash
python main.py
```

The webhook is registered at `${WEBHOOK_URL}${WEBHOOK_PATH}`. In webhook mode, `/metrics` is served on the same `PORT`.

## Tests

```bash
pytest
```

Schedule and weather fixtures live under `tests/fixtures/`.

## Project structure

```
.
├── main.py                 # polling / webhook, logging, metrics
├── bot/
│   ├── cache.py            # TTL cache
│   ├── config.py           # env + track/timezone constants
│   ├── handlers.py         # commands and reply/callback handlers
│   ├── http_fetch.py       # ring proxy + OpenWeather
│   ├── i18n.py             # EN / RU / UK / DE
│   ├── keyboards.py
│   ├── metrics.py          # Prometheus text exporter
│   ├── middleware.py       # rate limit, ensure user
│   ├── notify.py           # background status polling
│   ├── schedule.py         # schedule parsing and message builders
│   ├── storage.py          # SQLite (users, lang, subs, last status)
│   └── weather.py          # weather, forecast, condition estimate
├── tests/
├── .env.example
├── pytest.ini
└── requirements.txt
```

## Data & deployment

- **SQLite** (`SQLITE_PATH`) stores users, language, subscriptions, and last-seen track status. Mount a persistent volume in containers, or `bot.db` is lost on redeploy.
- **Cache** is in-memory only and cleared on restart.
- Schedule comes from `RING_PROXY_URL` (proxy over Nürburgring data); weather from [OpenWeather](https://openweathermap.org/).
- Schedule timezone: `Europe/Berlin`.
- Suitable for a VPS, Fly.io with a volume, or similar long-running hosts with durable storage.

## Dependencies

```
aiogram==3.13.1
httpx==0.27.2
python-dotenv==1.0.1
aiosqlite==0.20.0
pytest==8.3.4
pytest-asyncio==0.24.0
```

`aiohttp` is pulled in transitively via aiogram (webhook + metrics server).

## Security

Do not commit `.env` — only `.env.example` belongs in the repo. Keep secrets (`BOT_TOKEN`, `OPENWEATHER_API_KEY`) out of git; `.gitignore` already excludes `.env`, `bot.db`, and logs.

## License / credits

Made by [@illiaborysov](https://t.me/illiaborysov)

Schedule data via proxy over [nuerburgring.de](https://nuerburgring.de). Built for the track. Made for the Nordschleife.
