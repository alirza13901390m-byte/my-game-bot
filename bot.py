import os
import time
import math
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")
ADMIN_ID = "8461453111"

# =====================================================================
# ⚙️ بخش تنظیمات اصلی
# =====================================================================

TROOPS_DB = {
    "infantry": {
        "name": "پیاده‌نظام 🛡️",
        "tiers": {
            1: {"name": "تقی", "atk": 8, "def": 12, "hp": 100, "cost_gold": 100, "cost_food": 50, "cost_iron": 10},
            2: {"name": "نیزه‌دار پارسی", "atk": 18, "def": 30, "hp": 180, "cost_gold": 200, "cost_food": 100, "cost_iron": 20},
            3: {"name": "شمشیرزن پارسی", "atk": 30, "def": 35, "hp": 250, "cost_gold": 400, "cost_food": 200, "cost_iron": 40},
            4: {"name": "سپردار پارسی", "atk": 40, "def": 60, "hp": 350, "cost_gold": 800, "cost_food": 400, "cost_iron": 80},
            5: {"name": "جنگجوی زره‌پوش", "atk": 60, "def": 80, "hp": 500, "cost_gold": 1600, "cost_food": 800, "cost_iron": 160},
            6: {"name": "نگهبان شاهنشاهی", "atk": 90, "def": 110, "hp": 700, "cost_gold": 3200, "cost_food": 1600, "cost_iron": 320},
            7: {"name": "گارد جاویدان", "atk": 130, "def": 150, "hp": 950, "cost_gold": 6400, "cost_food": 3200, "cost_iron": 640},
            8: {"name": "پهلوان پارسی", "atk": 180, "def": 200, "hp": 1300, "cost_gold": 12800, "cost_food": 6400, "cost_iron": 1280},
            9: {"name": "محافظان کوروش", "atk": 260, "def": 300, "hp": 1800, "cost_gold": 25600, "cost_food": 12800, "cost_iron": 2560}
        }
    },
    "cavalry": {
        "name": "سواره‌نظام 🐎",
        "tiers": {
            1: {"name": "سوارکار تازه‌کار", "atk": 15, "def": 10, "hp": 120, "cost_gold": 150, "cost_food": 80, "cost_iron": 15},
            2: {"name": "سوار نیزه‌دار", "atk": 30, "def": 20, "hp": 200, "cost_gold": 300, "cost_food": 160, "cost_iron": 30},
            3: {"name": "سواره‌نظام پارسی", "atk": 45, "def": 35, "hp": 300, "cost_gold": 600, "cost_food": 320, "cost_iron": 60},
            4: {"name": "سوار شمشیرزن", "atk": 70, "def": 50, "hp": 420, "cost_gold": 1200, "cost_food": 640, "cost_iron": 120},
            5: {"name": "سوار زره‌پوش", "atk": 100, "def": 75, "hp": 600, "cost_gold": 2400, "cost_food": 1280, "cost_iron": 240},
            6: {"name": "شوالیه پارسی", "atk": 140, "def": 100, "hp": 800, "cost_gold": 4800, "cost_food": 2560, "cost_iron": 480},
            7: {"name": "سواره‌نظام جاویدان", "atk": 190, "def": 140, "hp": 1100, "cost_gold": 9600, "cost_food": 5120, "cost_iron": 960},
            8: {"name": "سواران شاهنشاهی", "atk": 260, "def": 190, "hp": 1500, "cost_gold": 19200, "cost_food": 10240, "cost_iron": 1920},
            9: {"name": "گارد سواره کوروش", "atk": 350, "def": 260, "hp": 2000, "cost_gold": 38400, "cost_food": 20480, "cost_iron": 3840}
        }
    },
    "archer": {
        "name": "کمانداران 🏹",
        "tiers": {
            1: {"name": "تیرانداز تازه‌کار", "atk": 15, "def": 5, "hp": 80, "cost_gold": 120, "cost_food": 60, "cost_wood": 15},
            2: {"name": "کماندار ساده", "atk": 28, "def": 10, "hp": 130, "cost_gold": 240, "cost_food": 120, "cost_wood": 30},
            3: {"name": "کماندار پارسی", "atk": 45, "def": 18, "hp": 200, "cost_gold": 480, "cost_food": 240, "cost_wood": 60},
            4: {"name": "تیرانداز ماهر", "atk": 70, "def": 25, "hp": 280, "cost_gold": 960, "cost_food": 480, "cost_wood": 120},
            5: {"name": "کماندار زره‌پوش", "atk": 95, "def": 35, "hp": 380, "cost_gold": 1920, "cost_food": 960, "cost_wood": 240},
            6: {"name": "کماندار نخبه", "atk": 135, "def": 50, "hp": 500, "cost_gold": 3840, "cost_food": 1920, "cost_wood": 480},
            7: {"name": "تیرانداز جاویدان", "atk": 185, "def": 65, "hp": 700, "cost_gold": 7680, "cost_food": 3840, "cost_wood": 960},
            8: {"name": "کماندار شاهنشاهی", "atk": 250, "def": 85, "hp": 950, "cost_gold": 15360, "cost_food": 7680, "cost_wood": 1920},
            9: {"name": "کمانداران کوروش", "atk": 340, "def": 120, "hp": 1300, "cost_gold": 30720, "cost_food": 15360, "cost_wood": 3840}
        }
    },
    "siege": {
        "name": "ماشین‌های محاصره 🏰",
        "tiers": {
            1: {"name": "دژکوب ساده", "atk": 10, "def": 20, "hp": 300, "cost_gold": 200, "cost_wood": 100, "cost_stone": 50},
            2: {"name": "منجنیق کوچک", "atk": 35, "def": 20, "hp": 350, "cost_gold": 400, "cost_wood": 200, "cost_stone": 100},
            3: {"name": "بالیستا", "atk": 60, "def": 30, "hp": 450, "cost_gold": 800, "cost_wood": 400, "cost_stone": 200},
            4: {"name": "منجنیق سنگین", "atk": 90, "def": 45, "hp": 600, "cost_gold": 1600, "cost_wood": 800, "cost_stone": 400},
            5: {"name": "دژکوب زره‌دار", "atk": 120, "def": 80, "hp": 800, "cost_gold": 3200, "cost_wood": 1600, "cost_stone": 800},
            6: {"name": "برج محاصره", "atk": 150, "def": 110, "hp": 1000, "cost_gold": 6400, "cost_wood": 3200, "cost_stone": 1600},
            7: {"name": "منجنیق شاهنشاهی", "atk": 200, "def": 130, "hp": 1300, "cost_gold": 12800, "cost_wood": 6400, "cost_stone": 3200},
            8: {"name": "بالیستای آتشین", "atk": 270, "def": 160, "hp": 1600, "cost_gold": 25600, "cost_wood": 12800, "cost_stone": 6400},
            9: {"name": "اژدهای محاصره", "atk": 380, "def": 220, "hp": 2200, "cost_gold": 51200, "cost_wood": 25600, "cost_stone": 12800}
        }
    }
}

