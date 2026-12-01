import os
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

# دیتابیس موقت (برای تست)
users_db = {}

def get_user(user_id):
    uid = str(user_id)
    if uid not in users_db:
        users_db[uid] = {"region": None, "x": None, "y": None}
    return users_db[uid]

# --- شروع بازی و انتخاب منطقه ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = get_user(update.effective_user.id)
    
    if user["region"] is None:
        keyboard = [
            [InlineKeyboardButton("🏔️ شمال (سردسیر)", callback_data="region_north"), InlineKeyboardButton("🌵 جنوب (گرمسیر)", callback_data="region_south")],
            [InlineKeyboardButton("🌅 شرق (کویری)", callback_data="region_east"), InlineKeyboardButton("🌲 غرب (جنگلی)", callback_data="region_west")]
        ]
        await update.message.reply_text(
            "👑 **به دنیای شاهان پارس خوش آمدی!**\n\n"
            "برای شروع بازی، ابتدا باید سرزمین مادری خودت رو انتخاب کنی:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
    else:
        await show_status(update, context)

# --- پردازش انتخاب منطقه ---
async def choose_region(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = get_user(query.from_user.id)
    
    region = query.data.replace("region_", "")
    
    # تولید مختصات تصادفی بر اساس منطقه
    if region == "north":
        user["x"], user["y"] = random.randint(0, 500), random.randint(500, 1000)
        region_name = "شمال"
    elif region == "south":
        user["x"], user["y"] = random.randint(0, 500), random.randint(0, 500)
        region_name = "جنوب"
    elif region == "east":
        user["x"], user["y"] = random.randint(500, 1000), random.randint(0, 500)
        region_name = "شرق"
    else:
        user["x"], user["y"] = random.randint(0, 500), random.randint(0, 500)
        region_name = "غرب"
        
    user["region"] = region_name
    
    await query.edit_message_text(
        f"✅ **پادشاهی تو در منطقه {region_name} بنا شد!**\n\n"
        f"📍 مختصات قلعه تو: `{user['x']}, {user['y']}`\n\n"
        f"برای حرکت در نقشه، کلمات **شمال**، **جنوب**، **شرق** یا **غرب** رو تایپ کن یا از دستور /status استفاده کن.",
        parse_mode="Markdown"
    )

# --- نمایش وضعیت ---
async def show_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id if update.message else update.callback_query.from_user.id
    user = get_user(user_id)
    
    if user["region"] is None:
        text = "شما هنوز منطقه‌ای انتخاب نکردید. دستور /start رو بزنید."
    else:
        text = f"🗺️ **موقعیت فعلی شما**\n\n📍 مختصات: `{user['x']}, {user['y']}`\n🏳️ منطقه: {user['region']}"
        
    if update.message:
        await update.message.reply_text(text, parse_mode="Markdown")
    else:
        await update.callback_query.message.reply_text(text, parse_mode="Markdown")

# --- حرکت در نقشه با تایپ ---
async def handle_movement(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    user = get_user(update.effective_user.id)
    
    if user["region"] is None:
        await update.message.reply_text("اول باید با دستور /start یک منطقه انتخاب کنی!")
        return
        
    step = 20 # مقدار حرکت
    
    if text == "شمال":
        user["y"] = min(1000, user["y"] + step)
        await update.message.reply_text(f"⬆️ به سمت شمال حرکت کردی.\n📍 مختصات جدید: `{user['x']}, {user['y']}`", parse_mode="Markdown")
    elif text == "جنوب":
        user["y"] = max(0, user["y"] - step)
        await update.message.reply_text(f"⬇️ به سمت جنوب حرکت کردی.\n📍 مختصات جدید: `{user['x']}, {user['y']}`", parse_mode="Markdown")
    elif text == "شرق":
        user["x"] = min(1000, user["x"] + step)
        await update.message.reply_text(f"➡️ به سمت شرق حرکت کردی.\n📍 مختصات جدید: `{user['x']}, {user['y']}`", parse_mode="Markdown")
    elif text == "غرب":
        user["x"] = max(0, user["x"] - step)
        await update.message.reply_text(f"⬅️ به سمت غرب حرکت کردی.\n📍 مختصات جدید: `{user['x']}, {user['y']}`", parse_mode="Markdown")
    else:
        await update.message.reply_text("❓ دستور نامعتبر! از کلمات (شمال، جنوب، شرق، غرب) استفاده کن.")

# --- راه‌اندازی ---
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", show_status))
    app.add_handler(CallbackQueryHandler(choose_region, pattern="^region_"))
    
    # هر متنی که شمال یا جنوب باشه رو می‌گیره
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_movement))

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
