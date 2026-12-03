"""
هندلر شروع و منوی اصلی
"""

from telegram import Update
from telegram.ext import ContextTypes

from database.base import AsyncSessionLocal
from services.player_service import get_or_create_player
from keyboards.main_menu import main_menu_keyboard
from utils.messages import format_welcome, format_profile


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دستور /start و خوش‌آمدگویی"""
    user = update.effective_user
    async with AsyncSessionLocal() as session:
        player = await get_or_create_player(
            session,
            telegram_id=user.id,
            username=user.username,
            full_name=user.full_name or "شاه ناشناس",
        )

        text = format_welcome(player)
        await update.message.reply_text(
            text,
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )


async def profile_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش پروفایل بازیکن"""
    user = update.effective_user
    async with AsyncSessionLocal() as session:
        from services.player_service import get_player_by_telegram_id
        player = await get_player_by_telegram_id(session, user.id)
        if not player:
            await update.message.reply_text("ابتدا /start را بزنید.")
            return

        text = format_profile(player)
        await update.message.reply_text(text, parse_mode="HTML")
      