BUILDINGS_CONFIG = {
    "farm": {"name": "مزرعه 🌾", "base_income": 30000, "res_key": "food"},
    "gold_mine": {"name": "معدن طلا 💰", "base_income": 10000, "res_key": "gold"},
    "iron_mine": {"name": "معدن آهن ⛓️", "base_income": 5000, "res_key": "iron"},
    "stone_mine": {"name": "معدن سنگ 🪨", "base_income": 8000, "res_key": "stone"},
    "lumber": {"name": "چوب‌بری 🪵", "base_income": 8000, "res_key": "wood"},
    "barracks": {"name": "سربازخانه ⚔️", "base_income": 0, "res_key": "none"},
    "hospital": {"name": "بیمارستان 🏥", "base_income": 0, "res_key": "none"}
}

# =====================================================================
# 💾 دیتابیس کاربران
# =====================================================================
users_db = {}

def get_user(user_id, name="فرمانده"):
    uid = str(user_id)
    if uid not in users_db:
        users_db[uid] = {
            "name": name,
            "res": {"gold": 50000, "food": 100000, "wood": 50000, "stone": 50000, "iron": 20000},
            "buildings": {k: {"lvl": 1, "last_collect": time.time()} for k in BUILDINGS_CONFIG},
            "army": {},
            "hospital": {},
            "xp": 0,
            "level": 1
        }
        if uid == ADMIN_ID:
            users_db[uid]["res"] = {"gold": 99999999, "food": 99999999, "wood": 99999999, "stone": 99999999, "iron": 99999999}
            for b in users_db[uid]["buildings"]: users_db[uid]["buildings"][b]["lvl"] = 10
    return users_db[uid]

