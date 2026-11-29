import os
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

# دیتابیس موقت (با هر بار ریستارت رندر، اطلاعات صفر میشه)
# برای ذخیره دائمی باید از دیتابیس‌های ابری مثل MongoDB یا Redis استفاده کرد
users_db = {}

# لینک عکس‌ها (برای اسلاید سربازها)
SOLDIER_IMAGES = [
    "https://images.unsplash.com/photo-1590766940554-153a4cd02843?q=80&w=600&auto=format&fit=crop", # کماندار
    "https://images.unsplash.com/photo-1599839619722-39751411ea63?q=80&w=600&auto=format&fit=crop", # شوالیه
    "https://images.unsplash.com/photo-1590059346616-88c0b64c8d0d?q=80&w=600&auto=format&fit=crop"  # شمشیرزن
]

# تنظیمات سربازها
TROOPS = {
    "infantry": {"name": "پیاده‌نظام ⚔️", "cost": 50, "power": 10},
    "archer": {"name": "کماندار 🏹", "cost": 100, "power": 25},
    "knight": {"name": "شوالیه 🛡️", "cost": 200, "power": 60}
}

def get_user(user_id):
    if user_id not in users_db:
        users_db[user_id] = {"gold": 500, "army": {"infantry": 0, "archer": 0, "knight": 0}, "level": 1}
    return users_db[user_id]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    get_user(user_id)
    
    keyboard = [
        [InlineKeyboardButton("🏰 آموزشگاه سرباز", callback_data="academy")],
        [InlineKeyboardButton("⚔️ حمله به دشمن", callback_data="battle")],
        [InlineKeyboardButton("👤 پروفایل من", callback_data="profile")],
        [InlineKeyboardButton("🖼️ گالری سربازان (اسلایدی)", callback_data="gallery_0")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "به بازی جنگ صلیبی خوش آمدید! ⚔️🏰\n"
        "اینجا می‌تونید سرباز تربیت کنید و با دشمن بجنگید.\n"
        "یک گزینه رو انتخاب کنید:",
        reply_markup=reply_markup
    )

async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("🏰 آموزشگاه سرباز", callback_data="academy")],
        [InlineKeyboardButton("⚔️ حمله به دشمن", callback_data="battle")],
        [InlineKeyboardButton("👤 پروفایل من", callback_data="profile")],
        [InlineKeyboardButton("🖼️ گالری سربازان (اسلایدی)", callback_data="gallery_0")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "منوی اصلی بازی جنگ صلیبی:\nیک گزینه رو انتخاب کنید:",
        reply_markup=reply_markup
    )

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user = get_user(user_id)
    
    text = (
        f"👤 **پروفایل شما**\n\n"
        f"💰 طلا: {user['gold']}\n"
        f"📊 سطح: {user['level']}\n\n"
        f"**ارتش شما:**\n"
        f"⚔️ پیاده‌نظام: {user['army']['infantry']}\n"
        f"🏹 کماندار: {user['army']['archer']}\n"
        f"🛡️ شوالیه: {user['army']['knight']}\n"
    )
    
    keyboard = [[InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu")]]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def academy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    text = (
        "🏰 **آموزشگاه سرباز**\n"
        "با پرداخت طلا می‌تونید سرباز جدید تربیت کنید:\n\n"
        f"⚔️ پیاده‌نظام: {TROOPS['infantry']['cost']} طلا (قدرت: {TROOPS['infantry']['power']})\n"
        f"🏹 کماندار: {TROOPS['archer']['cost']} طلا (قدرت: {TROOPS['archer']['power']})\n"
        f"🛡️ شوالیه: {TROOPS['knight']['cost']} طلا (قدرت: {TROOPS['knight']['power']})"
    )
    
    keyboard = [
        [InlineKeyboardButton("خرید پیاده‌نظام ⚔️", callback_data="train_infantry")],
        [InlineKeyboardButton("خرید کماندار 🏹", callback_data="train_archer")],
        [InlineKeyboardButton("خرید شوالیه 🛡️", callback_data="train_knight")],
        [InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu")]
    ]
    
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def train_troop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    troop_type = query.data.replace("train_", "")
    
    user_id = query.from_user.id
    user = get_user(user_id)
    
    cost = TROOPS[troop_type]["cost"]
    
    if user["gold"] >= cost:
        user["gold"] -= cost
        user["army"][troop_type] += 1
        await query.answer(f"✅ یک {TROOPS[troop_type]['name']} با موفقیت آموزش دید!", show_alert=True)
    else:
        await query.answer("❌ طلای کافی ندارید! برید بجنگید تا طلا بگیرید.", show_alert=True)
        return
        
    # آپدیت کردن صفحه آموزشگاه
    await academy(update, context)

async def battle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user = get_user(user_id)
    
    # محاسبه قدرت ارتش بازیکن
    player_power = sum(user["army"][t] * TROOPS[t]["power"] for t in user["army"])
    
    if player_power == 0:
        keyboard = [[InlineKeyboardButton("🏰 رفتن به آموزشگاه", callback_data="academy")], [InlineKeyboardButton("🔙 منو", callback_data="menu")]]
        await query.edit_message_text("شما هیچ سربازی ندارید! اول باید توی آموزشگاه سرباز تربیت کنید.", reply_markup=InlineKeyboardMarkup(keyboard))
        return
        
    # قدرت دشمن (تصادفی بر اساس سطح بازیکن)
    enemy_power = random.randint(10, 50) * user["level"]
    
    # نتیجه جنگ
    if player_power >= enemy_power:
        reward = random.randint(100, 250)
        user["gold"] += reward
        user["level"] += 1
        result_text = f"🎉 **پیروزی!**\n\nقدرت ارتش شما: {player_power}\nقدرت دشمن: {enemy_power}\n\nشما {reward} طلا و یک سطح گرفتید!"
    else:
        # باخت: بخشی از سربازها کشته میشن
        lost_infantry = min(user["army"]["infantry"], 2)
        user["army"]["infantry"] -= lost_infantry
        result_text = f"💀 **شکست!**\n\nقدرت ارتش شما: {player_power}\nقدرت دشمن: {enemy_power}\n\nشما {lost_infantry} پیاده‌نظام از دست دادید."
        
    keyboard = [[InlineKeyboardButton("⚔️ جنگ دوباره", callback_data="battle")], [InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu")]]
    await query.edit_message_text(result_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# بخش اسلاید عکس سربازها
async def gallery(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # گرفتن شماره عکس فعلی از دکمه
    index = int(query.data.split("_")[1])
    total = len(SOLDIER_IMAGES)
    
    # دکمه‌های قبلی و بعدی
    keyboard = [
        [
            InlineKeyboardButton("⬅️ قبلی", callback_data=f"gallery_{(index - 1) % total}"),
            InlineKeyboardButton("بعدی ➡️", callback_data=f"gallery_{(index + 1) % total}")
        ],
        [InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu")]
    ]
    
    # متن توضیح عکس
    captions = ["🏹 سرباز کماندار", "🛡️ سرباز شوالیه", "⚔️ سرباز شمشیرزن"]
    caption = captions[index]
    
    media = InputMediaPhoto(media=SOLDIER_IMAGES[index], caption=caption)
    
    # ادیت کردن پیام فعلی و تبدیلش به عکس (اسلاید)
    try:
        await query.edit_message_media(media=media, reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        # اگر پیام قبلی متنی بود و عکس نبود، یه پیام جدید با عکس می‌فرستیم
        await context.bot.send_photo(
            chat_id=query.message.chat_id,
            photo=SOLDIER_IMAGES[index],
            caption=caption,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(show_menu, pattern="^menu$"))
    app.add_handler(CallbackQueryHandler(profile, pattern="^profile$"))
    app.add_handler(CallbackQueryHandler(academy, pattern="^academy$"))
    app.add_handler(CallbackQueryHandler(train_troop, pattern="^train_"))
    app.add_handler(CallbackQueryHandler(battle, pattern="^battle$"))
    app.add_handler(CallbackQueryHandler(gallery, pattern="^gallery_"))
    
    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
