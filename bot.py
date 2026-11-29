import os
import time
import random
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

ADMIN_ID = "8461453111" # آیدی مالک

# =====================================================================
# 🌟 تنظیمات بازی
# =====================================================================
BUILDINGS = {
    "قلعه": {"name": "قلعه جمشید 🏰", "max": 30},
    "کالج": {"name": "فرهنگستان (کالج) 🧪", "max": 30},
    "پادگان": {"name": "پادگان (پیاده‌نظام) ⚔️", "max": 30},
    "اصطبل": {"name": "اصطبل (سواره‌نظام) 🐎", "max": 30},
    "میدان تیر": {"name": "میدان تیر (کمانداران) 🏹", "max": 30},
    "کارخانه": {"name": "کارخانه ارابه (محاصره) 🪨", "max": 30},
    "بیمارستان": {"name": "بیمارستان 🏥", "max": 30},
}

TROOPS = {
    "گارد جاویدان": {"icon": "🛡️", "cost": {"غذا": 50, "چوب": 20}, "power": 10},
    "شمشیرزن": {"icon": "🗡️", "cost": {"غذا": 30, "آهن": 10}, "power": 15},
    "آرش کماندار": {"icon": "🏹", "cost": {"غذا": 40, "چوب": 30}, "power": 20},
    "سوار سیاوش": {"icon": "🐎", "cost": {"غذا": 80, "آهن": 20}, "power": 30},
    "منجنیق": {"icon": "🪨", "cost": {"چوب": 100, "سنگ": 50}, "power": 50},
}

# =====================================================================
# 💾 دیتابیس موقت
# =====================================================================
users_db = {}

def get_user(user_id, name="فرمانروا"):
    uid = str(user_id)
    if uid not in users_db:
        users_db[uid] = {
            "id": uid,
            "name": name,
            "res": {"طلا": 5000, "غذا": 2000, "چوب": 2000, "سنگ": 1000, "آهن": 1000},
            "b_levels": {k: 1 for k in BUILDINGS},
            "army": {k: 0 for k in TROOPS},
            "research": {"اقتصاد": 0, "نظامی": 0, "منابع": 0, "دفاع": 0},
            "shield_end": time.time() + (8 * 86400), # 8 روز سپر صلح اولیه
            "banned": False
        }
        if uid == ADMIN_ID:
            for b in users_db[uid]["b_levels"]: users_db[uid]["b_levels"][b] = 30
            users_db[uid]["res"] = {"طلا": 9999999, "غذا": 9999999, "چوب": 9999999, "سنگ": 9999999, "آهن": 9999999}
            users_db[uid]["shield_end"] = time.time() + (999 * 86400)
    return users_db[uid]

def format_time(s):
    if s <= 0: return "آماده"
    m, s = divmod(int(s), 60)
    h, m = divmod(m, 60)
    d, h = divmod(h, 24)
    if d: return f"{d} روز و {h} ساعت"
    if h: return f"{h} ساعت {m} دقیقه"
    if m: return f"{m} دقیقه {s} ثانیه"
    return f"{s} ثانیه"

