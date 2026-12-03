"""
فصل ۱ و ۲: قلعه، ساختمان‌ها، هویت
"""

from telegram import Update
from telegram.ext import ContextTypes
from sqlalchemy import select

from database.base import AsyncSessionLocal
from services.player_service import get_player_by_telegram_id, update_resources_from_collectors
from models.building import Building
from keyboards.main_menu import castle_menu_keyboard, resources_keyboard
from utils.messages import format_profile, format_resources, format_buildings_list, glass_box


async def castle_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دکمه «قلعه من» یا دستور فارسی"""
    user = update.effective_user
    async with AsyncSessionLocal() as session:
        player = await get_player_by_telegram_id(session, user.id)
        if not player:
            await update.message.reply_text("ابتدا /start را بزنید.")
            return

        text = glass_box(
            "🏰 قلعه سلطنتی",
            f"""
🏛 <b>{player.kingdom_name}</b>
👑 {player.title} — سطح {player.level}
🏰 سطح قلعه: <b>{player.town_hall_level}</b>
🏆 جام: {player.trophies}

از دکمه‌های زیر برای مدیریت استفاده کنید.
"""
        )
        await update.message.reply_text(
            text,
            reply_markup=castle_menu_keyboard(),
            parse_mode="HTML",
        )


async def resources_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش و جمع‌آوری منابع"""
    user = update.effective_user
    async with AsyncSessionLocal() as session:
        player = await get_player_by_telegram_id(session, user.id)
        if not player:
            await update.message.reply_text("ابتدا /start را بزنید.")
            return

        collected = await update_resources_from_collectors(session, player)
        text = format_resources(player, collected)
        await update.message.reply_text(
            text,
            reply_markup=resources_keyboard(),
            parse_mode="HTML",
        )


async def buildings_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """لیست ساختمان‌ها"""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    async with AsyncSessionLocal() as session:
        player = await get_player_by_telegram_id(session, user.id)
        if not player:
            await query.edit_message_text("بازیکن یافت نشد.")
            return

        result = await session.execute(
            select(Building).where(Building.player_id == player.id)
        )
        buildings = result.scalars().all()
        text = format_buildings_list(buildings)
        await query.edit_message_text(text, parse_mode="HTML")


async def collect_resources_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("در حال جمع‌آوری...")

    user = update.effective_user
    async with AsyncSessionLocal() as session:
        player = await get_player_by_telegram_id(session, user.id)
        if not player:
            return

        collected = await update_resources_from_collectors(session, player)
        text = format_resources(player, collected)
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=resources_keyboard())
      
