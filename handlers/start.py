from telegram import Update
from telegram.ext import ContextTypes
from database import SessionLocal
from utils.game_utils import get_or_create_player, update_resources
from keyboards import main_menu

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id, user.username)
        update_resources(player)
        db.commit()

        text = (
            f"سلام {user.first_name}!\n\n"
            f"👑 به **شاهان پارس** خوش آمدی!\n"
            f"پادشاهی: {player.kingdom_name}\n"
            f"منطقه: {player.region}\n"
            f"سطح: {player.level}\n\n"
            "از منوی پایین یا دستورات فارسی استفاده کن.\n"
            "برای شروع سریع، ساختمان‌ها را ارتقا بده و نیرو آموزش بده."
        )
        await update.message.reply_text(text, reply_markup=main_menu(), parse_mode="Markdown")
    finally:
        db.close()

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        update_resources(player)
        db.commit()
        text = (
            f"📊 **پروفایل**\n"
            f"نام پادشاهی: {player.kingdom_name}\n"
            f"سطح: {player.level}\n"
            f"تجربه: {player.experience}\n"
            f"منطقه: {player.region}\n"
            f"فناوری‌ها: {len(player.technologies or [])}"
        )
        await update.message.reply_text(text, parse_mode="Markdown")
    finally:
        db.close()
