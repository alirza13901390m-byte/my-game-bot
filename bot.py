# ============================================================
# bot.py — شاهان پارس (نسخه نهایی، یکپارچه و بدون خطا)
# ============================================================

import os
import sqlite3
import threading
import random
from datetime import datetime, timedelta
import telebot
from telebot import types
from flask import Flask

# ============================================================
# بخش ۱: تنظیمات و راه‌اندازی اولیه
# ============================================================
app = Flask(__name__)

@app.route('/')
def home():
    return "شاهان پارس زنده است 🏰"

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")
DB_PATH = "shahan_pars.db"

# ============================================================
# بخش ۲: داده‌های بازی (قلمروها، ساختمون‌ها، تنظیمات درآمد)
# ============================================================
REALMS = {
    "pars":  {"name": "پارس",  "desc": "سرزمین اصلی هخامنشیان"},
    "mad":   {"name": "ماد",   "desc": "سرزمین کوهستانی و جنگلی"},
    "parth": {"name": "پارت",  "desc": "سرزمین سواران ماهر"},
    "sasan": {"name": "ساسان", "desc": "امپراتوری ساسانی"},
    "elam":  {"name": "ایلام", "desc": "سرزمین ابریشم و تجارت"},
}

# سیستم درآمد ساعتی
HOURLY_BASE_NORMAL = 50_000
HOURLY_BASE_GOLD = 10_000
LEVEL_MULTIPLIER = 1.5
MAX_ACCUMULATION_HOURS = 8

