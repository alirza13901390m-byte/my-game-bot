import os
import time
import random
import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

# =====================================================================
# 🌟 بخش تنظیمات (مالک بازی و قوانین)
# =====================================================================
ADMIN_ID = "8461453111" # 👈 آیدی شما (مالک)

# تنظیمات ساختمان‌ها
BUILDINGS = {
    "castle": {"name": "قلعه 🏰", "icon": "🏰"},
    "farm": {"name": "مزرعه 🌾", "icon": "🌾", "res": "food"},
    "gold_mine": {"name": "معدن طلا 💰", "icon": "💰", "res": "gold"},
    "stone_mine": {"name": "معدن سنگ 🪨", "icon": "🪨", "res": "stone"},
    "lumber": {"name": "الوارگاه 🪵", "icon": "🪵", "res": "wood"},
    "inf_academy": {"name": "آموزشگاه پیاده ⚔️", "icon": "⚔️", "req": 1},
    "cav_academy": {"name": "آموزشگاه سواره 🐎", "icon": "🐎", "req": 3},
    "arc_academy": {"name": "آموزشگاه کمان 🏹", "icon": "🏹", "req": 5},
    "cat_academy": {"name": "آموزشگاه منجنیق 🪨", "icon": "🪨", "req": 8},
    "storage": {"name": "انبار 📦", "icon": "📦"},
    "wall": {"name": "دیوار 🧱", "icon": "🧱"},
    "hospital": {"name": "بیمارستان 🏥", "icon": "🏥"},
    "college": {"name": "کالج 🧪", "icon": "🧪"}
}

# تنظیمات ارتش (دسته بندی ها)
ARMY_TYPES = {
    "infantry": "پیاده‌نظام ⚔️",
    "cavalry": "سواره‌نظام 🐎",
    "archer": "کمان‌دار 🏹",
    "catapult": "منجنیق 🪨"
}

# فرمانرواها و بونوس‌ها
COMMANDERS = {
    "cyrus": {"name": "کوروش (➕۳۰٪ منابع)", "buff": "res", "val": 0.3},
    "darius": {"name": "داریوش (➕۲۵٪ طلا)", "buff": "gold", "val": 0.25},
    "arash": {"name": "آرش (➕۳۰٪ کمان)", "buff": "archer", "val": 0.3},
    "rostam": {"name": "رستم (➕۳۰٪ پیاده)", "buff": "infantry", "val": 0.3},
    "nader": {"name": "نادرشاه (➕۳۵٪ حمله)", "buff": "attack", "val": 0.35}
}

# آیتم‌های بازار سیاه
MARKET = {
    "sword": {"name": "شمشیر (➕۱۰ حمله)", "price": 100},
    "armor": {"name": "زره (➕۱۰ دفاع)", "price": 100},
    "shield": {"name": "سپر صلح", "price": 500}
}

# =====================================================================
# 💾 دیتابیس
# =====================================================================
users_db = {}

def get_user(user_id, name="بازیکن"):
    uid = str(user_id)
    if uid not in users_db:
        users_db[uid] = {
            "name": name,
            "kingdom": "پادشاهی ناشناس",
            "res": {"gold": 2000, "stone": 500, "wood": 500, "food": 1000, "gems": 50},
            "b": {k: {"lvl": 1, "upg_end": 0, "last_coll": time.time()} for k in BUILDINGS},
            "army": {"infantry": 50, "cavalry": 20, "archer": 30, "catapult": 0},
            "hosp": {"infantry": 0, "cavalry": 0, "archer": 0, "catapult": 0},
            "cmd": None, "daily": 0, "shield": 0,
            "reports": []
        }
        if uid == ADMIN_ID:
            for b in users_db[uid]["b"]: users_db[uid]["b"][b]["lvl"] = 25
            users_db[uid]["res"] = {"gold": 9999999, "stone": 9999999, "wood": 9999999, "food": 9999999, "gems": 9999999}
            users_db[uid]["kingdom"] = "پادشاه کل"
    return users_db[uid]