def format_num(num):
    if num >= 1000000: return f"{num/1000000:.1f}M"
    if num >= 1000: return f"{num/1000:.1f}K"
    return str(int(num))

def calc_army_stats(user):
    total_atk, total_def, total_hp = 0, 0, 0
    for troop_id, count in user["army"].items():
        if count > 0:
            cat, tier = troop_id.split("_")
            stats = TROOPS_DB[cat]["tiers"][int(tier)]
            total_atk += stats["atk"] * count
            total_def += stats["def"] * count
            total_hp += stats["hp"] * count
    return total_atk, total_def, total_hp

# =====================================================================
# 🎮 منوها
# =====================================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    get_user(update.effective_user.id, update.effective_user.first_name)
    await main_menu(update, context)

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    user_id = query.from_user.id if query else update.effective_user.id
    user = get_user(user_id)
    
    atk, df, hp = calc_army_stats(user)
    
    text = (
        f"👑 **تمدن کوروش** - سطح {user['level']}\n\n"
        f"💰 طلا: {format_num(user['res']['gold'])} | 🌾 غذا: {format_num(user['res']['food'])}\n"
        f"🪵 چوب: {format_num(user['res']['wood'])} | 🪨 سنگ: {format_num(user['res']['stone'])} | ⛓️ آهن: {format_num(user['res']['iron'])}\n\n"
        f"⚔️ حمله: {format_num(atk)} | 🛡️ دفاع: {format_num(df)} | ❤️ جان: {format_num(hp)}\n\n"
        "از منوی زیر انتخاب کنید:"
    )
    
    keyboard = [
        [InlineKeyboardButton("🏗️ ساختمان‌ها و منابع", callback_data="menu_buildings")],
        [InlineKeyboardButton("⚔️ آموزشگاه ارتش", callback_data="menu_training_cats")],
        [InlineKeyboardButton("🏥 بیمارستان", callback_data="menu_hospital")],
        [InlineKeyboardButton("👤 پروفایل من", callback_data="menu_profile")]
    ]
    
    if query: await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def menu_buildings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = get_user(query.from_user.id)
    
    keyboard = []
    for b_key, b_info in BUILDINGS_CONFIG.items():
        lvl = user["buildings"][b_key]["lvl"]
        keyboard.append([InlineKeyboardButton(f"{b_info['name']} - سطح {lvl}", callback_data=f"b_info_{b_key}")])
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")])
    
    await query.edit_message_text("🏗️ **ساختمان‌ها:**", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def building_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = get_user(query.from_user.id)
    b_key = query.data.replace("b_info_", "")
    b_info = BUILDINGS_CONFIG[b_key]
    b_data = user["buildings"][b_key]
    lvl = b_data["lvl"]
    
    text = f"🏗️ **{b_info['name']}** (سطح {lvl})\n\n"
    keyboard = []
    
    if b_info["base_income"] > 0:
        now = time.time()
        hourly_income = b_info["base_income"] * (2 ** (lvl - 1))
        earned = int(((now - b_data["last_collect"]) / 3600) * hourly_income)
        text += f"📈 درآمد: {format_num(hourly_income)}/ساعت\n💎 آماده برداشت: **{format_num(earned)}**\n\n"
        if earned > 0:
            keyboard.append([InlineKeyboardButton("🖐️ برداشت", callback_data=f"b_collect_{b_key}")])
    
    cost = {"wood": int(1000*(lvl**1.8)), "stone": int(1000*(lvl**1.8)), "iron": int(500*(lvl**1.8)), "gold": int(2000*(lvl**1.8))}
    text += f"⬆️ هزینه ارتقا: 🪵{format_num(cost['wood'])} | 🪨{format_num(cost['stone'])} | ⛓️{format_num(cost['iron'])} | 💰{format_num(cost['gold'])}\n"
    
    if all(user["res"][k] >= v for k, v in cost.items()):
        keyboard.append([InlineKeyboardButton("⬆️ ارتقا", callback_data=f"b_upg_{b_key}")])
    else:
        text += "❌ منابع کافی نیست.\n"
        
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_buildings")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def building_collect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    b_key = query.data.replace("b_collect_", "")
    b_info = BUILDINGS_CONFIG[b_key]
    b_data = user["buildings"][b_key]
    
    hourly_income = b_info["base_income"] * (2 ** (b_data["lvl"] - 1))
    earned = int(((time.time() - b_data["last_collect"]) / 3600) * hourly_income)
    
    if earned > 0:
        user["res"][b_info["res_key"]] += earned
        b_data["last_collect"] = time.time()
        await query.answer(f"✅ {format_num(earned)} برداشت شد!", show_alert=True)
    else:
        await query.answer("درآمدی تولید نشده!", show_alert=True)
    await building_info(update, context)

async def building_upgrade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    b_key = query.data.replace("b_upg_", "")
    lvl = user["buildings"][b_key]["lvl"]
    cost = {"wood": int(1000*(lvl**1.8)), "stone": int(1000*(lvl**1.8)), "iron": int(500*(lvl**1.8)), "gold": int(2000*(lvl**1.8))}
    
    if all(user["res"][k] >= v for k, v in cost.items()):
        for k, v in cost.items(): user["res"][k] -= v
        user["buildings"][b_key]["lvl"] += 1
        await query.answer("✅ ارتقا موفق!", show_alert=True)
    else:
        await query.answer("❌ منابع کافی نیست!", show_alert=True)
    await building_info(update, context)

async def menu_training_cats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton(TROOPS_DB["infantry"]["name"], callback_data="train_cat_infantry")],
        [InlineKeyboardButton(TROOPS_DB["cavalry"]["name"], callback_data="train_cat_cavalry")],
        [InlineKeyboardButton(TROOPS_DB["archer"]["name"], callback_data="train_cat_archer")],
        [InlineKeyboardButton(TROOPS_DB["siege"]["name"], callback_data="train_cat_siege")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")]
    ]
    await query.edit_message_text("⚔️ **دسته‌های ارتش را انتخاب کنید:**", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def menu_training_tiers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = get_user(query.from_user.id)
    cat = query.data.replace("train_cat_", "")
    
    barracks_lvl = user["buildings"]["barracks"]["lvl"]
    text = f"{TROOPS_DB[cat]['name']} - سطح سربازخانه: {barracks_lvl}\n\n"
    keyboard = []
    
    for tier, data in TROOPS_DB[cat]["tiers"].items():
        if barracks_lvl >= tier:
            keyboard.append([InlineKeyboardButton(f"رده {tier}: {data['name']}", callback_data=f"train_tier_{cat}_{tier}")])
        else:
            keyboard.append([InlineKeyboardButton(f"🔒 رده {tier}: {data['name']} (سربازخانه {tier})", callback_data="locked")])
            
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="menu_training_cats")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def training_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, _, cat, tier = query.data.split("_")
    tier = int(tier)
    t_data = TROOPS_DB[cat]["tiers"][tier]
    
    text = f"⚔️ **{t_data['name']}** (رده {tier})\n\n"
    text += f"آمار هر نفر: ⚔️{t_data['atk']} | 🛡️{t_data['def']} | ❤️{t_data['hp']}\n\n"
    text += "هزینه هر نفر:\n"
    for res, amount in t_data.items():
        if res.startswith("cost_"):
            text += f"🔸 {format_num(amount)} {res.replace('cost_', '')}\n"
    
    keyboard = [
        [InlineKeyboardButton("۱ نفر", callback_data=f"t_train_{cat}_{tier}_1"), InlineKeyboardButton("۱۰ نفر", callback_data=f"t_train_{cat}_{tier}_10")],
        [InlineKeyboardButton("۱۰۰ نفر", callback_data=f"t_train_{cat}_{tier}_100"), InlineKeyboardButton("۱۰۰۰ نفر", callback_data=f"t_train_{cat}_{tier}_1000")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data=f"train_cat_{cat}")]
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def train_troop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    _, _, cat, tier, qty = query.data.split("_")
    tier, qty = int(tier), int(qty)
    t_data = TROOPS_DB[cat]["tiers"][tier]
    troop_id = f"{cat}_{tier}"
    
    total_cost = {}
    for key, val in t_data.items():
        if key.startswith("cost_"):
            total_cost[key.replace("cost_", "")] = val * qty
            
    if all(user["res"].get(k, 0) >= v for k, v in total_cost.items()):
        for k, v in total_cost.items(): user["res"][k] -= v
        user["army"][troop_id] = user["army"].get(troop_id, 0) + qty
        await query.answer(f"✅ {format_num(qty)} {t_data['name']} آموزش دیدند!", show_alert=True)
    else:
        await query.answer("❌ منابع کافی نیست!", show_alert=True)
    await training_info(update, context)

