# 1. اول این کدهایی که بهت دادم (برای ساخت وب‌سایت)
from flask import Flask
from threading import Thread
import os

app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 8080)))

def keep_alive():
    t = Thread(target=run)
    t.start()

keep_alive()

# 2. بعد از این، کدهای اصلی خودت که از قبل بود شروع میشه (مثل import ها و بقیه)
import telebot
# ... بقیه کدهای ربات
"""
نقطه ورود اصلی ربات شاهان پارس
"""

import logging
import os
import sys

# اضافه کردن ریشه پروژه به path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

from config.settings import get_settings
from database.base import init_db
from handlers.start import start_command, profile_handler
from handlers.castle import (
    castle_handler,
    resources_handler,
    buildings_callback,
    collect_resources_callback,
)
from handlers.army import army_handler, train_troops_callback
from handlers.attack import attack_handler, find_opponent_callback
from handlers.alliance import alliance_handler

# لاگ
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def post_init(application: Application):
    """بعد از استارت ربات"""
    await init_db()
    logger.info("✅ دیتابیس آماده شد.")
    logger.info("🏰 ربات شاهان پارس آماده خدمت است!")


def main():
    settings = get_settings()

    if not settings.BOT_TOKEN or settings.BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        logger.error("❌ BOT_TOKEN تنظیم نشده! روی Render متغیر محیطی BOT_TOKEN را اضافه کنید.")
        sys.exit(1)

    app = (
        Application.builder()
        .token(settings.BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    # ---------- دستورات ----------
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("profile", profile_handler))
    app.add_handler(CommandHandler("castle", castle_handler))
    app.add_handler(CommandHandler("resources", resources_handler))
    app.add_handler(CommandHandler("army", army_handler))
    app.add_handler(CommandHandler("attack", attack_handler))

    # ---------- دکمه‌های منوی پایین (فارسی) ----------
    app.add_handler(MessageHandler(filters.Regex("^🏰 قلعه من$"), castle_handler))
    app.add_handler(MessageHandler(filters.Regex("^💰 منابع$"), resources_handler))
    app.add_handler(MessageHandler(filters.Regex("^⚔️ ارتش$"), army_handler))
    app.add_handler(MessageHandler(filters.Regex("^🗡️ حمله$"), attack_handler))
    app.add_handler(MessageHandler(filters.Regex("^👥 اتحاد$"), alliance_handler))
    app.add_handler(MessageHandler(filters.Regex("^👑 هویت شاه$|^پروفایل$"), profile_handler))

    # دستورات متنی فارسی (بدون دکمه)
    app.add_handler(MessageHandler(filters.Regex("^(قلعه من|قلعه)$"), castle_handler))
    app.add_handler(MessageHandler(filters.Regex("^(منابع|خزانه)$"), resources_handler))
    app.add_handler(MessageHandler(filters.Regex("^(ارتش|لشکر)$"), army_handler))
    app.add_handler(MessageHandler(filters.Regex("^(حمله|نبرد)$"), attack_handler))
    app.add_handler(MessageHandler(filters.Regex("^(اتحاد|قبیله)$"), alliance_handler))

    # ---------- Callback ها ----------
    app.add_handler(CallbackQueryHandler(buildings_callback, pattern="^buildings_list$"))
    app.add_handler(CallbackQueryHandler(collect_resources_callback, pattern="^collect_resources$"))
    app.add_handler(CallbackQueryHandler(train_troops_callback, pattern="^train_troops$"))
    app.add_handler(CallbackQueryHandler(find_opponent_callback, pattern="^find_opponent$"))

    # هندلر عمومی برای دکمه‌های باقی‌مانده (موقت)
    async def todo_callback(update, context):
        query = update.callback_query
        await query.answer("این بخش به زودی اضافه می‌شود 🚧", show_alert=True)

    app.add_handler(CallbackQueryHandler(todo_callback))

    logger.info("🚀 در حال راه‌اندازی ربات...")
    app.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
