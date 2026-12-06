import asyncio
import logging
import os
import sys
import time

from aiohttp import web
from pyrogram import idle

import database as db
from clients import bot, user
from config import (
    ADMIN_IDS,
    API_HASH,
    API_ID,
    BOT_TOKEN,
    MONGO_URI,
    PORT,
    SESSION_STRING,
    WORK_DIR,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logging.getLogger("pyrogram").setLevel(logging.WARNING)
log = logging.getLogger("rbot")

START_TS = time.time()
_runner = None


def preflight():
    missing = []
    for key, val in (
        ("API_ID", API_ID),
        ("API_HASH", API_HASH),
        ("BOT_TOKEN", BOT_TOKEN),
        ("SESSION_STRING", SESSION_STRING),
        ("MONGO_URI", MONGO_URI),
        ("ADMIN_IDS", ADMIN_IDS),
    ):
        if not val:
            missing.append(key)
    if missing:
        log.error("Missing env vars: %s", ", ".join(missing))
        sys.exit(1)


async def health(_request):
    return web.Response(text=f"OK uptime={int(time.time() - START_TS)}s")


async def start_web():
    global _runner
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    _runner = web.AppRunner(app)
    await _runner.setup()
    await web.TCPSite(_runner, "0.0.0.0", PORT).start()
    log.info("health server on :%s", PORT)


async def main():
    preflight()
    os.makedirs(WORK_DIR, exist_ok=True)

    await db.init()
    log.info("database ready")

    await start_web()

    await bot.start()
    log.info("bot client started")

    await user.start()
    me = await user.get_me()
    log.info("userbot: %s (%s)", me.first_name, me.id)

    bme = await bot.get_me()
    log.info("bot online: @%s", bme.username)

    try:
        await idle()
    finally:
        log.info("shutting down")
        if _runner:
            await _runner.cleanup()
        await bot.stop()
        await user.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
