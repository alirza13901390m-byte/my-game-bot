import os
import time
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

ADMIN_ID = "8461453111"

# =====================================================================
# 🌸 تنظیمات بازی کیتی
# =====================================================================
CAT_NAMES = ["پیشی", "پشمک", "ملوس", "خانوم", "نازی", "میو میو", "شیرین", "پفی"]
ACCESSORIES = {
    "none": "بدون اکسسوری 🐾",
    "bow": "پاپیون صورتی 🎀",
    "hat": "کلاه جادویی 🧙‍♀️",
    "collar": "قلب گردن 💖",
    "glasses": "عینک آفتابی 🕶️"
}

# =====================================================================
# 💾 دیتابیس موقت
# =====================================================================
users_db = {}

def get_user(user_id):
    uid = str(user_id)
    if uid not in users_db:
        users_db[uid] = {
            "cat_name": random.choice(CAT_NAMES),
            "level": 1,
            "coins": 150, # سکه اولیه
            "hunger": 50, # 0=گرسنه, 100=سیر
            "happiness": 50, # 0=ناراحت, 100=خوشحال
            "accessory": "none"
        }
    return users_db[uid]

def get_cat_emoji(hunger, happiness):
    if hunger < 30:
        return "😿" # گشنه
    if happiness < 30:
        return "😾" # ناراحت
    if hunger > 80 and happiness > 80:
        return "😸" # خیلی خوشحال
    return "🐱"

