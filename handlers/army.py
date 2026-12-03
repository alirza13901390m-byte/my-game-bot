"""
فصل ۴: ارتش و نیروهای نظامی
"""

from telegram import Update
from telegram.ext import ContextTypes
from sqlalchemy import select

from database.base import AsyncSessionLocal
from services.player_service import get_player_by_telegram_id
from models.army import Troop, TROOP_INFO, TroopType
from keyboards.main_menu import army_keyboard
from utils.messages import glass_box


async def army_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    async with AsyncSessionLocal() as session:
        player = await get_player_by_telegram_id(session, user.id)
        if not player:
            await update.message.reply_text("ابتدا /start را بزنید.")
            return

        result = await session.execute(
            select(Troop).where(Troop.player_id == player.id)
        )
        troops = result.scalars().all()

        lines = []
        total_space = 0
        for t in troops:
            if t.quantity > 0:
                info = t.get_info()
                emoji = info.get("emoji", "⚔️")
                name = info.get("name", t.troop_type)
                space = info.get("housing_space", 1) * t.quantity
                total_space += space
                lines.append(f"{emoji} {name} ×{t.quantity} (سطح {t.level})")

        troops_text = "\n".join(lines) if lines else "هنوز نیرویی آموزش نداده‌اید."

        text = glass_box(
            "⚔️ ارتش شاهنشاهی",
            f"""
{troops_text}

📦 فضای اشغال‌شده: <b>{total_space}</b>
"""
        )
        await update.message.reply_text(
            text,
            reply_markup=army_keyboard(),
            parse_mode="HTML",
        )


async def train_troops_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش لیست نیروهای قابل آموزش"""
    query = update.callback_query
    await query.answer()

    lines = ["<b>نیروهای قابل آموزش:</b>\n"]
    for troop_type, info in TROOP_INFO.items():
        cost_str = ", ".join(f"{k}: {v}" for k, v in info.get("train_cost", {}).items())
        lines.append(
            f"{info['emoji']} <b>{info['name']}</b>\n"
            f"   آسیب: {info['base_dps']} | جان: {info['base_hp']}\n"
            f"   هزینه: {cost_str} | زمان: {info['train_time_sec']}ث\n"
            f"   قفل قلعه سطح: {info['unlock_town_hall']}\n"
        )

    text = "\n".join(lines)
    text += "\n\n💡 برای آموزش از دستور <code>آموزش نیزه‌دار ۵</code> استفاده کنید (به زودی کامل می‌شود)."
    await query.edit_message_text(text, parse_mode="HTML")
      