def format_time(s):
    if s <= 0: return "آماده"
    m, s = divmod(int(s), 60)
    h, m = divmod(m, 60)
    d, h = divmod(h, 24)
    if d: return f"{d} روز {h} ساعت"
    if h: return f"{h} ساعت {m} دقیقه"
    if m: return f"{m} دقیقه {s} ثانیه"
    return f"{s} ثانیه"

def calc_power(u):
    power = sum(count * (10 * (1.5 ** i)) for i, (t, count) in enumerate(u["army"].items()) if count > 0)
    # بونوس فرمانروا
    if u["cmd"] in ["arash", "rostam", "nader"]:
        power *= (1 + COMMANDERS[u["cmd"]]["val"])
    return int(power)

# =====================================================================
# 🎮 منوها و هندلرها
# =====================================================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    get_user(update.effective_user.id, update.effective_user.first_name)
    await main_menu(update, context)

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🏰 ساختمان‌ها", callback_data="menu_b"), InlineKeyboardButton("⚔️ ارتش", callback_data="menu_a")],
        [InlineKeyboardButton("🏥 بیمارستان", callback_data="menu_h"), InlineKeyboardButton("🏪 بازار سیاه", callback_data="menu_m")],
        [InlineKeyboardButton("👤 پروفایل من", callback_data="menu_p"), InlineKeyboardButton("🏆 لیدربورد", callback_data="menu_t")],
        [InlineKeyboardButton("🎁 جایزه روزانه", callback_data="daily")]
    ]
    text = "👑 **به بازی کلش آو کلنز خوش آمدید!**\nیک گزینه را انتخاب کنید:"
    
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# --- منوی ساختمان‌ها ---
async def menu_buildings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    user = get_user(query.from_user.id)
    
    keyboard = []
    row = []
    for b_key, b_data in BUILDINGS.items():
        lvl = user["b"][b_key]["lvl"]
        btn = InlineKeyboardButton(f"{b_data['icon']} {lvl}", callback_data=f"info_{b_key}")
        row.append(btn)
        if len(row) == 3:
            keyboard.append(row); row = []
    if row: keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")])
    await query.edit_message_text("🏰 **ساختمان‌های شما** (عدد = لول):\nروی هر ساختمان بزنید:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def building_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    user = get_user(query.from_user.id)
    b_key = query.data.replace("info_", "")
    b = user["b"][b_key]
    lvl = b["lvl"]
    now = time.time()
    
    text = f"🏰 **{BUILDINGS[b_key]['name']}** (لول {lvl})\n\n"
    keyboard = []
    
    if b["upg_end"] > now:
        text += f"⏳ در حال ارتقا: {format_time(b['upg_end'] - now)}"
    else:
        if lvl < 25:
            cost_gold, cost_stone, cost_wood = 200*(lvl**2), 100*(lvl**2), 100*(lvl**2)
            text += f"💰 هزینه ارتقا: {cost_gold} طلا، {cost_stone} سنگ، {cost_wood} الوار\n"
            keyboard.append([InlineKeyboardButton("⬆️ ارتقا", callback_data=f"upg_{b_key}")])
        
        if "res" in BUILDINGS[b_key]:
            time_passed = now - b["last_coll"]
            amount = min(int(((500 * lvl) / 3600) * time_passed), 5000 * user["b"]["storage"]["lvl"])
            text += f"\n📦 آماده برداشت: {amount}\n"
            if amount > 0:
                keyboard.append([InlineKeyboardButton("🖐️ برداشت درآمد", callback_data=f"coll_{b_key}")])
                
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_b")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def upgrade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    b_key = query.data.replace("upg_", "")
    b = user["b"][b_key]
    lvl = b["lvl"]
    
    costs = {"gold": 200*(lvl**2), "stone": 100*(lvl**2), "wood": 100*(lvl**2)}
    if all(user["res"][k] >= v for k, v in costs.items()):
        for k, v in costs.items(): user["res"][k] -= v
        # زمان ارتقا (2 دقیقه در لول 1، 15 روز در لول 24)
        upg_time = (lvl ** 2) * 120 
        b["upg_end"] = time.time() + upg_time
        b["lvl"] += 1
        await query.answer("✅ ارتقا شروع شد!", show_alert=True)
    else:
        await query.answer("❌ منابع کافی ندارید!", show_alert=True)
    await building_info(update, context)

async def collect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    b_key = query.data.replace("coll_", "")
    b = user["b"][b_key]
    
    time_passed = time.time() - b["last_coll"]
    amount = min(int(((500 * b["lvl"]) / 3600) * time_passed), 5000 * user["b"]["storage"]["lvl"])
    
    if amount > 0:
        res_type = BUILDINGS[b_key]["res"]
        user["res"][res_type] += amount
        b["last_coll"] = time.time()
        await query.answer(f"✅ {amount} {res_type} برداشت شد!", show_alert=True)
    else:
        await query.answer("استخر خالی است!", show_alert=True)
    await building_info(update, context)

# --- منوی ارتش و آموزش ---
async def menu_army(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    keyboard = [[InlineKeyboardButton(name, callback_data=f"tr_{key}")] for key, name in ARMY_TYPES.items()]
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")])
    await query.edit_message_text("⚔️ **آموزشگاه ارتش**\nنوع سرباز را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def train_troop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    t_key = query.data.replace("tr_", "")
    user = get_user(query.from_user.id)
    
    # بررسی قفل آموزشگاه
    academy = f"{t_key[:3]}_academy" if t_key != "catapult" else "cat_academy"
    if t_key == "cavalry": academy = "cav_academy"
    if t_key == "archer": academy = "arc_academy"
    if t_key == "infantry": academy = "inf_academy"
    
    req_lvl = BUILDINGS[academy]["req"]
    if user["b"][academy]["lvl"] < req_lvl:
        await query.answer(f"❌ برای آموزش این سرباز، {BUILDINGS[academy]['name']} باید حداقل لول {req_lvl} باشد!", show_alert=True)
        return
        
    # هزینه پایه و قدرت (ساده سازی شده برای نمایش)
    base_cost = 50
    if user["res"]["gold"] >= base_cost and user["res"]["food"] >= 20:
        user["res"]["gold"] -= base_cost
        user["res"]["food"] -= 20
        user["army"][t_key] += 1
        await query.answer(f"✅ یک {ARMY_TYPES[t_key]} آموزش دید و به ارتش پیوست!", show_alert=True)
    else:
        await query.answer("❌ طلا یا غذا کافی نیست!", show_alert=True)

# --- بیمارستان ---
async def menu_hospital(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    user = get_user(query.from_user.id)
    total = sum(user["hosp"].values())
    
    text = f"🏥 **بیمارستان**\nظرفیت: {50 + (user['b']['hospital']['lvl'] - 1) * 200}\nسربازان مجروح: {total}\n\n"
    keyboard = []
    if total > 0:
        text += "هزینه درمان: ۲۰٪ قیمت اولیه (با طلا)"
        keyboard.append([InlineKeyboardButton("💊 درمان همه", callback_data="heal")])
    else:
        text += "هیچ سرباز مجروحی ندارید."
    
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def heal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    user = get_user(query.from_user.id)
    cost = sum(count * 10 for count in user["hosp"].values()) # هزینه تستی
    
    if user["res"]["gold"] >= cost and cost > 0:
        user["res"]["gold"] -= cost
        for t, c in user["hosp"].items():
            user["army"][t] += c
            user["hosp"][t] = 0
        await query.answer("✅ همه سربازان درمان شدند!", show_alert=True)
    else:
        await query.answer("❌ طلای کافی ندارید!", show_alert=True)
    await menu_hospital(update, context)

# --- بازار سیاه ---
async def menu_market(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    keyboard = [[InlineKeyboardButton(f"{item['name']} - {item['price']}💎", callback_data=f"buy_{key}")] for key, item in MARKET.items()]
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")])
    await query.edit_message_text("🏪 **بازار سیاه**\nبا جواهر خرید کنید:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def buy_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    user = get_user(query.from_user.id)
    item_key = query.data.replace("buy_", "")
    price = MARKET[item_key]["price"]
    
    if user["res"]["gems"] >= price:
        user["res"]["gems"] -= price
        if item_key == "shield":
            user["shield"] = time.time() + 86400 # 24 ساعت سپر
        await query.answer(f"✅ {MARKET[item_key]['name']} خریداری شد!", show_alert=True)
    else:
        await query.answer("❌ جواهر کافی ندارید!", show_alert=True)

# --- پروفایل و لیدربورد ---
async def menu_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    user = get_user(query.from_user.id)
    
    text = (
        f"👑 **پادشاهی:** {user['kingdom']}\n"
        f"💰 طلا: {int(user['res']['gold'])} | 🪨 سنگ: {int(user['res']['stone'])}\n"
        f"🪵 الوار: {int(user['res']['wood'])} | 🌾 غذا: {int(user['res']['food'])}\n"
        f"💎 جواهر: {user['res']['gems']}\n\n"
        f"⚔️ قدرت ارتش: {calc_power(user)}\n"
        f"👤 فرمانروا: {COMMANDERS[user['cmd']]['name'] if user['cmd'] else 'ندارد'}\n"
    )
    keyboard = [[InlineKeyboardButton("🛡️ انتخاب فرمانروا", callback_data="pick_cmd")], [InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")]]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def pick_commander(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    keyboard = [[InlineKeyboardButton(cmd['name'], callback_data=f"setcmd_{key}")] for key, cmd in COMMANDERS.items()]
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_p")])
    await query.edit_message_text("👤 **فرمانروای خود را انتخاب کنید:**", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def set_commander(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    user = get_user(query.from_user.id)
    cmd = query.data.replace("setcmd_", "")
    user["cmd"] = cmd
    await query.answer("✅ فرمانروا انتخاب شد!", show_alert=True)
    await menu_profile(update, context)

async def top_players(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    sorted_users = sorted(users_db.values(), key=lambda x: calc_power(x), reverse=True)[:10]
    
    text = "🏆 **۱۰ بازیکن برتر:**\n\n"
    for i, u in enumerate(sorted_users, 1):
        text += f"{i}. {u['kingdom']} - قدرت: {calc_power(u)}\n"
        
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_main")]]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# --- حمله (PvP) ---
async def attack_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    attacker = get_user(update.effective_user.id)
    
    if not context.args:
        await update.message.reply_text("❌ آیدی عددی حریف را وارد کنید. مثال:\n`/attack 12345678`", parse_mode="Markdown")
        return
        
    target_id = context.args[0]
    if target_id not in users_db or target_id == str(update.effective_user.id):
        await update.message.reply_text("❌ حریف نامعتبر است! (باید قبلاً /start زده باشد)")
        return
        
    defender = users_db[target_id]
    
    if defender["shield"] > time.time():
        await update.message.reply_text(f"🛡️ حریف سپر صلح دارد! زمان: {format_time(defender['shield'] - time.time())}")
        return
        
    atk_p, def_p = calc_power(attacker), calc_power(defender)
    if atk_p == 0:
        await update.message.reply_text("❌ شما ارتشی ندارید!")
        return
        
    win = random.random() < (atk_p / (atk_p + def_p + 1))
    
    if win:
        loot_gold = int(defender["res"]["gold"] * 0.1)
        attacker["res"]["gold"] += loot_gold
        defender["res"]["gold"] -= loot_gold
        
        # مجروحیت مدافع
        injured = int(defender["army"]["infantry"] * 0.2)
        defender["army"]["infantry"] -= injured
        defender["hosp"]["infantry"] += injured
        
        await update.message.reply_text(f"⚔️ **پیروزی!**\nقدرت شما: {atk_p} | دشمن: {def_p}\n💰 غنیمت: {loot_gold} طلا\n🩸 دشمن {injured} سرباز مجروح داد.")
        try:
            await context.bot.send_message(int(target_id), "🚨 **هشدار!** پادشاهی شما مورد حمله قرار گرفت و شکست خورد!\nشما ۲ ساعت سپر صلح گرفتید.")
            defender["shield"] = time.time() + 7200
        except: pass
    else:
        injured = int(attacker["army"]["infantry"] * 0.2)
        attacker["army"]["infantry"] -= injured
        attacker["hosp"]["infantry"] += injured
        await update.message.reply_text(f"💀 **شکست!**\nقدرت شما: {atk_p} | دشمن: {def_p}\nشما {injured} سرباز مجروح دادید.")

# --- سایر دستورات ---
async def daily_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    user_id = query.from_user.id if query else update.effective_user.id
    user = get_user(user_id)
    
    if time.time() - user["daily"] < 86400:
        msg = f"⏳ زمان باقی‌مانده: {format_time(86400 - (time.time() - user['daily']))}"
    else:
        user["res"]["gold"] += 500; user["res"]["stone"] += 300
        user["res"]["wood"] += 300; user["res"]["food"] += 500; user["res"]["gems"] += 5
        user["daily"] = time.time()
        msg = "🎁 **جایزه روزانه دریافت شد!**\n500 طلا، 300 سنگ، 300 الوار، 500 غذا، 5 جواهر"
        
    if query: await query.message.reply_text(msg)
    else: await update.message.reply_text(msg)

async def set_kingdom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ مثال: `/setkingdom پارس`", parse_mode="Markdown")
        return
    user = get_user(update.effective_user.id)
    user["kingdom"] = " ".join(context.args)
    await update.message.reply_text(f"✅ نام پادشاهی شما به «{user['kingdom']}» تغییر یافت.")

# =====================================================================
# 🚀 راه‌اندازی
# =====================================================================
def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setkingdom", set_kingdom))
    app.add_handler(CommandHandler("daily", daily_cmd))
    app.add_handler(CommandHandler("attack", attack_cmd))
    
    app.add_handler(CallbackQueryHandler(main_menu, pattern="^menu_main$"))
    app.add_handler(CallbackQueryHandler(menu_buildings, pattern="^menu_b$"))
    app.add_handler(CallbackQueryHandler(menu_army, pattern="^menu_a$"))
    app.add_handler(CallbackQueryHandler(menu_hospital, pattern="^menu_h$"))
    app.add_handler(CallbackQueryHandler(menu_market, pattern="^menu_m$"))
    app.add_handler(CallbackQueryHandler(menu_profile, pattern="^menu_p$"))
    app.add_handler(CallbackQueryHandler(top_players, pattern="^menu_t$"))
    
    app.add_handler(CallbackQueryHandler(building_info, pattern="^info_"))
    app.add_handler(CallbackQueryHandler(upgrade, pattern="^upg_"))
    app.add_handler(CallbackQueryHandler(collect, pattern="^coll_"))
    app.add_handler(CallbackQueryHandler(train_troop, pattern="^tr_"))
    app.add_handler(CallbackQueryHandler(heal, pattern="^heal$"))
    app.add_handler(CallbackQueryHandler(buy_item, pattern="^buy_"))
    app.add_handler(CallbackQueryHandler(pick_commander, pattern="^pick_cmd$")(set_commander, pattern="^setcmd_"))
    app.add_handler(CallbackQueryHandler(daily_cmd, pattern="^daily$"))
    
    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
    app.add_handler(CallbackQueryHandler(se