# ساختمون‌ها (هزینه‌ها فقط طلا، ضریب ارتقا ۱.۷۵ - معدن طلا ۱۰۰ هزار، بقیه ۷۵ هزار)
BUILDINGS = {
    "gold_mine": {
        "name": "🪙 معدن طلا",
        "max_level": 10,
        "base_production": {"gold": 100},
        "upgrade_cost": {"gold": 100000},
        "cost_multiplier": 1.75,
    },
    "farm": {
        "name": "🌾 مزرعه",
        "max_level": 10,
        "base_production": {"food": 50},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
    "lumberjack": {
        "name": "🪵 چوب‌بری",
        "max_level": 10,
        "base_production": {"wood": 30},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
    "quarry": {
        "name": "⛏️ معدن سنگ",
        "max_level": 10,
        "base_production": {"stone": 25},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
    "iron_mine": {
        "name": "⚒️ معدن آهن",
        "max_level": 10,
        "base_production": {"iron": 10},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
}

# ============================================================
# بخش ۳: دیتابیس
# ============================================================
def add_column_if_not_exists(cursor, table, column, definition):
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    if column not in columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS players (
        user_id INTEGER PRIMARY KEY, username TEXT, name TEXT, gender TEXT, realm TEXT, 
        level INTEGER DEFAULT 1, xp INTEGER DEFAULT 0, gold INTEGER DEFAULT 800, 
        wood INTEGER DEFAULT 600, stone INTEGER DEFAULT 500, food INTEGER DEFAULT 1000, 
        gem INTEGER DEFAULT 30, silk INTEGER DEFAULT 10, castle_level INTEGER DEFAULT 1, 
        last_collect TEXT, last_relation TEXT, divorce_date TEXT, created_at TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS marriages (
        id INTEGER PRIMARY KEY AUTOINCREMENT, husband_id INTEGER, wife_id INTEGER, 
        status TEXT DEFAULT 'pending', proposal_date TEXT, marriage_date TEXT, 
        dowry_gold INTEGER DEFAULT 0, dowry_gem INTEGER DEFAULT 0, 
        love_level INTEGER DEFAULT 50, last_relation TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS children (
        id INTEGER PRIMARY KEY AUTOINCREMENT, father_id INTEGER, mother_id INTEGER, 
        name TEXT, gender TEXT, birth_date TEXT, talent TEXT, custody TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS buildings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, building_id TEXT, 
        level INTEGER DEFAULT 1, last_collect TEXT, UNIQUE(user_id, building_id)
    )''')

    # ستون‌های جدید
    add_column_if_not_exists(c, "players", "iron", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "horse", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "science", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "population", "INTEGER DEFAULT 100")
    add_column_if_not_exists(c, "players", "last_hourly_income", "TEXT")

    conn.commit()
    conn.close()

# ============================================================
# بخش ۴: توابع کمکی اصلی (درآمد، بازیکن، ساختمون)
# ============================================================
def calculate_hourly_income(level):
    multiplier = LEVEL_MULTIPLIER ** (level - 1)
    return {
        "gold": int(HOURLY_BASE_GOLD * multiplier), "wood": int(HOURLY_BASE_NORMAL * multiplier),
        "stone": int(HOURLY_BASE_NORMAL * multiplier), "food": int(HOURLY_BASE_NORMAL * multiplier),
        "gem": int(HOURLY_BASE_NORMAL * multiplier), "silk": int(HOURLY_BASE_NORMAL * multiplier),
        "iron": int(HOURLY_BASE_NORMAL * multiplier), "horse": int(HOURLY_BASE_NORMAL * multiplier),
        "science": int(HOURLY_BASE_NORMAL * multiplier), "population": int(HOURLY_BASE_NORMAL * multiplier),
    }

def get_player(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM players WHERE user_id=?", (user_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return None
    
    player = dict(row)
    last_income = player.get("last_hourly_income")
    
    if last_income:
        try:
            last = datetime.fromisoformat(last_income)
            hours_passed = int((datetime.now() - last).total_seconds() // 3600)
            if hours_passed >= 1:
                income = calculate_hourly_income(player["level"])
                for res, amount in income.items():
                    total = amount * hours_passed
                    c.execute(f"UPDATE players SET {res} = {res} + ? WHERE user_id=?", (total, user_id))
                    player[res] = player.get(res, 0) + total
                
                new_time = last + timedelta(hours=hours_passed)
                c.execute("UPDATE players SET last_hourly_income=? WHERE user_id=?", (new_time.isoformat(), user_id))
                player["last_hourly_income"] = new_time.isoformat()
                conn.commit()
        except Exception:
            pass
            
    conn.close()
    return player

def save_player(player):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO players 
        (user_id,username,name,gender,realm,level,xp,gold,wood,stone,food,gem,silk,
         castle_level,last_collect,last_relation,divorce_date,created_at,
         iron,horse,science,population,last_hourly_income)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (player["user_id"], player.get("username"), player.get("name"), player.get("gender"),
         player.get("realm"), player["level"], player["xp"], player["gold"], player["wood"],
         player["stone"], player["food"], player["gem"], player["silk"], player["castle_level"],
         player.get("last_collect"), player.get("last_relation"), player.get("divorce_date"),
         player.get("created_at"), player.get("iron", 0), player.get("horse", 0),
         player.get("science", 0), player.get("population", 100), player.get("last_hourly_income")))
    conn.commit()
    conn.close()

def format_resources(player):
    return (f"🪙 {player['gold']:,}   🪵 {player['wood']:,}   🪨 {player['stone']:,}\n"
            f"🍖 {player['food']:,}   💎 {player['gem']:,}   🧵 {player['silk']:,}\n"
            f"⛏️ {player.get('iron', 0):,}   🐎 {player.get('horse', 0):,}   📚 {player.get('science', 0):,}")

# ---------- ساختمون‌ها ----------
def get_user_buildings(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM buildings WHERE user_id=?", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_current_accumulation(bldg_data):
    bldg_info = BUILDINGS.get(bldg_data["building_id"])
    if not bldg_info: return {}
    try:
        last = datetime.fromisoformat(bldg_data["last_collect"])
    except Exception:
        last = datetime.now()
    elapsed_hours = min((datetime.now() - last).total_seconds() / 3600, MAX_ACCUMULATION_HOURS)
    accumulated = {}
    for res, base in bldg_info["base_production"].items():
        amount = int(base * bldg_data["level"] * elapsed_hours)
        if amount > 0:
            accumulated[res] = amount
    return accumulated

def buy_building(user_id, building_id):
    if building_id not in BUILDINGS: return False, "نامعتبر"
    player = get_player(user_id)
    if not player: return False, "اول /start بزن"
    if any(b["building_id"] == building_id for b in get_user_buildings(user_id)): return False, "داری"
    cost = BUILDINGS[building_id]["upgrade_cost"].get("gold", 0)
    if player["gold"] < cost: return False, "❌ طلا کافی نداری"
    
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE players SET gold = gold - ? WHERE user_id=?", (cost, user_id))
    conn.execute("INSERT INTO buildings (user_id, building_id, level, last_collect) VALUES (?, ?, 1, ?)", 
                 (user_id, building_id, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return True, f"✅ {BUILDINGS[building_id]['name']} ساخته شد!"

def upgrade_building(user_id, building_id):
    if building_id not in BUILDINGS: return False, "نامعتبر"
    bldg = BUILDINGS[building_id]
    player = get_player(user_id)
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level FROM buildings WHERE user_id=? AND building_id=?", (user_id, building_id))
    row = c.fetchone()
    if not row: 
        conn.close()
        return False, "نداری"
    
    lvl = row[0]
    if lvl >= bldg["max_level"]: 
        conn.close()
        return False, "حداکثر سطح"
    
    cost = int(bldg["upgrade_cost"].get("gold", 0) * (bldg["cost_multiplier"] ** lvl))
    if player["gold"] < cost: 
        conn.close()
        return False, f"❌ {cost:,} طلا نیاز است"
    
    conn.execute("UPDATE players SET gold = gold - ? WHERE user_id=?", (cost, user_id))
    conn.execute("UPDATE buildings SET level = level + 1 WHERE user_id=? AND building_id=?", (user_id, building_id))
    conn.commit()
    conn.close()
    return True, f"✅ به سطح {lvl+1} رسید!"

def collect_building(user_id, building_id):
    if building_id not in BUILDINGS: return None, "نامعتبر"
    bldg = BUILDINGS[building_id]
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level, last_collect FROM buildings WHERE user_id=? AND building_id=?", (user_id, building_id))
    row = c.fetchone()
    if not row: 
        conn.close()
        return None, "نداری"
    
    level, last_collect = row
    try: elapsed = min((datetime.now() - datetime.fromisoformat(last_collect)).total_seconds() / 3600, MAX_ACCUMULATION_HOURS)
    except: elapsed = 0
        
    if elapsed < 0.1: 
        conn.close()
        return None, "صبر کن"
        
    prod = {res: int(base * level * elapsed) for res, base in bldg["base_production"].items() if int(base * level * elapsed) > 0}
    if not prod: 
        conn.close()
        return None, "خالی"
        
    for r, a in prod.items(): conn.execute(f"UPDATE players SET {r} = {r} + ? WHERE user_id=?", (a, user_id))
    conn.execute("UPDATE buildings SET last_collect=? WHERE user_id=? AND building_id=?", (datetime.now().isoformat(), user_id, building_id))
    conn.commit()
    conn.close()
    return prod, None

# ---------- ازدواج ----------
def get_marriage(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT * FROM marriages WHERE (husband_id=? OR wife_id=?) AND status IN ("married", "widow") ORDER BY id DESC LIMIT 1''', (user_id, user_id))
    row = c.fetchone()
    conn.close()
    return row

def get_spouse_id(user_id):
    m = get_marriage(user_id)
    return None if not m else (m[1] if m[1] != user_id else m[2])

# ============================================================
# بخش ۵: کیبوردها
# ============================================================
def main_inline_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🏰 قلعه من", callback_data="menu_castle"),
        types.InlineKeyboardButton("💰 منابع", callback_data="menu_economy"),
        types.InlineKeyboardButton("💍 ازدواج", callback_data="menu_marriage"),
        types.InlineKeyboardButton("📊 وضعیت من", callback_data="menu_status"),
        types.InlineKeyboardButton("🔬 فناوری", callback_data="menu_tech"),
        types.InlineKeyboardButton("⚔️ ارتش من", callback_data="menu_army"),
    )
    return kb

def glassy_inline(*buttons):
    kb = types.InlineKeyboardMarkup()
    row = []
    for text, callback in buttons:
        row.append(types.InlineKeyboardButton(text, callback_data=callback))
        if len(row) == 2:
            kb.row(*row)
            row = []
    if row: kb.row(*row)
    return kb

# ============================================================
# بخش ۶: توابع نمایش منوها
# ============================================================
def show_castle(chat_id, user_id, msg_id=None):
    player = get_player(user_id)
    text = f"<b>🏰 قلعه سلطنتی سطح {player['castle_level']}</b>\n\nفرمانروا: {player['name']}\nقلمرو: {REALMS.get(player['realm'], {}).get('name', '-')}\n\n{format_resources(player)}"
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_back"))
    if msg_id:
        try: bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except: pass
    else: bot.send_message(chat_id, text, reply_markup=kb)

def show_economy(chat_id, user_id, msg_id=None):
    player = get_player(user_id)
    text = (f"<b>💰 منابع و اقتصاد</b>\n\n"
            f"🏰 سطح قلعه: {player['castle_level']}\n"
            f"⭐ سطح بازیکن: {player['level']}\n\n"
            f"{format_resources(player)}\n\n"
            f"<b>📈 درآمد ساعتی پایه:</b>\n"
            f"🪙 +10,000 طلا\n"
            f"📦 +50,000 بقیه منابع (با هر لول ۱.۵ برابر میشه)")
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("🏗️ ورود به بخش ساخت و ساز", callback_data="menu_build"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
    
    if msg_id:
        try: bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except: pass
    else: 
        bot.send_message(chat_id, text, reply_markup=kb)

def show_status(chat_id, user_id, msg_id=None):
    player = get_player(user_id)
    text = f"<b>📊 وضعیت فرمانروا {player['name']}</b>\n\n⭐ سطح: {player['level']}\n🏰 قلعه: سطح {player['castle_level']}\n\n{format_resources(player)}"
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_back"))
    if msg_id:
        try: bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except: pass
    else: bot.send_message(chat_id, text, reply_markup=kb)

def show_marriage(chat_id, user_id):
    player = get_player(user_id)
    if not player: return
    m = get_marriage(user_id)
    text = "<b>💍 سیستم ازدواج سلطنتی</b>\n\n"
    
    if m and m[3] == "married":
        spouse = get_player(get_spouse_id(user_id))
        text += f"وضعیت: <b>متأهل</b>\nهمسر: <b>{spouse['name']}</b>\nمیزان علاقه: {m[8]}/100\n"
        kb = glassy_inline(("❤️ رابطه", "relation_menu"), ("💔 طلاق", "divorce_menu"))
    elif m and m[3] == "widow":
        text += "وضعیت: <b>بیوه</b>\n(۷ روز بدون رابطه)\n"
        kb = glassy_inline(("💌 ازدواج مجدد", "propose_info"),)
    else:
        text += "وضعیت: <b>مجرد</b>\n\nبرای پیشنهاد، روی پیام طرف <b>ریپلای</b> کن و بنویس <code>ازدواج</code>"
        kb = glassy_inline(("📜 قوانین", "marriage_rules"),)
    
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
    bot.send_message(chat_id, text, reply_markup=kb)

def send_build_menu(chat_id, user_id, edit_message_id=None):
    player = get_player(user_id)
    if not player: return
    buildings = get_user_buildings(user_id)
    owned_ids = {b["building_id"] for b in buildings}
    
    text = f"<b>🏗️ ساخت‌وساز</b>\n\n🪙 موجودی طلا: {player['gold']:,}\n\n"
    kb = types.InlineKeyboardMarkup(row_width=1)
    
    if buildings:
        text += "<b>ساختمون‌های شما (آماده برداشت):</b>\n"
        for b in buildings:
            bldg = BUILDINGS.get(b["building_id"])
            if bldg:
                acc = get_current_accumulation(b)
                acc_str = "، ".join(f"{amt:,} {res}" for res, amt in acc.items()) if acc else "خالی"
                text += f"• {bldg['name']} — سطح {b['level']} (📦 {acc_str})\n"
                kb.add(types.InlineKeyboardButton(f"⚙️ مدیریت {bldg['name']}", callback_data=f"bldg_manage_{b['building_id']}"))
        text += "\n"
            
    available = [bid for bid in BUILDINGS if bid not in owned_ids]
    if available:
        text += "<b>خرید ساختمون جدید:</b>\n"
        for bid in available:
            bldg = BUILDINGS[bid]
            kb.add(types.InlineKeyboardButton(f"🏗 {bldg['name']} ({bldg['upgrade_cost']['gold']:,} طلا)", callback_data=f"bldg_buy_{bid}"))
            
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منابع", callback_data="menu_economy"))
    if edit_message_id:
        try: bot.edit_message_text(text, chat_id, edit_message_id, reply_markup=kb)
        except: pass
    else: bot.send_message(chat_id, text, reply_markup=kb)

def show_building_details(chat_id, message_id, user_id, building_id):
    if building_id not in BUILDINGS: return
    bldg = BUILDINGS[building_id]
    my_bldg = next((b for b in get_user_buildings(user_id) if b["building_id"] == building_id), None)
    if not my_bldg: return

    level = my_bldg["level"]
    cost_gold = int(bldg["upgrade_cost"].get("gold", 0) * (bldg["cost_multiplier"] ** level)) if level < bldg["max_level"] else 0
    upgrade_text = f"\n💰 هزینه ارتقا به سطح {level+1}: {cost_gold:,} طلا" if level < bldg["max_level"] else "\n✨ حداکثر سطح"

    acc = get_current_accumulation(my_bldg)
    acc_str = "، ".join(f"{amt:,} {res}" for res, amt in acc.items()) if acc else "خالی"

    text = f"<b>{bldg['name']} — سطح {level}/{bldg['max_level']}</b>\n\n📦 موجودی آماده برداشت: <b>{acc_str}</b>{upgrade_text}"
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    collect_btn_text = f"💰 برداشت ({acc_str})" if acc else "💰 برداشت (خالی)"
    kb.add(types.InlineKeyboardButton(collect_btn_text, callback_data=f"bldg_collect_{building_id}"))
    
    if level < bldg["max_level"]: 
        kb.add(types.InlineKeyboardButton(f"⬆️ ارتقا به سطح {level+1}", callback_data=f"bldg_upgrade_{building_id}"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به ساخت‌وساز", callback_data="menu_build"))
    
    bot.edit_message_text(text, chat_id, message_id, reply_markup=kb)

# ============================================================
# بخش ۷: هندلرهای Start و ثبت‌نام
# ============================================================
@bot.message_handler(commands=['start', 'menu'])
def start_handler(message):
    user_id = message.from_user.id
    player = get_player(user_id)
    if not player:
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(
            types.InlineKeyboardButton("👨 مرد", callback_data="gender_male"), 
            types.InlineKeyboardButton("👩 زن", callback_data="gender_female")
        )
        bot.send_message(message.chat.id, "سلام فرمانروای جوان 👑\n\nبه بازی <b>شاهان پارس</b> خوش آمدی!\nابتدا جنسیت خود را انتخاب کن:", reply_markup=kb)
    else:
        bot.send_message(message.chat.id, f"دوباره خوش اومدی <b>{player['name']}</b>!\nقلمرو: <b>{REALMS.get(player['realm'], {}).get('name', 'نامشخص')}</b>\n\n{format_resources(player)}", reply_markup=main_inline_menu())


@bot.callback_query_handler(func=lambda c: c.data.startswith("gender_"))
def set_gender(call):
    gender = "male" if call.data == "gender_male" else "female"
    kb = types.InlineKeyboardMarkup(row_width=1)
    for rid, data in REALMS.items(): 
        kb.add(types.InlineKeyboardButton(f"🏞 {data['name']} — {data['desc']}", callback_data=f"realm_{rid}_{gender}"))
    bot.edit_message_text("حالا قلمرو خود را انتخاب کن:", call.message.chat.id, call.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data.startswith("realm_"))
def choose_realm(call):
    parts = call.data.split("_")
    realm, gender, user_id = parts[1], parts[2], call.from_user.id
    name = call.from_user.first_name or "فرمانروا"
    
    player = {
        "user_id": user_id, "username": call.from_user.username, "name": name, 
        "gender": gender, "realm": realm, "level": 1, "xp": 0, 
        "gold": 800, "wood": 600, "stone": 500, "food": 1000, "gem": 30, "silk": 10, 
        "iron": 0, "horse": 0, "science": 0, "population": 100, 
        "castle_level": 1, "last_collect": datetime.now().isoformat(), 
        "last_relation": None, "divorce_date": None, "created_at": datetime.now().isoformat(), 
        "last_hourly_income": datetime.now().isoformat()
    }
    save_player(player)
    
    bot.edit_message_text(f"✅ ثبت‌نام کامل شد!\nجنسیت: {'مرد' if gender == 'male' else 'زن'}\nقلمرو: <b>{REALMS[realm]['name']}</b>", call.message.chat.id, call.message.message_id)
    bot.send_message(call.message.chat.id, "منوی اصلی آماده است:", reply_markup=main_inline_menu())


# ============================================================
# بخش ۸: کالبک‌های منوی اصلی
# ============================================================
@bot.callback_query_handler(func=lambda c: c.data.startswith("menu_"))
def cb_main_menu(call):
    action = call.data.replace("menu_", "")
    if action == "castle": 
        show_castle(call.message.chat.id, call.from_user.id, call.message.message_id)
    elif action == "economy": 
        show_economy(call.message.chat.id, call.from_user.id, call.message.message_id)
    elif action == "build": 
        send_build_menu(call.message.chat.id, call.from_user.id, call.message.message_id)
    elif action == "status": 
        show_status(call.message.chat.id, call.from_user.id, call.message.message_id)
    elif action == "marriage":
        try: bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
        show_marriage(call.message.chat.id, call.from_user.id)
    elif action == "back":
        bot.edit_message_text("🏰 <b>منوی اصلی شاهان پارس</b>\n\nیک گزینه را انتخاب کنید:", call.message.chat.id, call.message.message_id, reply_markup=main_inline_menu())
    else:
        bot.answer_callback_query(call.id, "⏳ به زودی...")


# ============================================================
# بخش ۹: کالبک‌های ساختمون‌ها
# ============================================================
@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_buy_"))
def cb_buy(call):
    success, msg = buy_building(call.from_user.id, call.data.replace("bldg_buy_", ""))
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success: 
        send_build_menu(call.message.chat.id, call.from_user.id, call.message.message_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_manage_"))
def cb_manage(call):
    show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_manage_", ""))


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_upgrade_"))
def cb_upgrade(call):
    success, msg = upgrade_building(call.from_user.id, call.data.replace("bldg_upgrade_", ""))
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success: 
        show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_upgrade_", ""))


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_collect_"))
def cb_collect(call):
    prod, err = collect_building(call.from_user.id, call.data.replace("bldg_collect_", ""))
    if err: 
        bot.answer_callback_query(call.id, err, show_alert=True)
    else:
        icons = {"food": "🍖", "wood": "🪵", "stone": "🪨", "iron": "⛏️", "gold": "🪙"}
        parts = [f"{icons.get(r, r)} +{amt:,} {r}" for r, amt in prod.items()]
        bot.answer_callback_query(call.id, "✅ برداشت شد")
        bot.send_message(call.message.chat.id, "💰 <b>برداشت موفق!</b>\n\n" + "\n".join(parts))
        show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_collect_", ""))


# ============================================================
# بخش ۱۰: کالبک‌های ازدواج و پیشنهاد
# ============================================================
@bot.message_handler(func=lambda m: m.reply_to_message and m.text and m.text.strip() in ["ازدواج", "💍 ازدواج"])
def propose_by_reply(message):
    user_id, target_id = message.from_user.id, message.reply_to_message.from_user.id
    if user_id == target_id: 
        return bot.reply_to(message, "نمی‌تونی به خودت پیشنهاد بدی!")
    if get_marriage(user_id) or get_marriage(target_id): 
        return bot.reply_to(message, "یکی از طرفین متأهل است.")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level) VALUES (?, ?, 'pending', ?, 40)", (user_id, target_id, datetime.now().isoformat()))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(message, "✅ پیشنهاد ارسال شد.")
    
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}")
    )
    try: 
        bot.send_message(target_id, "💍 <b>پیشنهاد ازدواج جدید</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: 
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_"))
def cb_propose(call):
    action = "accept" if "accept" in call.data else "reject"
    m_id = int(call.data.split("_")[-1])
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT status FROM marriages WHERE id=?", (m_id,))
    row = c.fetchone()
    
    if not row or row[0] != 'pending': 
        conn.close()
        return bot.answer_callback_query(call.id, "نامعتبر", show_alert=True)
    
    if action == "accept":
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
    else:
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
    
    conn.commit()
    conn.close()


# ============================================================
# بخش ۱۰: هندلر پیشنهاد و کالبک‌های ازدواج
# ============================================================
@bot.message_handler(func=lambda m: m.reply_to_message and m.text and m.text.strip() in ["ازدواج", "💍 ازدواج"])
def propose_by_reply(message):
    user_id, target_id = message.from_user.id, message.reply_to_message.from_user.id
    if user_id == target_id: 
        return bot.reply_to(message, "نمی‌تونی به خودت پیشنهاد بدی!")
    if get_marriage(user_id) or get_marriage(target_id): 
        return bot.reply_to(message, "یکی از طرفین متأهل است.")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level) VALUES (?, ?, 'pending', ?, 40)", (user_id, target_id, datetime.now().isoformat()))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(message, "✅ پیشنهاد ارسال شد.")
    
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}")
    )
    try: 
        bot.send_message(target_id, "💍 <b>پیشنهاد ازدواج جدید</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: 
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_"))
def cb_propose(call):
    action = "accept" if "accept" in call.data else "reject"
    m_id = int(call.data.split("_")[-1])
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT status FROM marriages WHERE id=?", (m_id,))
    row = c.fetchone()
    
    if not row or row[0] != 'pending': 
        conn.close()
        return bot.answer_callback_query(call.id, "نامعتبر", show_alert=True)
    
    if action == "accept":
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
    else:
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
    
    conn.commit()
    conn.close()


@bot.callback_query_handler(func=lambda c: c.data == "relation_menu")
def relation_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("❤️ رابطه با پیشگیری (فقط +علاقه)", callback_data="relation_safe"),
        types.InlineKeyboardButton("💕 رابطه بدون پیشگیری (شانس فرزند)", callback_data="relation_risk"),
        types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage")
    )
    bot.edit_message_text("نوع رابطه را انتخاب کنید:", call.message.chat.id, call.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data in ["relation_safe", "relation_risk"])
def do_relation(call):
    user_id = call.from_user.id
    spouse_id = get_spouse_id(user_id)
    if not spouse_id:
        return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    m = get_marriage(user_id)
    love = m[8] or 50
    new_love = min(100, love + random.randint(4, 9))

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE marriages SET love_level=?, last_relation=? WHERE id=?", (new_love, datetime.now().isoformat(), m[0]))
    c.execute("UPDATE players SET last_relation=? WHERE user_id=?", (datetime.now().isoformat(), user_id))
    c.execute("UPDATE players SET last_relation=? WHERE user_id=?", (datetime.now().isoformat(), spouse_id))

    text = f"❤️ رابطه انجام شد!\nعلاقه: {love} → <b>{new_love}</b>"

    # شانس بچه‌دار شدن
    if call.data == "relation_risk" and new_love >= 55 and random.random() < 0.28:
        gender = random.choice(["پسر", "دختر"])
        talent = random.choice(["نظامی", "اقتصادی", "دیپلماتیک", "علمی", "شجاع"])
        father_id = m[1]
        mother_id = m[2]
        c.execute('''INSERT INTO children (father_id, mother_id, name, gender, birth_date, talent, custody) VALUES (?, ?, ?, ?, ?, ?, 'father')''',
                  (father_id, mother_id, f"فرزند {gender}", gender, datetime.now().isoformat(), talent))
        text += f"\n\n🎉 <b>فرزند جدید متولد شد!</b>\nجنسیت: {gender}\nاستعداد: {talent}\n(حضانت فعلاً با پدر است)"

    conn.commit()
    conn.close()

    bot.answer_callback_query(call.id, "رابطه ثبت شد")
    bot.send_message(call.message.chat.id, text)

    if random.random() < 0.3:
        events = ["همسرت امروز خیلی مهربان بود.", "یک بحث کوچک پیش آمد...", "شبی به یادماندنی داشتید."]
        bot.send_message(call.message.chat.id, f"🎲 {random.choice(events)}")


@bot.callback_query_handler(func=lambda c: c.data == "divorce_menu")
def divorce_menu(call):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("بله، طلاق می‌خواهم", callback_data="confirm_divorce"),
        types.InlineKeyboardButton("انصراف", callback_data="menu_marriage")
    )
    bot.send_message(call.message.chat.id, "⚠️ آیا مطمئن هستید؟\nبعد از طلاق، ۱ روز نمی‌توانید دوباره ازدواج کنید.", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data == "confirm_divorce")
def confirm_divorce(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m: return

    spouse_id = get_spouse_id(user_id)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE marriages SET status='divorced' WHERE id=?", (m[0],))
    c.execute("UPDATE players SET divorce_date=? WHERE user_id=?", (datetime.now().isoformat(), user_id))
    if spouse_id:
        c.execute("UPDATE players SET divorce_date=? WHERE user_id=?", (datetime.now().isoformat(), spouse_id))
    conn.commit()
    conn.close()

    bot.edit_message_text("💔 طلاق ثبت شد. زمان عده: ۱ روز", call.message.chat.id, call.message.message_id)


@bot.callback_query_handler(func=lambda c: c.data == "joint_command")
def joint_command(call):
    user_id = call.from_user.id
    spouse_id = get_spouse_id(user_id)
    if not spouse_id:
        return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ تأیید حمله مشترک", callback_data=f"joint_accept_{user_id}"))
    bot.send_message(call.message.chat.id, "درخواست فرمان مشترک ارسال شد. منتظر تأیید همسر بمانید.")
    try:
        bot.send_message(spouse_id, "⚔️ همسر شما درخواست <b>فرمان مشترک</b> کرده است.\nبا تأیید شما، نیروها ترکیب می‌شوند.", reply_markup=kb)
    except: pass


# ============================================================
# بخش ۱۱: سایر کالبک‌ها، قوانین و دیسپچر
# ============================================================
@bot.callback_query_handler(func=lambda c: True)
def other_callbacks(call):
    if call.data == "cancel":
        try: bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
    elif call.data == "marriage_rules":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "<b>📜 قوانین ازدواج</b>\n\n• پیشنهاد ازدواج با ریپلای کردن و نوشتن کلمه «ازدواج»\n• بعد از طلاق فقط ۱ روز عده وجود دارد\n• اگر ۷ روز رابطه نداشته باشید، وضعیت بیوه می‌شوید\n• همسر دوم فقط با تحقیق «حرم‌سرای سلطنتی» و برای مردان")
    else:
        bot.answer_callback_query(call.id, "⏳ این بخش به زودی...")


COMMAND_ROUTES = {
    "start": start_handler, 
    "menu": start_handler,
    "economy": lambda m: show_economy(m.chat.id, m.from_user.id),
    "castle": lambda m: show_castle(m.chat.id, m.from_user.id),
    "status": lambda m: show_status(m.chat.id, m.from_user.id),
    "build": lambda m: send_build_menu(m.chat.id, m.from_user.id),
    "marriage": lambda m: show_marriage(m.chat.id, m.from_user.id)
}

PERSIAN_ALIASES = {
    "استارت": "start", "شروع": "start", "منو": "menu", "منابع": "economy", 
    "اقتصاد": "economy", "قلعه": "castle", "قلعه من": "castle", "ازدواج": "marriage", 
    "وضعیت": "status", "وضعیت من": "status", "ساخت": "build", "ساخت و ساز": "build"
}

@bot.message_handler(func=lambda m: m.text and not m.reply_to_message)
def dispatcher(message):
    text = message.text.strip()
    key = text[1:].split("@")[0].split(" ")[0].lower() if text.startswith("/") else PERSIAN_ALIASES.get(text)
    
    if key in COMMAND_ROUTES:
        COMMAND_ROUTES[key](message)


# ============================================================
# بخش ۱۲: اجرای نهایی
# ============================================================
if __name__ == "__main__":
    init_db()
    threading.Thread(target=run_flask, daemon=True).start()
    print("🤖 Bot is running...")
    bot.infinity_polling()


# ============================================================
# بخش ۱۲: اجرای نهایی (باید همیشه آخرین بخش فایل باشد)
# ============================================================
if __name__ == "__main__":
    init_db()
    threading.Thread(target=run_flask, daemon=True).start()
    print("🤖 Bot is running...")
    bot.infinity_polling()
