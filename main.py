from __future__ import annotations

import asyncio
import logging
from logging.handlers import RotatingFileHandler

import httpx
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from bot.config import (
    BOT_MODE,
    BOT_TOKEN,
    LOG_FILE,
    LOG_LEVEL,
    METRICS_PORT,
    OPENWEATHER_API_KEY,
    PORT,
    SQLITE_PATH,
    WEBHOOK_PATH,
    WEBHOOK_URL,
)
from bot.handlers import router
from bot.metrics import metrics
from bot.middleware import EnsureUserMiddleware, RateLimitMiddleware
from bot.notify import notify_loop
from bot.storage import Storage

logger = logging.getLogger("nurburgring_bot")


def setup_logging() -> None:
    logger.setLevel(LOG_LEVEL)
    if not logger.handlers:
        console = logging.StreamHandler()
        console.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-8s %(name)s: %(message)s")
        )
        logger.addHandler(console)

        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-8s %(name)s: %(message)s")
        )
        logger.addHandler(file_handler)

    logging.basicConfig(level=LOG_LEVEL)


def build_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.message.middleware(EnsureUserMiddleware())
    dispatcher.message.middleware(RateLimitMiddleware())
    dispatcher.callback_query.middleware(EnsureUserMiddleware())
    dispatcher.include_router(router)
    return dispatcher


async def metrics_handler(_request: web.Request) -> web.Response:
    return web.Response(text=metrics.prometheus_text(), content_type="text/plain")


async def run_polling(bot: Bot, dispatcher: Dispatcher, storage: Storage) -> None:
    stop_event = asyncio.Event()
    async with httpx.AsyncClient(timeout=10.0) as http_client:
        notify_task = asyncio.create_task(
            notify_loop(bot, storage, http_client, stop_event)
        )
        metrics_runner: web.AppRunner | None = None
        try:
            if METRICS_PORT:
                metrics_app = web.Application()
                metrics_app.router.add_get("/metrics", metrics_handler)
                metrics_runner = web.AppRunner(metrics_app)
                await metrics_runner.setup()
                site = web.TCPSite(metrics_runner, "0.0.0.0", METRICS_PORT)
                await site.start()
                logger.info("Metrics endpoint on :%s/metrics", METRICS_PORT)

            await dispatcher.start_polling(
                bot,
                http_client=http_client,
                storage=storage,
            )
        finally:
            stop_event.set()
            notify_task.cancel()
            try:
                await notify_task
            except asyncio.CancelledError:
                pass
            if metrics_runner is not None:
                await metrics_runner.cleanup()


async def run_webhook(bot: Bot, dispatcher: Dispatcher, storage: Storage) -> None:
    if not WEBHOOK_URL:
        raise RuntimeError("WEBHOOK_URL is required when BOT_MODE=webhook")

    stop_event = asyncio.Event()
    http_client = httpx.AsyncClient(timeout=10.0)
    notify_task = asyncio.create_task(
        notify_loop(bot, storage, http_client, stop_event)
    )

    app = web.Application()
    app["http_client"] = http_client
    app["storage"] = storage

    async def on_startup(app_: web.Application) -> None:
        await bot.set_webhook(f"{WEBHOOK_URL.rstrip('/')}{WEBHOOK_PATH}")
        logger.info("Webhook set to %s%s", WEBHOOK_URL, WEBHOOK_PATH)

    async def on_shutdown(app_: web.Application) -> None:
        stop_event.set()
        notify_task.cancel()
        try:
            await notify_task
        except asyncio.CancelledError:
            pass
        await bot.delete_webhook(drop_pending_updates=False)
        await http_client.aclose()
        await storage.close()
        await bot.session.close()
        logger.info("Webhook shutdown complete")

    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    app.router.add_get("/metrics", metrics_handler)

    SimpleRequestHandler(
        dispatcher=dispatcher,
        bot=bot,
        http_client=http_client,
        storage=storage,
    ).register(app, path=WEBHOOK_PATH)
    setup_application(app, dispatcher, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info("Webhook server listening on :%s%s", PORT, WEBHOOK_PATH)

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()


async def main() -> None:
    setup_logging()

    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is required")

    if not OPENWEATHER_API_KEY:
        logger.warning("OPENWEATHER_API_KEY is not set, weather features will be disabled.")

    storage = await Storage.connect(SQLITE_PATH)
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = build_dispatcher()

    try:
        if BOT_MODE == "webhook":
            await run_webhook(bot, dispatcher, storage)
        else:
            await run_polling(bot, dispatcher, storage)
    finally:
        if BOT_MODE != "webhook":
            await storage.close()
            await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
