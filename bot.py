import os
import time
import math
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")
ADMIN_ID = "8461453111" # آیدی مالک

# =====================================================================
# ⚙️ بخش تنظیمات ساختمان‌ها (برای توسعه‌های بعدی اینجا رو تغییر بده)
# =====================================================================
BUILDINGS_DATA = {
    # --- گروه اول: فرماندهی و نظامی ---
    "castle": {"name": "قلعه سلطنتی 🏰", "cat": "main", "max": 30, "req": None},
    "barracks": {"name": "سربازخانه ⚔️", "cat": "military", "max": 30, "req": 1},
    "archery": {"name": "میدان کمانداران 🏹", "cat": "military", "max": 30, "req": 1},
    "stable": {"name": "اصطبل سلطنتی 🐎", "cat": "military", "max": 30, "req": 3},
    "siege": {"name": "کارگاه محاصره 🪨", "cat": "military", "max": 30, "req": 5},
    # --- گروه دوم: اقتصادی ---
    "lumber": {"name": "چوب‌بری 🪵", "cat": "economy", "max": 30, "req": 1},
    "iron_mine": {"name": "معدن آهن ⛓️", "cat": "economy", "max": 30, "req": 1},
    "farm": {"name": "مزرعه 🌾", "cat": "economy", "max": 30, "req": 1},
    "silver_mine": {"name": "معدن نقره 🪙", "cat": "economy", "max": 30, "req": 2},
    "warehouse": {"name": "انبار سلطنتی 📦", "cat": "economy", "max": 30, "req": 2},
    # --- گروه سوم: دفاعی ---
    "wall": {"name": "دیوار قلعه 🧱", "cat": "defense", "max": 30, "req": 1},
    "watchtower": {"name": "برج دیده‌بانی 🗼", "cat": "defense", "max": 30, "req": 2},
    "traps": {"name": "کارگاه تله‌سازی 🕳️", "cat": "defense", "max": 30, "req": 3},
    # --- گروه چهارم: علمی و سلطنتی ---
    "academy": {"name": "آکادمی سلطنتی 📚", "cat": "royal", "max": 30, "req": 2},
    "embassy": {"name": "سفارت‌خانه 🤝", "cat": "royal", "max": 30, "req": 4},
    "war_hall": {"name": "تالار جنگ 🗺️", "cat": "royal", "max": 30, "req": 6},
    "hospital": {"name": "بیمارستان 🏥", "cat": "royal", "max": 30, "req": 3},
    # --- گروه پنجم: ویژه ---
    "blacksmith": {"name": "آهنگری سلطنتی 🔨", "cat": "special", "max": 30, "req": 4},
    "heroes_square": {"name": "میدان قهرمانان 🧙", "cat": "special", "max": 30, "req": 5},
    "treasury": {"name": "خزانه سلطنتی 💎", "cat": "special", "max": 30, "req": 5},
}

CATEGORIES = {
    "main": "🏰 فرماندهی",
    "military": "⚔️ ساختمان‌های نظامی",
    "economy": "🌾 ساختمان‌های اقتصادی",
    "defense": "🛡️ ساختمان‌های دفاعی",
    "royal": "📚 علمی و سلطنتی",
    "special": "✨ ساختمان‌های ویژه"
}

# =====================================================================
# 💾 دیتابیس موقت
# =====================================================================
users_db = {}

def get_user(user_id, name="فرمانروا"):
    uid = str(user_id)
    if uid not in users_db:
        # ساخت حساب جدید
        users_db[uid] = {
            "name": name,
            "kingdom": "پادشاهی ناشناس",
            "res": {"wood": 10000, "iron": 5000, "food": 10000, "silver": 5000},
            "buildings": {k: {"lvl": 1, "upg_end": 0} for k in BUILDINGS_DATA}
        }
        # دسترسی ادمین برای تست
        if uid == ADMIN_ID:
            users_db[uid]["res"] = {"wood": 9999999, "iron": 9999999, "food": 9999999, "silver": 9999999}
            for b in users_db[uid]["buildings"]: users_db[uid]["buildings"][b]["lvl"] = 30
    return users_db[uid]

def format_time(seconds):
    if seconds <= 0: return "آماده"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    d, h = divmod(h, 24)
    if d: return f"{d} روز و {h} ساعت"
    if h: return f"{h} ساعت و {m} دقیقه"
    if m: return f"{m} دقیقه"
    return f"{s} ثانیه"

