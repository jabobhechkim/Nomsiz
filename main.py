import asyncio
import json
import logging
import os
import re
import time
from pathlib import Path
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import FSInputFile, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from yt_dlp import YoutubeDL

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

TOKEN            = os.getenv("BOT_TOKEN", "")
CHANNEL_USERNAME = os.getenv("CHANNEL_USERNAME", "@dls26akks")
HEALTH_PORT      = int(os.getenv("PORT", 8000))
BOT_USERNAME: str = ""

BASE_DIR = Path(__file__).parent
DL_DIR   = BASE_DIR / "downloads"
HIST_FILE   = BASE_DIR / "history.json"
FILEID_FILE = BASE_DIR / "fileid_cache.json"
DL_DIR.mkdir(exist_ok=True)

MAX_HISTORY      = 10
PAGE_SIZE        = 10
SEARCH_COUNT     = 20
SEARCH_CACHE_TTL = 600
VIDEO_MAX_MB     = 48
TG_FILE_LIMIT    = 49 * 1024 * 1024

URL_RE = re.compile(
    r"https?://(?:www\.)?(?:youtube\.com|youtu\.be|instagram\.com|tiktok\.com|"
    r"t\.me|facebook\.com|fb\.watch|twitter\.com|x\.com|vimeo\.com|"
    r"ok\.ru|vk\.com|dailymotion\.com|soundcloud\.com)[^\s]*",
    re.IGNORECASE,
)

_YT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}
_YT_EXTRACTOR_ARGS = {
    "youtube": {
        "player_client": ["web", "android"],
        "player_skip":   ["webpage", "config"],
    }
}

# --- RENDERDA BOT DOIMIYLIGINI TA'MINLOVCHI QISM ---

async def handle_health(request):
    """Render sog'liqni tekshirish (Health Check) tizimi uchun javob"""
    return web.Response(text="Bot is running alive!", status=200)

async def main():
    if not TOKEN:
        logger.error("BOT_TOKEN topilmadi! Muhit o'zgaruvchilarini tekshiring.")
        return

    # Bot va Dispatcher obyektlarini eng xavfsiz va tezkor usulda ishga tushiramiz
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    global BOT_USERNAME
    bot_info = await bot.get_me()
    BOT_USERNAME = bot_info.username
    logger.info(f"@{BOT_USERNAME} muvaffaqiyatli yuklandi.")

    # Render majburiy talab qiladigan ichki veb-serverni sozlaymiz
    app = web.Application()
    app.router.add_get("/", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", HEALTH_PORT)
    
    logger.info(f"Health check server {HEALTH_PORT}-portda ishlamoqda...")
    await site.start()

    # Botni xabarlarni qabul qilish (polling) rejimida doimiy faollashtiramiz
    try:
        logger.info("Bot polling rejimi muvaffaqiyatli boshlandi.")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot to'xtatildi.")
