"""
فصل ۵: جنگ و نبرد - منطق شبیه کلش
"""

from telegram import Update
from telegram.ext import ContextTypes

from database.base import AsyncSessionLocal
from services.player_service import get_player_by_telegram_id
from keyboards.main_menu import attack_keyboard
from utils.messages import glass_box


async def attack_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    async with AsyncSessionLocal() as session:
        player = await get_player_by_telegram_id(session, user.id)
        if not player:
            await update.message.reply_text("ابتدا /start را بزنید.")
            return

        text = glass_box(
            "🗡️ میدان نبرد",
            f"""
🏆 جام شما: <b>{player.trophies}</b>
⚔️ پیروزی‌های حمله: {player.attack_wins}
🛡️ پیروزی‌های دفاع: {player.defense_wins}

برای جستجوی حریف روی دکمه زیر بزنید.
سیستم تطبیق بر اساس سطح قلعه و جام کار می‌کند (شبیه کلش).
"""
        )
        await update.message.reply_text(
            text,
            reply_markup=attack_keyboard(),
            parse_mode="HTML",
        )


async def find_opponent_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("در حال جستجوی حریف...")

    # TODO: پیاده‌سازی کامل مچ‌میکینگ
    # فعلاً پیام موقت
    text = """
🔍 <b>جستجوی حریف</b>

این بخش به زودی کامل می‌شود.

منطق پیشنهادی (شبیه کلش):
1. پیدا کردن بازیکنان با سطح قلعه نزدیک
2. بررسی جام (±۱۰۰ تا ۲۰۰)
3. نمایش اطلاعات حریف + منابع قابل غارت
4. دکمه «حمله» یا «بعدی»
5. شبیه‌سازی نبرد بر اساس نیروها و دفاع
"""
    await query.edit_message_text(text, parse_mode="HTML")
  