# =====================================================================
# 🎀 منوها و رابط کاربری (Pink & Girly)
# =====================================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    get_user(update.effective_user.id)
    text = (
        "✨ **به دنیای کیتی‌ها خوش آمدی!** 🎀\n\n"
        "من یه دوست کوچولوی پشمالو برات آوردم! 🐾\n"
        "باید ازش نگهداری کنی، بهش غذا بدی و باهاش بازی کنی تا خوشحال باشه. 💕\n\n"
        "برای شروع یکی از گزینه‌های زیر رو انتخاب کن:"
    )
    keyboard = [
        [InlineKeyboardButton("🌸 مشاهده کیتی من", callback_data="my_cat")],
        [InlineKeyboardButton("🍰 غذا دادن", callback_data="feed"), InlineKeyboardButton("🧶 بازی کردن", callback_data="play")],
        [InlineKeyboardButton("💖 ناز کردن", callback_data="pet"), InlineKeyboardButton("💰 کار کردن (سکه)", callback_data="work")],
        [InlineKeyboardButton("🛍️ فروشگاه اکسسوری", callback_data="shop")]
    ]
    
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def my_cat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = get_user(query.from_user.id)
    
    cat_face = get_cat_emoji(user["hunger"], user["happiness"])
    acc = ACCESSORIES[user["accessory"]]
    
    # نوارهای وضعیت
    hunger_bar = "█" * (user["hunger"] // 10) + "░" * (10 - (user["hunger"] // 10))
    happy_bar = "█" * (user["happiness"] // 10) + "░" * (10 - (user["happiness"] // 10))
    
    text = (
        f"🌸 **نام کیتی:** {user['cat_name']} {cat_face}\n"
        f"🎀 **اکسسوری:** {acc}\n"
        f"⭐ **سطح:** {user['level']}\n"
        f"💰 **سکه‌های تو:** {user['coins']}\n\n"
        f"🍰 **سیری:** [{hunger_bar}] {user['hunger']}/100\n"
        f"💖 **شادی:** [{happy_bar}] {user['happiness']}/100\n\n"
        "چه کار کنیم؟ 🐾"
    )
    
    keyboard = [
        [InlineKeyboardButton("🔙 بازگشت به منوی اصلی", callback_data="main_menu")]
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def feed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    
    if user["coins"] >= 20:
        user["coins"] -= 20
        user["hunger"] = min(100, user["hunger"] + 20)
        user["happiness"] = min(100, user["happiness"] + 5)
        
        # افزایش لول
        if user["hunger"] >= 100 and user["happiness"] >= 100:
            user["level"] += 1
            user["hunger"] = 50
            user["happiness"] = 50
            await query.message.reply_text(f"🎉 **تبریک!** کیتی شما به لول {user['level']} رسید! 🥳✨")
            
        await query.answer(f"😻 میووو! {user['cat_name']} غذاش رو خورد! (۲۰ سکه کم شد)", show_alert=True)
    else:
        await query.answer("❌ سکه کافی نداری عزیزم! برو کار کن. 💰", show_alert=True)
        
    await my_cat(update, context)

async def play(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    
    if user["coins"] >= 10:
        user["coins"] -= 10
        user["happiness"] = min(100, user["happiness"] + 20)
        user["hunger"] = max(0, user["hunger"] - 10) # بازی گشنش میکنه
        
        if user["hunger"] >= 100 and user["happiness"] >= 100:
            user["level"] += 1
            user["hunger"] = 50
            user["happiness"] = 50
            await query.message.reply_text(f"🎉 **تبریک!** کیتی شما به لول {user['level']} رسید! 🥳✨")
            
        await query.answer(f"🧶 {user['cat_name']} با توپ بازی کرد و خیلی خوشحال شد! (۱۰ سکه کم شد)", show_alert=True)
    else:
        await query.answer("❌ سکه کافی نداری عزیزم! برو کار کن. 💰", show_alert=True)
        
    await my_cat(update, context)

async def pet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    
    user["happiness"] = min(100, user["happiness"] + 10)
    if user["hunger"] >= 100 and user["happiness"] >= 100:
            user["level"] += 1
            user["hunger"] = 50
            user["happiness"] = 50
            await query.message.reply_text(f"🎉 **تبریک!** کیتی شما به لول {user['level']} رسید! 🥳✨")
            
    await query.answer(f"💖 {user['cat_name']} خرخر کرد! خیلی نازه! (رایگان)", show_alert=True)
    await my_cat(update, context)

async def work(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    
    earned = random.randint(30, 60)
    user["coins"] += earned
    
    await query.answer(f"💰 آفرین! تو {earned} سکه جمع کردی! ✨", show_alert=True)
    await my_cat(update, context)

async def shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("🎀 پاپیون صورتی - ۵۰ سکه", callback_data="buy_bow")],
        [InlineKeyboardButton("🧙‍♀️ کلاه جادویی - ۱۰۰ سکه", callback_data="buy_hat")],
        [InlineKeyboardButton("💖 قلب گردن - ۱۵۰ سکه", callback_data="buy_collar")],
        [InlineKeyboardButton("🕶️ عینک آفتابی - ۲۰۰ سکه", callback_data="buy_glasses")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")]
    ]
    
    await query.edit_message_text(
        "🛍️ **فروشگاه اکسسوری کیتی**\n\n"
        "با سکه‌هات می‌تونی کیتی‌ت رو خوشگل‌تر کنی! ✨\n"
        "کدوم رو می‌خوای؟",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def buy_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    
    item = query.data.replace("buy_", "")
    prices = {"bow": 50, "hat": 100, "collar": 150, "glasses": 200}
    
    if user["coins"] >= prices[item]:
        user["coins"] -= prices[item]
        user["accessory"] = item
        await query.answer(f"✨ وای خدای من! چقدر کیتی‌ت خوشگل شد! {ACCESSORIES[item]}", show_alert=True)
    else:
        await query.answer("❌ سکه کافی نداری عزیزم! 💰", show_alert=True)
        
    await my_cat(update, context)

async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

# =====================================================================
# 🚀 راه‌اندازی
# =====================================================================
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    
    app.add_handler(CallbackQueryHandler(start, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(my_cat, pattern="^my_cat$"))
    app.add_handler(CallbackQueryHandler(feed, pattern="^feed$"))
    app.add_handler(CallbackQueryHandler(play, pattern="^play$"))
    app.add_handler(CallbackQueryHandler(pet, pattern="^pet$"))
    app.add_handler(CallbackQueryHandler(work, pattern="^work$"))
    app.add_handler(CallbackQueryHandler(shop, pattern="^shop$"))
    app.add_handler(CallbackQueryHandler(buy_item, pattern="^buy_"))

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
