from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import SessionLocal
from utils.game_utils import (
    get_or_create_player, update_resources, BUILDINGS,
    calculate_building_cost, can_afford, spend_resources
)
from keyboards import city_inline

def get_building_keyboard(player_buildings: dict):
    """کیبورد شناور برای انتخاب ساختمان جهت ارتقا"""
    buttons = []
    row = []
    for name in BUILDINGS.keys():
        level = player_buildings.get(name, 0)
        max_lv = BUILDINGS[name]["max_level"]
        label = f"{name} (سطح {level}/{max_lv})"
        row.append(InlineKeyboardButton(label, callback_data=f"upgrade_{name}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton("🔙 بازگشت", callback_data="main")])
    return InlineKeyboardMarkup(buttons)

async def city_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id, user.username)
        update_resources(player)
        db.commit()

        buildings_text = ""
        for name, level in (player.buildings or {}).items():
            buildings_text += f"• {name}: سطح {level}\n"
        if not buildings_text:
            buildings_text = "هنوز ساختمانی نداری"

        resources_text = ""
        for res, amount in (player.resources or {}).items():
            resources_text += f"• {res}: {int(amount):,}\n"

        text = (
            f"🏰 **شهر {player.kingdom_name}**\n"
            f"منطقه: {player.region} | سطح بازیکن: {player.level}\n\n"
            f"📊 **منابع:**\n{resources_text}\n"
            f"🏗️ **ساختمان‌ها:**\n{buildings_text}"
        )
        await update.message.reply_text(text, reply_markup=city_inline(), parse_mode="Markdown")
    finally:
        db.close()

async def build_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دستور متنی ساختن / ارتقا"""
    args = context.args
    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        update_resources(player)

        if not args:
            # نمایش لیست با دکمه
            text = "🏗️ **سیستم ارتقا**\n\nساختمان مورد نظر را انتخاب کن یا بنویس:\n`ساختن نام_ساختمان`"
            await update.message.reply_text(
                text,
                reply_markup=get_building_keyboard(player.buildings or {}),
                parse_mode="Markdown"
            )
            return

        building_name = " ".join(args).strip()
        await do_upgrade(update, player, building_name, db)
    finally:
        db.close()

async def do_upgrade(update: Update, player, building_name: str, db):
    if building_name not in BUILDINGS:
        await update.message.reply_text("❌ ساختمان پیدا نشد.\nنام را دقیق بنویس.")
        return

    data = BUILDINGS[building_name]
    current_level = player.buildings.get(building_name, 0)
    max_level = data["max_level"]

    if current_level >= max_level:
        await update.message.reply_text(f"✅ {building_name} به حداکثر سطح ({max_level}) رسیده است.")
        return

    # چک پیش‌نیاز
    requirements = data.get("requirements", {})
    for req_name, req_level in requirements.items():
        if player.buildings.get(req_name, 0) < req_level:
            await update.message.reply_text(
                f"❌ پیش‌نیاز نداری!\nبرای ارتقای {building_name} باید {req_name} حداقل سطح {req_level} باشد."
            )
            return

    cost = calculate_building_cost(building_name, current_level)
    if not can_afford(player.resources, cost):
        cost_text = "\n".join([f"• {res}: {amount:,}" for res, amount in cost.items()])
        await update.message.reply_text(
            f"❌ منابع کافی نداری!\n\n**هزینه ارتقا به سطح {current_level + 1}:**\n{cost_text}",
            parse_mode="Markdown"
        )
        return

    # انجام ارتقا
    spend_resources(player, cost)
    player.buildings[building_name] = current_level + 1
    player.experience += 15 + current_level * 2
    db.commit()

    await update.message.reply_text(
        f"✅ **ارتقای موفق!**\n\n"
        f"🏗️ {building_name} به سطح **{current_level + 1}** ارتقا یافت.\n"
        f"تجربه +{15 + current_level * 2}",
        parse_mode="Markdown"
    )

# برای استفاده از دکمه‌های شناور (در general.py هم می‌تونی هندل کنی)
async def handle_upgrade_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not query.data.startswith("upgrade_"):
        return

    building_name = query.data.replace("upgrade_", "")
    user = query.from_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        update_resources(player)
        # استفاده از یک پیام جعلی برای reuse تابع
        class FakeMessage:
            async def reply_text(self, *args, **kwargs):
                await query.message.reply_text(*args, **kwargs)
        fake_update = type("obj", (object,), {"message": FakeMessage(), "effective_user": user})()
        await do_upgrade(fake_update, player, building_name, db)
    finally:
        db.close()
