from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

def main_menu():
    keyboard = [
        ["🏰 شهر من", "⚔️ ارتش"],
        ["🔬 فناوری", "📜 مأموریت‌ها"],
        ["🤝 اتحاد", "👑 قهرمانان"],
        ["📊 پروفایل", "🏪 فروشگاه"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def city_inline():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏗️ ساخت و ارتقا", callback_data="build_help")],
        [InlineKeyboardButton("📊 منابع", callback_data="resources")],
        [InlineKeyboardButton("🔙 منوی اصلی", callback_data="main")]
    ])

def army_inline():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛡️ آموزش نیرو", callback_data="train_help")],
        [InlineKeyboardButton("⚔️ حمله", callback_data="attack_help")],
        [InlineKeyboardButton("🔙 منوی اصلی", callback_data="main")]
    ])

def tech_inline():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔬 لیست فناوری", callback_data="tech_list")],
        [InlineKeyboardButton("🔙 منوی اصلی", callback_data="main")]
    ])

def admin_inline():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 دادن منابع", callback_data="admin_give")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="main")]
    ])
