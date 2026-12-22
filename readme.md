# Nürburgring Today

**Python · aiogram · HTTPX · SQLite · Telegram**

A driver planning a trip to the Nürburgring can check both circuits in one Telegram message, look ahead seven days and subscribe to opening changes for just one track. It can also capture the live Nordschleife panorama and classify the PIT indicator color. The bot supports English, German, Ukrainian and Russian.

[Offline preview](#offline-preview) · [Run the bot](#quick-start) · [Configuration](#environment-variables) · [Tests](#tests)

## Offline preview

This example uses [recorded test inputs](tests/fixtures) for 9 August 2026. The weather-based surface estimate is unofficial. Check the circuit’s own notices before travelling.

```text
🏁 Nürburgring
📅 Sunday, 09 August 2026
━━━━━━━━━━━━━━━━━━━
🟢 Nordschleife: OPEN
   🕒 09:00–19:00
🔴 GP-Strecke: CLOSED
━━━━━━━━━━━━━━━━━━━
Weather
☁️ 18°C, broken clouds
💧 Humidity 72%   💨 Wind 3.2 m/s
🛣 Track condition (estimate): 🟢 DRY
━━━━━━━━━━━━━━━━━━━
🔄 Last checked: 12:00
```

Try the same reply in German. The [preview script](preview.py) calls the bot’s message builder with a fixed clock. It needs no credentials and makes no network requests.

```bash
git clone https://github.com/borisovvilyaa/Nurburgring-Today.git
cd Nurburgring-Today
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python preview.py de
```

Use `en`, `de`, `uk` or `ru` to switch languages.

## How alerts work

```mermaid
flowchart LR
  A[Schedule feed] --> B[Parse each circuit in Berlin time]
  B --> C{Saved state?}
  C -->|First reading| D[Store baseline in SQLite]
  C -->|Unchanged| E[Skip notification]
  C -->|Changed| F[Save state and notify subscribers]
```

The [notification loop](bot/notify.py) compares the opening flag, status text and opening periods. A change from 09:00–19:00 to 09:00–17:00 can trigger an alert even if the track is still open. Missing schedule data skips the check. [SQLite](bot/storage.py) keeps subscriptions and the last known state across restarts.

The [HTTP client](bot/http_fetch.py) caches schedule data for 90 seconds, current weather for 24 hours and forecasts for three hours. The bot also supports per-user rate limiting, optional Prometheus metrics and administrator broadcasts.

## Live camera and PIT color recognition

The live-camera button captures the Nordschleife panorama and sends three views to Telegram: the PIT status board, the displayed time and the full scene. A caption reports the detected PIT frame color.

```mermaid
flowchart LR
  A[Official panorama] --> B[Headless Chromium via Selenium]
  B --> C[Replay viewer navigation]
  C --> D[Capture and crop PIT board]
  D --> E[OpenCV HSV color masks]
  E --> F{Frame spans the crop?}
  F -->|Yes| G[Green / yellow / red]
  F -->|No| H[Black fallback]
  D --> I[Time and full panorama]
  G --> J[Telegram photo group]
  H --> J
  I --> J
```

The [color classifier](bot/color_classifier.py) checks whether a candidate color forms a large frame across the PIT crop, so a similarly colored patch inside the panorama does not become the status. Morphological closing bridges small gaps caused by reflections. The [capture pipeline](bot/panorama.py) opens the panorama, replays saved viewer navigation and extracts the PIT board, time and full scene. This is deterministic OpenCV image processing; it does not use a trained model and it reports the camera's PIT indicator color, not an official circuit-open status.

The camera feature needs Chrome or Chromium. Selenium Manager can locate a driver automatically when it can reach the network. Set `CHROME_BINARY` or `CHROMEDRIVER_BINARY` when the browser binaries are installed in custom locations. The live camera endpoint can be changed with `PANORAMA_URL`.

## Quick start

After installing the dependencies above, copy the configuration template.

```bash
cp .env.example .env
```

Set `BOT_TOKEN` from [@BotFather](https://t.me/BotFather) and supply a `RING_PROXY_URL` that returns JSON matching the [schedule fixture](tests/fixtures/ring_schedule.json). The proxy is hosted separately. Weather is optional.

```bash
python main.py
```

Polling is the default and needs no public webhook URL.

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
| `RING_PROXY_URL` | for schedule data | unset | Schedule JSON source |
| `OPENWEATHER_API_KEY` | no* | empty | Weather disabled if unset |
| `PANORAMA_URL` | no | Nürburgring Nordschleife panorama | Live camera page |
| `PANORAMA_CACHE_TTL_SECONDS` | no | `60` | Reuse a recent panorama capture |
| `CHROME_BINARY` | no | Selenium default | Chrome or Chromium executable |
| `CHROMEDRIVER_BINARY` | no | Selenium Manager | Optional driver executable |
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
RING_PROXY_URL=https://your-proxy.example/schedule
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
python -m pytest -q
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
│   ├── color_classifier.py # PIT indicator color recognition with OpenCV
│   ├── panorama.py         # camera capture, crop and color pipeline
│   ├── data/recorded_actions.json # deterministic panorama viewer navigation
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

## Security

Do not commit `.env` — only `.env.example` belongs in the repo. Keep secrets (`BOT_TOKEN`, `OPENWEATHER_API_KEY`) out of git; `.gitignore` already excludes `.env`, `bot.db`, and logs.

## License / credits

Made by [@illiaborysov](https://t.me/illiaborysov)

Schedule data via proxy over [nuerburgring.de](https://nuerburgring.de). Built for the track. Made for the Nordschleife.