async def menu_hospital(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = get_user(query.from_user.id)
    
    total_wounded = sum(user["hospital"].values())
    capacity = 50 + (user["buildings"]["hospital"]["lvl"] - 1) * 50
    
    text = f"🏥 **بیمارستان**\nظرفیت: {total_wounded} / {capacity}\n\n"
    keyboard = []
    if total_wounded > 0:
        text += "سربازان مجروح شما:\n"
        for troop_id, count in user["hospital"].items():
            if count > 0:
                cat, tier = troop_id.split("_")
                t_name = TROOPS_DB[cat]["tiers"][int(tier)]["name"]
                text += f"🔸 {count} {t_name}\n"
                keyboard.append([InlineKeyboardButton(f"درمان {t_name}", callback_data=f"heal_{troop_id}")])
    else:
        text += "هیچ سرباز مجروحی ندارید."
    keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def heal_troops(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = get_user(query.from_user.id)
    troop_id = query.data.replace("heal_", "")
    count = user["hospital"].get(troop_id, 0)
    
    if count > 0:
        cat, tier = troop_id.split("_")
        t_data = TROOPS_DB[cat]["tiers"][int(tier)]
        cost_gold = int(t_data["cost_gold"] * 0.2) * count
        cost_food = int(t_data["cost_food"] * 0.2) * count
        
        if user["res"]["gold"] >= cost_gold and user["res"]["food"] >= cost_food:
            user["res"]["gold"] -= cost_gold
            user["res"]["food"] -= cost_food
            user["army"][troop_id] = user["army"].get(troop_id, 0) + count
            user["hospital"][troop_id] = 0
            await query.answer(f"✅ {count} سرباز درمان شدند!", show_alert=True)
        else:
            await query.answer("❌ منابع کافی نیست!", show_alert=True)
    await menu_hospital(update, context)

async def menu_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = get_user(query.from_user.id)
    atk, df, hp = calc_army_stats(user)
    
    text = f"👤 **پروفایل فرمانده**\n\n⚔️ حمله: {format_num(atk)}\n🛡️ دفاع: {format_num(df)}\n❤️ جان: {format_num(hp)}\n\n**ارتش شما:**\n"
    if not user["army"]: text += "خالی"
    for troop_id, count in user["army"].items():
        if count > 0:
            cat, tier = troop_id.split("_")
            t_name = TROOPS_DB[cat]["tiers"][int(tier)]["name"]
            text += f"🔸 {format_num(count)} {t_name}\n"
            
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")]]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# =====================================================================
# 🚀 راه‌اندازی
# =====================================================================
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    
    app.add_handler(CallbackQueryHandler(main_menu, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(menu_buildings, pattern="^menu_buildings$"))
    app.add_handler(CallbackQueryHandler(building_info, pattern="^b_info_"))
    app.add_handler(CallbackQueryHandler(building_collect, pattern="^b_collect_"))
    app.add_handler(CallbackQueryHandler(building_upgrade, pattern="^b_upg_"))
    
    app.add_handler(CallbackQueryHandler(menu_training_cats, pattern="^menu_training_cats$"))
    app.add_handler(CallbackQueryHandler(menu_training_tiers, pattern="^train_cat_"))
    app.add_handler(CallbackQueryHandler(training_info, pattern="^train_tier_"))
    app.add_handler(CallbackQueryHandler(train_troop, pattern="^t_train_"))
    
    app.add_handler(CallbackQueryHandler(menu_hospital, pattern="^menu_hospital$"))
    app.add_handler(CallbackQueryHandler(heal_troops, pattern="^heal_"))
    
    app.add_handler(CallbackQueryHandler(menu_profile, pattern="^menu_profile$"))
    
    async def locked_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.callback_query.answer("🔒 این بخش هنوز باز نشده است!", show_alert=True)
        
    app.add_handler(CallbackQueryHandler(locked_callback, pattern="^locked$"))

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