def get_upgrade_cost(level):
    """محاسبه هزینه ارتقا بر اساس سطح"""
    # فرمول ساده: هزینه = 500 * (سطح^1.5)
    base = int(500 * (level ** 1.5))
    return {"wood": base, "iron": base, "silver": base // 2}

def get_upgrade_time(level):
    """محاسبه زمان ارتقا (بر اساس ثانیه)"""
    # سطح 1: 2 دقیقه، سطح 10: 2 ساعت، سطح 20: 1 روز، سطح 30: 7 روز
    if level <= 5: return (level * 60) 
    elif level <= 10: return (level * 600)
    elif level <= 20: return (level * 3600)
    else: return (level * 86400)

def check_upgrades(user):
    """چک کردن اینکه آیا زمان ارتقا تمام شده یا نه"""
    now = time.time()
    for b_key, b_data in user["buildings"].items():
        if b_data["upg_end"] > 0 and now >= b_data["upg_end"]:
            b_data["lvl"] += 1
            b_data["upg_end"] = 0 # ریست تایمر

# =====================================================================
# 🎮 رابط کاربری (منوها)
# =====================================================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    get_user(update.effective_user.id, update.effective_user.first_name)
    await main_menu(update, context)

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    
    user_id = query.from_user.id if query else update.effective_user.id
    user = get_user(user_id)
    check_upgrades(user) # آپدیت خودکار ساختمان‌های تموم شده
    
    text = (
        f"👑 **پادشاهی:** {user['kingdom']}\n\n"
        f"🪵 چوب: {int(user['res']['wood']):,} | ⛓️ آهن: {int(user['res']['iron']):,}\n"
        f"🌾 غذا: {int(user['res']['food']):,} | 🪙 نقره: {int(user['res']['silver']):,}\n\n"
        "🏗️ **برای مدیریت قلعه و ساختمان‌ها یکی از دسته‌های زیر را انتخاب کنید:**"
    )
    
    keyboard = [
        [InlineKeyboardButton(CATEGORIES["main"], callback_data="cat_main")],
        [InlineKeyboardButton(CATEGORIES["military"], callback_data="cat_military"), InlineKeyboardButton(CATEGORIES["economy"], callback_data="cat_economy")],
        [InlineKeyboardButton(CATEGORIES["defense"], callback_data="cat_defense"), InlineKeyboardButton(CATEGORIES["royal"], callback_data="cat_royal")],
        [InlineKeyboardButton(CATEGORIES["special"], callback_data="cat_special")]
    ]
    
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def show_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cat_key = query.data.replace("cat_", "")
    
    keyboard = []
    for b_key, b_data in BUILDINGS_DATA.items():
        if b_data["cat"] == cat_key:
            user = get_user(query.from_user.id)
            lvl = user["buildings"][b_key]["lvl"]
            keyboard.append([InlineKeyboardButton(f"{b_data['name']} - سطح {lvl}", callback_data=f"info_{b_key}")])
            
    keyboard.append([InlineKeyboardButton("🔙 بازگشت به منوی اصلی", callback_data="main_menu")])
    await query.edit_message_text(f"📂 **{CATEGORIES[cat_key]}**\nیک ساختمان را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def building_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    b_key = query.data.replace("info_", "")
    b_info = BUILDINGS_DATA[b_key]
    user = get_user(query.from_user.id)
    check_upgrades(user)
    b_data = user["buildings"][b_key]
    
    lvl = b_data["lvl"]
    castle_lvl = user["buildings"]["castle"]["lvl"]
    
    text = f"🏰 **{b_info['name']}**\n\n"
    text += f"سطح فعلی: **{lvl}** (حداکثر {b_info['max']})\n\n"
    
    keyboard = []
    
    # ۱. اگر در حال ارتقا بود
    if b_data["upg_end"] > time.time():
        remaining = b_data["upg_end"] - time.time()
        text += f"⏳ **در حال ارتقا به سطح {lvl+1}...**\nزمان باقی‌مانده: {format_time(remaining)}"
    
    # ۲. اگر آماده ارتقا بود
    else:
        if lvl >= b_info["max"]:
            text += "🎉 این ساختمان به حداکثر سطح رسیده است."
        elif lvl >= castle_lvl and b_key != "castle":
            text += "⚠️ **محدودیت:** سطح این ساختمان نمی‌تواند از سطح قلعه سلطنتی بیشتر شود!\nابتدا قلعه را ارتقا دهید."
        elif lvl < b_info["req"] and b_key != "castle":
            text += f"🔒 **قفل:** برای ارتقای این ساختمان، ابتدا قلعه را به سطح {b_info['req']} برسانید."
        else:
            cost = get_upgrade_cost(lvl)
            upg_time = get_upgrade_time(lvl)
            
            text += f"💰 **هزینه ارتقا به سطح {lvl+1}:**\n"
            text += f"🪵 {cost['wood']:,} چوب | ⛓️ {cost['iron']:,} آهن | 🪙 {cost['silver']:,} نقره\n"
            text += f"⏱ زمان ساخت: {format_time(upg_time)}\n\n"
            
            # چک کردن منابع
            has_res = (user["res"]["wood"] >= cost["wood"] and 
                       user["res"]["iron"] >= cost["iron"] and 
                       user["res"]["silver"] >= cost["silver"])
                       
            if has_res:
                keyboard.append([InlineKeyboardButton("🔨 شروع ارتقا", callback_data=f"upg_{b_key}")])
            else:
                text += "❌ **منابع کافی نیست!**"

    # دکمه بازگشت به دسته بندی خودش
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data=f"cat_{b_info['cat']}")])
    
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def do_upgrade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    b_key = query.data.replace("upg_", "")
    user = get_user(query.from_user.id)
    b_data = user["buildings"][b_key]
    lvl = b_data["lvl"]
    
    cost = get_upgrade_cost(lvl)
    
    if (user["res"]["wood"] >= cost["wood"] and user["res"]["iron"] >= cost["iron"] and user["res"]["silver"] >= cost["silver"]):
        # کسر منابع
        user["res"]["wood"] -= cost["wood"]
        user["res"]["iron"] -= cost["iron"]
        user["res"]["silver"] -= cost["silver"]
        
        # ثبت زمان پایان
        upg_time = get_upgrade_time(lvl)
        b_data["upg_end"] = time.time() + upg_time
        
        await query.answer("✅ ارتقا با موفقیت آغاز شد!", show_alert=True)
    else:
        await query.answer("❌ منابع کافی نیست!", show_alert=True)
        
    # برگشت به صفحه اطلاعات ساختمان
    await building_info(update, context)


# =====================================================================
# 🚀 راه‌اندازی بات
# =====================================================================
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    
    app.add_handler(CallbackQueryHandler(main_menu, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(show_category, pattern="^cat_"))
    app.add_handler(CallbackQueryHandler(building_info, pattern="^info_"))
    app.add_handler(CallbackQueryHandler(do_upgrade, pattern="^upg_"))

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