# =====================================================================
# 🎮 منوها
# =====================================================================
async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if user_id in users_db and users_db[user_id]["banned"]:
        await update.message.reply_text("⛔ شما توسط مدیریت از بازی بن شده‌اید!")
        return

    keyboard = [
        [InlineKeyboardButton("🏰 قلعه", callback_data="menu_castle"), InlineKeyboardButton("🧪 کالج", callback_data="menu_college")],
        [InlineKeyboardButton("⚔️ آموزشگاه ارتش", callback_data="menu_army"), InlineKeyboardButton("🌾 منابع", callback_data="menu_res")],
        [InlineKeyboardButton("👤 پروفایل", callback_data="menu_profile")]
    ]
    text = "👑 **به امپراتوری ایران‌شهر خوش آمدید!**\nبرای بازی از دکمه‌ها استفاده کنید یا کلمات (قلعه، کالج، آموزشگاه، منابع، پروفایل) را تایپ کنید:"
    
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def menu_castle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    user = get_user(query.from_user.id if query else update.effective_user.id)
    
    lvl = user["b_levels"]["قلعه"]
    cost_gold, cost_stone = 500 * lvl, 200 * lvl
    
    text = f"🏰 **{BUILDINGS['قلعه']['name']}**\nسطح فعلی: {lvl}\n"
    if lvl >= 30:
        text += "حداکثر سطح! 🎉"
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")]]
    else:
        text += f"هزینه ارتقا به {lvl+1}:\n💰 {cost_gold} طلا | 🪨 {cost_stone} سنگ\n⏱ زمان: {format_time(lvl * 120)}"
        keyboard = [[InlineKeyboardButton("⬆️ ارتقای قلعه", callback_data="up_castle")], [InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")]]
    
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def menu_college(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    user = get_user(query.from_user.id if query else update.effective_user.id)
    
    keyboard = [
        [InlineKeyboardButton(f"📈 اقتصاد (لول {user['research']['اقتصاد']})", callback_data="res_اقتصاد")],
        [InlineKeyboardButton(f"⚔️ نظامی (لول {user['research']['نظامی']})", callback_data="res_نظامی")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")]
    ]
    text = f"🧪 **کالج (سطح {user['b_levels']['کالج']})**\nشاخه تحقیق را انتخاب کنید:"
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def menu_army(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    keyboard = [[InlineKeyboardButton(f"{t_info['icon']} {t_name}", callback_data=f"train_{t_name}")] for t_name, t_info in TROOPS.items()]
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")])
    text = "⚔️ **آموزشگاه ارتش**\nنیروی مورد نظر را بسازید:"
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def menu_resources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    user = get_user(query.from_user.id if query else update.effective_user.id)
    text = f"🌾 **منابع شما**\n\n💰 طلا: {int(user['res']['طلا'])}\n🌾 غذا: {int(user['res']['غذا'])}\n🪵 چوب: {int(user['res']['چوب'])}\n🪨 سنگ: {int(user['res']['سنگ'])}\n⛓️ آهن: {int(user['res']['آهن'])}"
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")]]
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def menu_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    user = get_user(query.from_user.id if query else update.effective_user.id)
    
    shield_time = user["shield_end"] - time.time()
    shield_text = f"🛡️ سپر صلح: {format_time(shield_time)}" if shield_time > 0 else "🛡️ سپر صلح: ندارد"
    
    text = f"👤 **پروفایل شما**\n\n🆔 آیدی شما (برای حمله دوستان): `{user['id']}`\n{shield_text}\n\n"
    text += "**ارتش شما:**\n"
    for t, c in user["army"].items():
        if c > 0: text += f"{TROOPS[t]['icon']} {t}: {c}\n"
        
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")]]
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# =====================================================================
# ⚙️ منطق بازی (ارتقا، آموزش)
# =====================================================================
async def upgrade_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    
    if query.data == "up_castle":
        lvl = user["b_levels"]["قلعه"]
        cost_gold, cost_stone = 500 * lvl, 200 * lvl
        if user["res"]["طلا"] >= cost_gold and user["res"]["سنگ"] >= cost_stone:
            user["res"]["طلا"] -= cost_gold; user["res"]["سنگ"] -= cost_stone
            user["b_levels"]["قلعه"] += 1
            await query.answer(f"✅ قلعه به سطح {lvl+1} ارتقا یافت!", show_alert=True)
        else: await query.answer("❌ منابع کافی نیست!", show_alert=True)
        await menu_castle(update, context)

    elif query.data.startswith("res_"):
        branch = query.data.replace("res_", "")
        current_lvl = user["research"][branch]
        cost = 1000 * (current_lvl + 1)
        if user["res"]["طلا"] >= cost:
            user["res"]["طلا"] -= cost; user["research"][branch] += 1
            await query.answer(f"✅ تحقیق {branch} به سطح {current_lvl+1} رسید!", show_alert=True)
        else: await query.answer("❌ طلا کافی نیست!", show_alert=True)
        await menu_college(update, context)

    elif query.data.startswith("train_"):
        t_name = query.data.replace("train_", "")
        t_info = TROOPS[t_name]
        can_afford = all(user["res"].get(k, 0) >= v for k, v in t_info["cost"].items())
        if can_afford:
            for k, v in t_info["cost"].items(): user["res"][k] -= v
            user["army"][t_name] += 1
            await query.answer(f"✅ یک {t_name} آموزش دید!", show_alert=True)
        else: await query.answer("❌ منابع کافی نیست!", show_alert=True)

# =====================================================================
# ⚔️ سیستم حمله (PvP) و پنل مدیریت
# =====================================================================
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    user_id = str(update.effective_user.id)
    
    # بررسی بن بودن
    if user_id in users_db and users_db[user_id]["banned"]:
        await update.message.reply_text("⛔ شما توسط مدیریت بن شده‌اید و نمی‌توانید بازی کنید.")
        return

    if text in ["منو", "شروع", "/start", "استارت"]:
        await main_menu(update, context)
    elif text in ["قلعه", "ارتقا"]:
        await menu_castle(update, context)
    elif text == "کالج":
        await menu_college(update, context)
    elif text in ["آموزشگاه", "ارتش"]:
        await menu_army(update, context)
    elif text in ["منابع", "اقتصاد"]:
        await menu_resources(update, context)
    elif text in ["پروفایل", "آیدی"]:
        await menu_profile(update, context)
        
    # پنل مدیریت
    elif text in ["پنل مدیریت", "/admin"] and user_id == ADMIN_ID:
        await show_admin_panel(update, context)

    # سیستم حمله
    elif text.startswith("حمله"):
        match = re.search(r'حمله\s+(\d+)', text)
        if not match:
            await update.message.reply_text("❌ فرمت اشتباه است. بنویسید: `حمله 123456789`", parse_mode="Markdown")
            return
            
        target_id = match.group(1)
        await perform_attack(update, user_id, target_id)
    else:
        await update.message.reply_text("❓ متوجه نشدم. دستورات: (منو، قلعه، کالج، آموزشگاه، منابع، پروفایل، حمله [آیدی])")

async def perform_attack(update: Update, attacker_id, target_id):
    attacker = get_user(attacker_id)
    
    if target_id == attacker_id:
        await update.message.reply_text("❌ نمی‌توانی به خودت حمله کنی!")
        return
    if target_id not in users_db:
        await update.message.reply_text("❌ این کاربر وجود ندارد یا هنوز بازی را شروع نکرده است.")
        return
        
    defender = users_db[target_id]
    
    # بررسی سپر
    if defender["shield_end"] > time.time():
        await update.message.reply_text(f"🛡️ حریف سپر صلح دارد! زمان باقی‌مانده: {format_time(defender['shield_end'] - time.time())}")
        return

    # محاسبه قدرت
    atk_power = sum(attacker["army"][t] * TROOPS[t]["power"] for t in attacker["army"])
    def_power = sum(defender["army"][t] * TROOPS[t]["power"] for t in defender["army"])
    
    if atk_power == 0:
        await update.message.reply_text("❌ شما هیچ ارتشی ندارید! اول سرباز بسازید.")
        return
        
    # شانس برد
    win_chance = atk_power / (atk_power + def_power + 1)
    if random.random() < win_chance:
        # غارت
        loot_gold = int(defender["res"]["طلا"] * 0.1)
        attacker["res"]["طلا"] += loot_gold
        defender["res"]["طلا"] -= loot_gold
        
        await update.message.reply_text(f"⚔️ **پیروزی!**\nقدرت شما: {atk_power} | قدرت دشمن: {def_power}\n💰 شما {loot_gold} طلا غارت کردید!")
        # اطلاع به مدافع
        try: await update.context.bot.send_message(int(target_id), "🚨 **هشدار!** به پادشاهی شما حمله شد و شکست خوردید!")
        except: pass
    else:
        # مجروح شدن مهاجم
        injured = int(attacker["army"].get("گارد جاویدان", 0) * 0.2)
        if injured > 0: attacker["army"]["گارد جاویدان"] -= injured
        await update.message.reply_text(f"💀 **شکست!**\nقدرت شما: {atk_power} | قدرت دشمن: {def_power}\nشما {injured} سرباز از دست دادید.")

# =====================================================================
# 🛡️ پنل مدیریت (فقط برای ادمین)
# =====================================================================
async def show_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "👑 **پنل مدیریت**\nلیست بازیکنان (برای بن/آنبن کلیک کنید):"
    keyboard = []
    for uid, data in users_db.items():
        if uid == ADMIN_ID: continue
        status = "🔴 بن" if data["banned"] else "🟢 فعال"
        name = data.get("name", "ناشناس")
        keyboard.append([InlineKeyboardButton(f"{status} | {name} ({uid})", callback_data=f"ban_{uid}")])
        
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def toggle_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    target_uid = query.data.replace("ban_", "")
    
    if target_uid in users_db:
        users_db[target_uid]["banned"] = not users_db[target_uid]["banned"]
        status = "بن شد" if users_db[target_uid]["banned"] else "آنبن شد"
        await query.answer(f"کاربر {status}!", show_alert=True)
    
    await show_admin_panel(update, context)

# =====================================================================
# 🚀 راه‌اندازی
# =====================================================================
# =====================================================================
# 💰 سیستم جدید: کسب درآمد و ارتقای منابع
# =====================================================================

# تنظیمات منابع جدید
RESOURCE_BUILDINGS = {
    "الوارگاه": {"name": "الوارگاه 🪵", "res_key": "چوب", "icon": "🪵"},
    "معدن سنگ": {"name": "معدن سنگ 🪨", "res_key": "سنگ", "icon": "🪨"},
    "مزرعه": {"name": "مزرعه 🌾", "res_key": "غذا", "icon": "🌾"},
    "معدن طلا": {"name": "معدن طلا 💰", "res_key": "طلا", "icon": "💰"},
    "معدن آهن": {"name": "معدن آهن ⛓️", "res_key": "آهن", "icon": "⛓️"},
}

# مقدار درآمدی که هر ساختمان در هر ساعت تولید میکنه
BASE_INCOME_PER_HOUR = 200

async def menu_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    user_id = query.from_user.id if query else update.effective_user.id
    user = get_user(user_id)
    
    text = "💰 **سیستم کسب درآمد و ارتقای منابع**\n\n"
    text += "هر چه سطح منابع خود را ارتقا دهید، درآمد ساعتی شما بیشتر می‌شود!\n\n"
    text += "برای ارتقا روی هر منبع کلیک کنید:\n"
    
    keyboard = []
    for res_b, b_info in RESOURCE_BUILDINGS.items():
        # گرفتن سطح فعلی از دیتابیس یا 1
        current_lvl = user.get("resource_levels", {}).get(res_b, 1)
        income = BASE_INCOME_PER_HOUR * current_lvl
        keyboard.append([InlineKeyboardButton(f"{b_info['icon']} {res_b} (لول {current_lvl}) - درآمد: {income}/ساعت", callback_data=f"inc_lvl_{res_b}")])
        
    # دکمه برای برداشت درآمد
    keyboard.append([InlineKeyboardButton("💰 برداشت همه درآمدها", callback_data="collect_all")])
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")])
    
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def upgrade_income_building(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    user = get_user(user_id)
    
    if "resource_levels" not in user:
        user["resource_levels"] = {k: 1 for k in RESOURCE_BUILDINGS}
        user["last_income_collect"] = time.time()

    res_b = query.data.replace("inc_lvl_", "")
    current_lvl = user["resource_levels"][res_b]
    
    # هزینه ارتقا (مثلا 1000 طلا در لول 1)
    cost_gold = 1000 * current_lvl
    
    if user["res"]["طلا"] >= cost_gold:
        user["res"]["طلا"] -= cost_gold
        user["resource_levels"][res_b] += 1
        await query.answer(f"✅ {res_b} به لول {current_lvl+1} ارتقا یافت!", show_alert=True)
    else:
        await query.answer(f"❌ نیاز به {cost_gold} طلا دارید!", show_alert=True)
        
    await menu_income(update, context)

async def collect_all_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    user = get_user(user_id)
    
    if "resource_levels" not in user:
        user["resource_levels"] = {k: 1 for k in RESOURCE_BUILDINGS}
        user["last_income_collect"] = time.time()
        await query.answer("هنوز زمانی از ارتقا نگذشته!", show_alert=True)
        return

    now = time.time()
    time_passed_hours = (now - user["last_income_collect"]) / 3600.0
    
    if time_passed_hours < 0.01: # کمتر از یک دقیقه
        await query.answer("برای برداشت درآمد کمی صبر کنید!", show_alert=True)
        return

    total_collected_text = ""
    for res_b, b_info in RESOURCE_BUILDINGS.items():
        lvl = user["resource_levels"][res_b]
        # درآمد کل = درآمد ساعتی * لول * زمان گذشته
        amount = int(BASE_INCOME_PER_HOUR * lvl * time_passed_hours)
        
        if amount > 0:
            user["res"][b_info["res_key"]] += amount
            total_collected_text += f"{b_info['icon']} {amount} {b_info['res_key']}\n"

    user["last_income_collect"] = now
    
    if not total_collected_text:
        await query.answer("درآمدی برای برداشت نیست!", show_alert=True)
    else:
        await query.message.reply_text(f"✅ **درآمد شما با موفقیت برداشت شد:**\n\n{total_collected_text}")
    
    await menu_income(update, context)
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", main_menu))
    app.add_handler(CommandHandler("admin", show_admin_panel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    
    app.add_handler(CallbackQueryHandler(main_menu, pattern="^menu_main$"))
    app.add_handler(CallbackQueryHandler(menu_castle, pattern="^menu_castle$"))
    app.add_handler(CallbackQueryHandler(menu_college, pattern="^menu_college$"))
    app.add_handler(CallbackQueryHandler(menu_army, pattern="^menu_army$"))
    app.add_handler(CallbackQueryHandler(menu_resources, pattern="^menu_res$"))
    app.add_handler(CallbackQueryHandler(menu_profile, pattern="^menu_profile$"))
    
    app.add_handler(CallbackQueryHandler(upgrade_action, pattern="^(up_castle|res_|train_)"))
    app.add_handler(CallbackQueryHandler(toggle_ban, pattern="^ban_"))

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
