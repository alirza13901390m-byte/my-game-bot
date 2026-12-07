# ============================================================
# bot.py — شاهان پارس (نسخه یکپارچه + ازدواج + ساختمون‌ها)
# ============================================================
# ساختار فایل:
#   ۱) ایمپورت‌ها و کتابخانه‌ها
#   ۲) Flask Keep-Alive
#   ۳) تنظیمات و توکن
#   ۴) داده‌های بازی (قلمروها + فناوری + ساختمون‌ها)
#   ۵) دیتابیس (ساخت و اتصال)
#   ۶) توابع کمکی بازیکن
#   ۷) توابع کمکی ازدواج
#   ۷.۵) توابع ساختمون و منابع
#   ۸) کیبوردها (Reply و Inline)
#   ۹) دیکشنری دستورات فارسی + مسیریابی
#  ۱۰) هندلر /start و ثبت‌نام
#  ۱۱) هندلر پیشنهاد ازدواج (با ریپلای)
#  ۱۲) توابع اصلی بخش‌ها
#  ۱۳) هندلرهای Callback
#  ۱۴) دیسپچر مرکزی دستورات
#  ۱۵) راه‌اندازی نهایی
# ============================================================


# ============================================================
# بخش ۱: ایمپورت‌ها و کتابخانه‌ها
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
# بخش ۲: Flask Keep-Alive
# ============================================================
app = Flask(__name__)


@app.route('/')
def home():
    return "شاهان پارس زنده است 🏰"


def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


# ============================================================
# بخش ۳: تنظیمات و توکن
# ============================================================
TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

DB_PATH = "shahan_pars.db"


# ============================================================
# بخش ۴: داده‌های بازی
# ============================================================
BUILDINGS = {
    "gold_mine": {
        "name": "🪙 معدن طلا",
        "desc": "تولید طلا",
        "max_level": 10,
        "base_production": {"gold": 100},
        "upgrade_cost": {"gold": 100000},
        "cost_multiplier": 1.75,
    },
    "farm": {
        "name": "🌾 مزرعه",
        "desc": "تولید غذا",
        "max_level": 10,
        "base_production": {"food": 50},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
    "lumberjack": {
        "name": "🪵 چوب‌بری",
        "desc": "تولید چوب",
        "max_level": 10,
        "base_production": {"wood": 30},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
    "quarry": {
        "name": "⛏️ معدن سنگ",
        "desc": "تولید سنگ",
        "max_level": 10,
        "base_production": {"stone": 25},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
    "iron_mine": {
        "name": "⚒️ معدن آهن",
        "desc": "تولید آهن",
        "max_level": 10,
        "base_production": {"iron": 10},
        "upgrade_cost": {"gold": 75000},
        "cost_multiplier": 1.75,
    },
}

# ---------------------- داده‌های ساختمون‌ها ----------------------
MAX_ACCUMULATION_HOURS = 8  # حداکثر ۸ ساعت تولید انبار می‌شه

BUILDINGS = {
    "gold_mine": {
        "name": "⛏️ معدن طلا",
        "desc": "تولید طلا",
        "max_level": 10,
        "base_production": {"gold": 2000},
        "upgrade_cost": {"gold": 3000, "wood": 1500, "stone": 1000},
        "cost_multiplier": 1.5,
    },
    "farm": {
        "name": "🌾 مزرعه",
        "desc": "تولید غذا",
        "max_level": 10,
        "base_production": {"food": 40000},
        "upgrade_cost": {"gold": 2500, "wood": 1200, "stone": 800},
        "cost_multiplier": 1.5,
    },
    "lumberjack": {
        "name": "🪵 کارگاه چوب‌بری",
        "desc": "تولید چوب",
        "max_level": 10,
        "base_production": {"wood": 80000},
        "upgrade_cost": {"gold": 2800, "stone": 1400},
        "cost_multiplier": 1.5,
    },
    "iron_mine": {
        "name": "⚒️ معدن آهن",
        "desc": "تولید آهن",
        "max_level": 10,
        "base_production": {"iron": 25000},
        "upgrade_cost": {"gold": 4000, "stone": 2000, "wood": 1500},
        "cost_multiplier": 1.5,
    },
    "quarry": {
        "name": "⛏️ معدن سنگ",
        "desc": "تولید سنگ",
        "max_level": 10,
        "base_production": {"stone": 15000},
        "upgrade_cost": {"gold": 2200, "wood": 1100},
        "cost_multiplier": 1.5,
    },
}


# ============================================================
# بخش ۵: دیتابیس
# ============================================================
# ---------------------- تابع کمکی ALTER TABLE ----------------------
def add_column_if_not_exists(cursor, table, column, definition):
    """اگه ستون وجود نداشته باشه، اضافه‌ش می‌کنه (بدون خطا)"""
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    if column not in columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS players (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        name TEXT,
        gender TEXT,
        realm TEXT,
        level INTEGER DEFAULT 1,
        xp INTEGER DEFAULT 0,
        gold INTEGER DEFAULT 800,
        wood INTEGER DEFAULT 600,
        stone INTEGER DEFAULT 500,
        food INTEGER DEFAULT 1000,
        gem INTEGER DEFAULT 30,
        silk INTEGER DEFAULT 10,
        castle_level INTEGER DEFAULT 1,
        last_collect TEXT,
        last_relation TEXT,
        divorce_date TEXT,
        created_at TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS marriages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        husband_id INTEGER,
        wife_id INTEGER,
        status TEXT DEFAULT 'pending',
        proposal_date TEXT,
        marriage_date TEXT,
        dowry_gold INTEGER DEFAULT 0,
        dowry_gem INTEGER DEFAULT 0,
        love_level INTEGER DEFAULT 50,
        last_relation TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS children (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        father_id INTEGER,
        mother_id INTEGER,
        name TEXT,
        gender TEXT,
        birth_date TEXT,
        talent TEXT,
        custody TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS tech (
        user_id INTEGER,
        tech_id TEXT,
        level INTEGER DEFAULT 0,
        PRIMARY KEY (user_id, tech_id)
    )''')

    # --- ستون‌های منابع جدید ---
    add_column_if_not_exists(c, "players", "iron",       "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "horse",      "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "science",    "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "population", "INTEGER DEFAULT 100")
    add_column_if_not_exists(c, "players", "last_hourly_income", "TEXT")

    # --- جدول ساختمون‌ها ---
    c.execute('''CREATE TABLE IF NOT EXISTS buildings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        building_id TEXT,
        level INTEGER DEFAULT 1,
        last_collect TEXT,
        UNIQUE(user_id, building_id)
    )''')

    conn.commit()
    conn.close()


# ============================================================
# بخش ۶: توابع کمکی بازیکن
# ============================================================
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

    # ---- اعمال درآمد ساعتی (اگه یه ساعت گذشته) ----
    last_income = player.get("last_hourly_income")
    if last_income:
        try:
            last = datetime.fromisoformat(last_income)
            elapsed_seconds = (datetime.now() - last).total_seconds()
            hours_passed = int(elapsed_seconds // 3600)

            if hours_passed >= 1:
                income = calculate_hourly_income(player["level"])
                for res, amount in income.items():
                    total = amount * hours_passed
                    c.execute(f"UPDATE players SET {res} = {res} + ? WHERE user_id=?",
                              (total, user_id))
                    player[res] = player.get(res, 0) + total

                new_time = last + timedelta(hours=hours_passed)
                c.execute("UPDATE players SET last_hourly_income=? WHERE user_id=?",
                          (new_time.isoformat(), user_id))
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
         player.get("created_at"),
         player.get("iron", 0), player.get("horse", 0),
         player.get("science", 0), player.get("population", 100),
         player.get("last_hourly_income")))
    conn.commit()
    conn.close()


def format_resources(player):
    return (f"🪙 {player['gold']:,}   🪵 {player['wood']:,}   🪨 {player['stone']:,}\n"
            f"🍖 {player['food']:,}   💎 {player['gem']:,}   🧵 {player['silk']:,}")


def format_new_resources(player):
    return (f"⛏️ آهن: {player.get('iron', 0):,}   "
            f"🐎 اسب: {player.get('horse', 0):,}\n"
            f"📚 علم: {player.get('science', 0):,}   "
            f"👥 جمعیت: {player.get('population', 100):,}")


# ============================================================
# تابع محاسبه درآمد ساعتی بر اساس سطح
# ============================================================
HOURLY_BASE_NORMAL = 50_000
HOURLY_BASE_GOLD = 10_000
LEVEL_MULTIPLIER = 1.5


def calculate_hourly_income(level):
    multiplier = LEVEL_MULTIPLIER ** (level - 1)
    return {
        "gold":       int(HOURLY_BASE_GOLD * multiplier),
        "wood":       int(HOURLY_BASE_NORMAL * multiplier),
        "stone":      int(HOURLY_BASE_NORMAL * multiplier),
        "food":       int(HOURLY_BASE_NORMAL * multiplier),
        "gem":        int(HOURLY_BASE_NORMAL * multiplier),
        "silk":       int(HOURLY_BASE_NORMAL * multiplier),
        "iron":       int(HOURLY_BASE_NORMAL * multiplier),
        "horse":      int(HOURLY_BASE_NORMAL * multiplier),
        "science":    int(HOURLY_BASE_NORMAL * multiplier),
        "population": int(HOURLY_BASE_NORMAL * multiplier),
    }


# ============================================================
# بخش ۷: توابع کمکی ازدواج
# ============================================================
def get_marriage(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT * FROM marriages 
                 WHERE (husband_id=? OR wife_id=?) AND status IN ("married", "widow")
                 ORDER BY id DESC LIMIT 1''', (user_id, user_id))
    row = c.fetchone()
    conn.close()
    return row


def get_spouse_id(user_id):
    m = get_marriage(user_id)
    if not m:
        return None
    return m[1] if m[1] != user_id else m[2]


def can_marry_again(user_id):
    p = get_player(user_id)
    if not p or not p.get("divorce_date"):
        return True
    try:
        divorce_time = datetime.fromisoformat(p["divorce_date"])
        return (datetime.now() - divorce_time).total_seconds() >= 86400
    except Exception:
        return True


def check_widowhood(user_id):
    m = get_marriage(user_id)
    if not m or m[3] != "married":
        return
    last_rel = m[9]
    if not last_rel:
        return
    try:
        last = datetime.fromisoformat(last_rel)
        if (datetime.now() - last).days >= 7:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE marriages SET status='widow' WHERE id=?", (m[0],))
            conn.commit()
            conn.close()
            try:
                bot.send_message(user_id, "💔 همسر شما به دلیل ۷ روز عدم رابطه، وضعیت بیوه پیدا کرد.")
            except Exception:
                pass
    except Exception:
        pass


def has_second_wife_tech(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level FROM tech WHERE user_id=? AND tech_id='second_wife'", (user_id,))
    row = c.fetchone()
    conn.close()
    return bool(row and row[0] >= 1)


# ============================================================
# بخش ۷.۵: توابع ساختمون و منابع
# ============================================================
def get_user_buildings(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM buildings WHERE user_id=?", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def buy_building(user_id, building_id):
    if building_id not in BUILDINGS:
        return False, "ساختمون نامعتبر"
    bldg = BUILDINGS[building_id]

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM buildings WHERE user_id=? AND building_id=?",
              (user_id, building_id))
    if c.fetchone():
        conn.close()
        return False, "این ساختمون رو قبلاً داری"

    player = get_player(user_id)
    if not player:
        conn.close()
        return False, "اول /start بزن"

    for res, amount in bldg["upgrade_cost"].items():
        if player.get(res, 0) < amount:
            conn.close()
            return False, f"❌ {res} کافی نداری"

    for res, amount in bldg["upgrade_cost"].items():
        c.execute(f"UPDATE players SET {res} = {res} - ? WHERE user_id=?",
                  (amount, user_id))

    c.execute('''INSERT INTO buildings (user_id, building_id, level, last_collect)
                 VALUES (?, ?, 1, ?)''',
              (user_id, building_id, datetime.now().isoformat()))

    conn.commit()
    conn.close()
    return True, f"✅ {bldg['name']} ساخته شد!"


def upgrade_building(user_id, building_id):
    if building_id not in BUILDINGS:
        return False, "ساختمون نامعتبر"
    bldg = BUILDINGS[building_id]

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level FROM buildings WHERE user_id=? AND building_id=?",
              (user_id, building_id))
    row = c.fetchone()
    if not row:
        conn.close()
        return False, "این ساختمون رو نداری"

    current_level = row[0]
    if current_level >= bldg["max_level"]:
        conn.close()
        return False, f"به حداکثر سطح ({bldg['max_level']}) رسیده"

    multiplier = bldg["cost_multiplier"] ** current_level
    cost = {res: int(amount * multiplier) for res, amount in bldg["upgrade_cost"].items()}

    player = get_player(user_id)
    for res, amount in cost.items():
        if player.get(res, 0) < amount:
            conn.close()
            return False, f"❌ {res} کافی نداری"

    for res, amount in cost.items():
        c.execute(f"UPDATE players SET {res} = {res} - ? WHERE user_id=?",
                  (amount, user_id))

    c.execute("UPDATE buildings SET level = level + 1 WHERE user_id=? AND building_id=?",
              (user_id, building_id))

    conn.commit()
    conn.close()
    return True, f"✅ {bldg['name']} به سطح {current_level + 1} رسید!"


def collect_building(user_id, building_id):
    if building_id not in BUILDINGS:
        return None, "ساختمون نامعتبر"
    bldg = BUILDINGS[building_id]

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level, last_collect FROM buildings WHERE user_id=? AND building_id=?",
              (user_id, building_id))
    row = c.fetchone()
    if not row:
        conn.close()
        return None, "این ساختمون رو نداری"

    level, last_collect = row
    now = datetime.now()

    try:
        last = datetime.fromisoformat(last_collect)
    except Exception:
        last = now

    elapsed_hours = (now - last).total_seconds() / 3600
    elapsed_hours = min(elapsed_hours, MAX_ACCUMULATION_HOURS)

    if elapsed_hours < 0.1:
        conn.close()
        return None, "هنوز چیزی برای برداشت نیست (حداقل ۶ دقیقه صبر کن)"

    # تولید با ضریب ۱.۵ برابر در هر لول
    multiplier = 1.5 ** (level - 1)
    production = {}
    for res, base in bldg["base_production"].items():
        amount = int(base * multiplier * elapsed_hours)
        if amount > 0:
            production[res] = amount

    if not production:
        conn.close()
        return None, "تولیدی نداشتی"

    for res, amount in production.items():
        c.execute(f"UPDATE players SET {res} = {res} + ? WHERE user_id=?",
                  (amount, user_id))

    c.execute("UPDATE buildings SET last_collect=? WHERE user_id=? AND building_id=?",
              (now.isoformat(), user_id, building_id))

    conn.commit()
    conn.close()
    return production, None


# ============================================================
# بخش ۸: کیبوردها
# ============================================================
def main_inline_menu():
    """منوی اصلی شیشه‌ای"""
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🏰 قلعه من", callback_data="menu_castle"),
        types.InlineKeyboardButton("💰 منابع", callback_data="menu_economy"),
        types.InlineKeyboardButton("💍 ازدواج", callback_data="menu_marriage"),
        types.InlineKeyboardButton("📊 وضعیت من", callback_data="menu_status"),
        types.InlineKeyboardButton("🔬 فناوری", callback_data="menu_tech"),
        types.InlineKeyboardButton("⚔️ ارتش من", callback_data="menu_army"),
        types.InlineKeyboardButton("👑 قهرمانان", callback_data="menu_hero"),
        types.InlineKeyboardButton("📜 مأموریت‌ها", callback_data="menu_quest"),
        types.InlineKeyboardButton("🛒 فروشگاه", callback_data="menu_shop"),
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
    if row:
        kb.row(*row)
    return kb


def set_bot_commands():
    commands = [
        types.BotCommand("start",    "شروع بازی"),
        types.BotCommand("castle",   "قلعه سلطنتی"),
        types.BotCommand("army",     "ارتش"),
        types.BotCommand("economy",  "اقتصاد"),
        types.BotCommand("build",    "ساخت‌وساز"),
        types.BotCommand("marriage", "ازدواج"),
        types.BotCommand("hero",     "قهرمانان"),
        types.BotCommand("quest",    "مأموریت‌ها"),
        types.BotCommand("tech",     "فناوری"),
        types.BotCommand("shop",     "فروشگاه"),
        types.BotCommand("status",   "وضعیت"),
        types.BotCommand("help",     "راهنما"),
    ]
    try:
        bot.set_my_commands(commands)
    except Exception as e:
        print(f"⚠️ set_my_commands خطا: {e}")


# ============================================================
# بخش ۹: دیکشنری دستورات فارسی + مسیریابی
# ============================================================
PERSIAN_ALIASES = {
    "استارت": "start",
    "شروع": "start",
    "قلعه": "castle",
    "قلعه من": "castle",
    "🏰 قلعه من": "castle",
    "ارتش": "army",
    "ارتش من": "army",
    "⚔️ ارتش من": "army",
    "اقتصاد": "economy",
    "💰 اقتصاد": "economy",
    "ساخت": "build",
    "ساخت‌وساز": "build",
    "🏗️ ساخت‌وساز": "build",
    "ازدواج": "marriage",
    "💍 ازدواج": "marriage",
    "قهرمان": "hero",
    "قهرمانان": "hero",
    "👑 قهرمانان": "hero",
    "مأموریت": "quest",
    "مأموریت‌ها": "quest",
    "📜 مأموریت‌ها": "quest",
    "فناوری": "tech",
    "🔬 فناوری": "tech",
    "فروشگاه": "shop",
    "🛒 فروشگاه": "shop",
    "وضعیت": "status",
    "وضعیت من": "status",
    "📊 وضعیت من": "status",
    "راهنما": "help",
}


def resolve_persian(text):
    if not text:
        return None
    t = text.strip()
    if t in PERSIAN_ALIASES:
        return PERSIAN_ALIASES[t]
    if t.startswith("/"):
        s = t[1:].strip()
        if s in PERSIAN_ALIASES:
            return PERSIAN_ALIASES[s]
    for k, v in PERSIAN_ALIASES.items():
        if k in t:
            return v
    return None


# ============================================================
# بخش ۱۰: هندلر /start و ثبت‌نام
# ============================================================
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    player = get_player(user_id)

    if not player:
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(
            types.InlineKeyboardButton("👨 مرد", callback_data="gender_male"),
            types.InlineKeyboardButton("👩 زن", callback_data="gender_female"),
        )
        bot.send_message(
            message.chat.id,
            "سلام فرمانروای جوان 👑\n\n"
            "به بازی <b>شاهان پارس</b> خوش آمدی!\n"
            "ابتدا جنسیت خود را انتخاب کن:",
            reply_markup=kb,
        )
    else:
        check_widowhood(user_id)
        bot.send_message(
            message.chat.id,
            f"دوباره خوش اومدی <b>{player['name']}</b>!\n"
            f"قلمرو: <b>{REALMS.get(player['realm'], {}).get('name', 'نامشخص')}</b>\n\n"
            f"{format_resources(player)}",
            reply_markup=main_reply_keyboard(),
        )


@bot.callback_query_handler(func=lambda c: c.data.startswith("gender_"))
def set_gender(call):
    gender = "male" if call.data == "gender_male" else "female"
    kb = types.InlineKeyboardMarkup(row_width=1)
    for rid, data in REALMS.items():
        kb.add(types.InlineKeyboardButton(
            f"🏞 {data['name']} — {data['desc']}",
            callback_data=f"realm_{rid}_{gender}",
        ))
    bot.edit_message_text(
        "حالا قلمرو خود را انتخاب کن:",
        call.message.chat.id, call.message.message_id, reply_markup=kb,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("realm_"))
def choose_realm(call):
    parts = call.data.split("_")
    realm = parts[1]
    gender = parts[2]
    user_id = call.from_user.id
    name = call.from_user.first_name or "فرمانروا"

    player = {
        "user_id": user_id,
        "username": call.from_user.username,
        "name": name,
        "gender": gender,
        "realm": realm,
        "level": 1,
        "xp": 0,
        "gold": 800, "wood": 600, "stone": 500, "food": 1000,
        "gem": 30, "silk": 10,
        "iron": 0, "horse": 0, "science": 0, "population": 100,
        "castle_level": 1,
        "last_collect": datetime.now().isoformat(),
        "last_relation": None,
        "divorce_date": None,
        "created_at": datetime.now().isoformat(),
        "last_hourly_income": datetime.now().isoformat(),
    }
    save_player(player)

    # دادن ساختمون‌های اولیه لول ۱
    starting_buildings = ["gold_mine", "farm", "lumberjack", "iron_mine"]
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.now().isoformat()
    for bid in starting_buildings:
        try:
            c.execute('''INSERT OR IGNORE INTO buildings (user_id, building_id, level, last_collect)
                         VALUES (?, ?, 1, ?)''', (user_id, bid, now))
        except Exception:
            pass
    conn.commit()
    conn.close()

    bot.edit_message_text(
        f"✅ ثبت‌نام کامل شد!\n"
        f"جنسیت: {'مرد' if gender == 'male' else 'زن'}\n"
        f"قلمرو: <b>{REALMS[realm]['name']}</b>",
        call.message.chat.id, call.message.message_id,
    )
    bot.send_message(call.message.chat.id, "منوی اصلی آماده است:", 
# تو تابع start:
bot.send_message(..., reply_markup=main_inline_menu())

# تو تابع choose_realm:
bot.send_message(call.message.chat.id, "منوی اصلی آماده است:", reply_markup=main_inline_menu())
# ============================================================
# بخش ۱۱: پیشنهاد ازدواج با ریپلای
# ============================================================
@bot.message_handler(func=lambda m: (
    m.reply_to_message and m.text and m.text.strip() in ["ازدواج", "💍 ازدواج"]
))
def propose_by_reply(message):
    user_id = message.from_user.id
    target_id = message.reply_to_message.from_user.id

    if user_id == target_id:
        return bot.reply_to(message, "نمی‌تونی به خودت پیشنهاد بدی!")

    if not can_marry_again(user_id):
        return bot.reply_to(message, "هنوز در زمان عده هستی (۱ روز بعد از طلاق).")

    if get_marriage(user_id):
        return bot.reply_to(message, "شما در حال حاضر متأهل هستید.")
    if get_marriage(target_id):
        return bot.reply_to(message, "طرف مقابل متأهل است.")

    # تعیین شوهر و زن بر اساس جنسیت
    proposer = get_player(user_id)
    target = get_player(target_id)
    if not proposer or not target:
        return bot.reply_to(message, "هر دو طرف باید ثبت‌نام کرده باشند.")

    if proposer["gender"] == "male":
        husband_id, wife_id = user_id, target_id
    else:
        husband_id, wife_id = target_id, user_id

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level)
                 VALUES (?, ?, 'pending', ?, 40)''',
              (husband_id, wife_id, datetime.now().isoformat()))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(message,
        f"✅ پیشنهاد ازدواج برای {message.reply_to_message.from_user.first_name} ارسال شد.")

    # ارسال پاکت پیشنهاد به طرف مقابل
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("✅ قبول می‌کنم", callback_data=f"propose_accept_{marriage_id}"),
        types.InlineKeyboardButton("❌ رد می‌کنم", callback_data=f"propose_reject_{marriage_id}"),
    )
    try:
        bot.send_message(
            target_id,
            "💍 <b>پیشنهاد ازدواج جدید</b>\n\n"
            f"<b>{message.from_user.first_name}</b> به شما پیشنهاد ازدواج داده است.\n\n"
            "آیا این پیشنهاد را می‌پذیرید؟",
            reply_markup=kb
        )
    except Exception:
        pass


# ============================================================
# بخش ۱۲: توابع اصلی بخش‌ها
# ============================================================
def not_ready(message):
    bot.reply_to(message, "⏳ این بخش به زودی فعال می‌شود.")


def help_handler(message):
    bot.reply_to(message,
        "<b>📖 راهنما</b>\n\n"
        "از منوی پایین یا دستورات زیر استفاده کن:\n"
        "• قلعه — وضعیت قلعه\n"
        "• وضعیت — آمار کامل\n"
        "• اقتصاد — منابع\n"
        "• ساخت‌وساز — ساختمون‌ها\n"
        "• ازدواج — سیستم ازدواج\n"
        "• فناوری — درخت فناوری\n\n"
        "برای پیشنهاد ازدواج، روی پیام طرف <b>ریپلای</b> کن و بنویس «ازدواج».")


def castle_handler(message):
    player = get_player(message.from_user.id)
    if not player:
        return bot.reply_to(message, "اول /start بزن.")
    text = (f"<b>🏰 قلعه سلطنتی سطح {player['castle_level']}</b>\n\n"
            f"فرمانروا: {player['name']}\n"
            f"جنسیت: {'مرد' if player['gender'] == 'male' else 'زن'}\n"
            f"قلمرو: {REALMS.get(player['realm'], {}).get('name', '-')}\n\n"
            f"{format_resources(player)}")
    bot.send_message(message.chat.id, text, reply_markup=main_reply_keyboard())


def status_handler(message):
    player = get_player(message.from_user.id)
    if not player:
        return bot.reply_to(message, "اول /start بزن.")
    text = (f"<b>📊 وضعیت فرمانروا {player['name']}</b>\n\n"
            f"🏞 قلمرو: {REALMS.get(player['realm'], {}).get('name', '-')}\n"
            f"⭐ سطح: {player['level']}\n"
            f"🏰 قلعه: سطح {player['castle_level']}\n\n"
            f"{format_resources(player)}\n\n"
            f"{format_new_resources(player)}")
    bot.send_message(message.chat.id, text, reply_markup=main_reply_keyboard())


def tech_handler(message):
    text = "<b>🔬 درخت فناوری</b>\n\n"
    for tid, t in TECH_TREE.items():
        text += f"• {t['name']}\n"
    text += "\n(سیستم ارتقا به زودی کامل می‌شود)"
    bot.send_message(message.chat.id, text, reply_markup=main_reply_keyboard())


def economy_handler(message):
    user_id = message.from_user.id
    player = get_player(user_id)
    if not player:
        return bot.reply_to(message, "اول /start بزن.")

    text = "<b>💰 منابع و اقتصاد</b>\n\n"
    text += "<b>منابع پایه:</b>\n"
    text += (f"🪙 طلا: {player['gold']:,}   🪵 چوب: {player['wood']:,}\n"
             f"🪨 سنگ: {player['stone']:,}   🍖 غذا: {player['food']:,}\n"
             f"💎 جواهر: {player['gem']:,}   🧵 ابریشم: {player['silk']:,}\n\n")
    text += "<b>منابع پیشرفته:</b>\n"
    text += format_new_resources(player)

    # دکمه شیشه‌ای برای ساخت و ساز
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🏗️ ورود به بخش ساخت و ساز", callback_data="menu_build"))

    bot.send_message(message.chat.id, text, reply_markup=kb)


def send_build_menu(chat_id, user_id, edit_message_id=None):
    player = get_player(user_id)
    if not player:
        bot.send_message(chat_id, "اول /start بزن.")
        return

    buildings = get_user_buildings(user_id)
    owned_ids = {b["building_id"] for b in buildings}

    text = "<b>🏗️ ساخت‌وساز</b>\n\n"
    text += f"🪙 {player['gold']:,}   🪵 {player['wood']:,}   🪨 {player['stone']:,}\n\n"

    kb = types.InlineKeyboardMarkup(row_width=1)

    if buildings:
        text += "<b>ساختمون‌های شما:</b>\n"
        for b in buildings:
            bldg = BUILDINGS.get(b["building_id"])
            if bldg:
                text += f"• {bldg['name']} — سطح {b['level']}\n"
                kb.add(types.InlineKeyboardButton(
                    f"⚙️ مدیریت {bldg['name']}",
                    callback_data=f"bldg_manage_{b['building_id']}"
                ))
        text += "\n"

    available = [bid for bid in BUILDINGS if bid not in owned_ids]
    if available:
        text += "<b>خرید ساختمون جدید:</b>\n"
        for bid in available:
            bldg = BUILDINGS[bid]
            cost_str = " + ".join(f"{v:,} {k}" for k, v in bldg["upgrade_cost"].items())
            kb.add(types.InlineKeyboardButton(
                f"🏗 {bldg['name']} ({cost_str})",
                callback_data=f"bldg_buy_{bid}"
            ))

    if edit_message_id:
        try:
            bot.edit_message_text(text, chat_id, edit_message_id, reply_markup=kb)
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, reply_markup=kb)


def build_handler(message):
    send_build_menu(message.chat.id, message.from_user.id)


def show_building_details(chat_id, message_id, user_id, building_id):
    if building_id not in BUILDINGS:
        return
    bldg = BUILDINGS[building_id]

    buildings = get_user_buildings(user_id)
    my_bldg = next((b for b in buildings if b["building_id"] == building_id), None)
    if not my_bldg:
        bot.send_message(chat_id, "این ساختمون رو نداری")
        return

    level = my_bldg["level"]

    if level < bldg["max_level"]:
        multiplier = bldg["cost_multiplier"] ** level
        next_cost = {res: int(amount * multiplier)
                     for res, amount in bldg["upgrade_cost"].items()}
        cost_str = " + ".join(f"{v:,} {k}" for k, v in next_cost.items())
        upgrade_text = f"\n💰 هزینه ارتقا به سطح {level+1}: {cost_str}"
    else:
        upgrade_text = "\n✨ به حداکثر سطح رسیده"

    multiplier = 1.5 ** (level - 1)
    prod_str = " + ".join(f"{int(base * multiplier):,} {res} در ساعت"
                          for res, base in bldg["base_production"].items())

    text = (f"<b>{bldg['name']} — سطح {level}/{bldg['max_level']}</b>\n\n"
            f"📈 تولید: {prod_str}"
            f"{upgrade_text}")

    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton(
        "💰 برداشت", callback_data=f"bldg_collect_{building_id}"))
    if level < bldg["max_level"]:
        kb.add(types.InlineKeyboardButton(
            f"⬆️ ارتقا به سطح {level+1}", callback_data=f"bldg_upgrade_{building_id}"))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت", callback_data="bldg_back"))

    bot.edit_message_text(text, chat_id, message_id, reply_markup=kb)


def marriage_menu(message):
    user_id = message.from_user.id
    player = get_player(user_id)
    if not player:
        return bot.reply_to(message, "اول /start بزن.")

    check_widowhood(user_id)
    m = get_marriage(user_id)

    text = "<b>💍 سیستم ازدواج سلطنتی</b>\n\n"

    if m and m[3] == "married":
        spouse = get_player(get_spouse_id(user_id))
        love = m[8] or 50
        text += (f"وضعیت: <b>متأهل</b>\n"
                 f"همسر: <b>{spouse['name']}</b>\n"
                 f"میزان علاقه: {love}/100\n")
        kb = glassy_inline(
            ("❤️ رابطه", "relation_menu"),
            ("👶 فرزندان", "my_children"),
            ("⚔️ فرمان مشترک", "joint_command"),
            ("💔 درخواست طلاق", "divorce_menu"),
        )
    elif m and m[3] == "widow":
        text += "وضعیت: <b>بیوه</b>\n(۷ روز بدون رابطه)\n"
        kb = glassy_inline(("💌 ازدواج مجدد", "propose_info"),)
    else:
        text += ("وضعیت: <b>مجرد</b>\n\n"
                 "برای پیشنهاد ازدواج، روی پیام شخص موردنظر <b>ریپلای</b> کنید و بنویسید:\n"
                 "<code>ازدواج</code>")
        kb = glassy_inline(
            ("📜 قوانین", "marriage_rules"),
            ("📥 پیشنهادات دریافتی", "my_proposals"),
        )

    bot.send_message(message.chat.id, text, reply_markup=kb)


# ============================================================
# بخش ۱۳: هندلرهای Callback
# ============================================================

# ---------- ازدواج ----------
@bot.callback_query_handler(func=lambda c: c.data == "relation_menu")
def relation_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("❤️ رابطه با پیشگیری (فقط +علاقه)", callback_data="relation_safe"),
        types.InlineKeyboardButton("💕 رابطه بدون پیشگیری (شانس فرزند)", callback_data="relation_risk"),
    )
    bot.edit_message_text("نوع رابطه را انتخاب کنید:",
                          call.message.chat.id, call.message.message_id, reply_markup=kb)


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
    c.execute("UPDATE marriages SET love_level=?, last_relation=? WHERE id=?",
              (new_love, datetime.now().isoformat(), m[0]))
    c.execute("UPDATE players SET last_relation=? WHERE user_id=?",
              (datetime.now().isoformat(), user_id))
    c.execute("UPDATE players SET last_relation=? WHERE user_id=?",
              (datetime.now().isoformat(), spouse_id))

    text = f"❤️ رابطه انجام شد!\nعلاقه: {love} → <b>{new_love}</b>"

    if call.data == "relation_risk" and new_love >= 55 and random.random() < 0.28:
        gender = random.choice(["پسر", "دختر"])
        talent = random.choice(["نظامی", "اقتصادی", "دیپلماتیک", "علمی", "شجاع"])
        father_id = m[1]
        mother_id = m[2]
        c.execute('''INSERT INTO children (father_id, mother_id, name, gender, birth_date, talent, custody)
                     VALUES (?, ?, ?, ?, ?, ?, 'father')''',
                  (father_id, mother_id, f"فرزند {gender}", gender,
                   datetime.now().isoformat(), talent))
        text += (f"\n\n🎉 <b>فرزند جدید متولد شد!</b>\n"
                 f"جنسیت: {gender}\nاستعداد: {talent}\n"
                 f"(حضانت فعلاً با پدر است)")

    conn.commit()
    conn.close()

    bot.answer_callback_query(call.id, "رابطه ثبت شد")
    bot.send_message(call.message.chat.id, text)

    if random.random() < 0.3:
        events = [
            "همسرت امروز خیلی مهربان بود. +۳ علاقه اضافی",
            "یک بحث کوچک پیش آمد...",
            "شبی به یادماندنی داشتید.",
        ]
        bot.send_message(call.message.chat.id, f"🎲 {random.choice(events)}")


@bot.callback_query_handler(func=lambda c: c.data == "divorce_menu")
def divorce_menu(call):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("بله، طلاق می‌خواهم", callback_data="confirm_divorce"),
        types.InlineKeyboardButton("انصراف", callback_data="cancel"),
    )
    bot.send_message(call.message.chat.id,
        "⚠️ آیا مطمئن هستید؟\nبعد از طلاق، ۱ روز نمی‌توانید دوباره ازدواج کنید.",
        reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data == "confirm_divorce")
def confirm_divorce(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m:
        return

    spouse_id = get_spouse_id(user_id)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE marriages SET status='divorced' WHERE id=?", (m[0],))
    c.execute("UPDATE players SET divorce_date=? WHERE user_id=?",
              (datetime.now().isoformat(), user_id))
    if spouse_id:
        c.execute("UPDATE players SET divorce_date=? WHERE user_id=?",
                  (datetime.now().isoformat(), spouse_id))
    conn.commit()
    conn.close()

    bot.edit_message_text("💔 طلاق ثبت شد. زمان عده: ۱ روز",
                          call.message.chat.id, call.message.message_id)


@bot.callback_query_handler(func=lambda c: c.data == "joint_command")
def joint_command(call):
    user_id = call.from_user.id
    spouse_id = get_spouse_id(user_id)
    if not spouse_id:
        return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ تأیید حمله مشترک",
                                      callback_data=f"joint_accept_{user_id}"))
    bot.send_message(call.message.chat.id,
                     "درخواست فرمان مشترک ارسال شد. منتظر تأیید همسر بمانید.")
    try:
        bot.send_message(spouse_id,
            "⚔️ همسر شما درخواست <b>فرمان مشترک</b> کرده است.\n"
            "با تأیید شما، نیروهای دو قلعه با هم ترکیب می‌شوند و می‌توانید حمله کنید.",
            reply_markup=kb)
    except Exception:
        pass


# ---------- پیشنهاد ازدواج (قبول / رد) ----------
@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_accept_"))
def propose_accept(call):
    try:
        marriage_id = int(call.data.replace("propose_accept_", ""))
    except Exception:
        return bot.answer_callback_query(call.id, "خطا در شناسایی پیشنهاد", show_alert=True)

    user_id = call.from_user.id

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT husband_id, wife_id, status FROM marriages WHERE id=?", (marriage_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return bot.answer_callback_query(call.id, "پیشنهاد پیدا نشد", show_alert=True)

    husband_id, wife_id, status = row
    
    if status != "pending":
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد دیگر معتبر نیست", show_alert=True)
        
    if user_id not in (husband_id, wife_id):
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد برای شما نیست", show_alert=True)

    if get_marriage(husband_id) or get_marriage(wife_id):
        c.execute("UPDATE marriages SET status='cancelled' WHERE id=?", (marriage_id,))
        conn.commit()
        conn.close()
        return bot.answer_callback_query(call.id, "یکی از طرفین قبلاً متأهل شده", show_alert=True)

    c.execute('''UPDATE marriages SET status='married', marriage_date=? WHERE id=?''',
              (datetime.now().isoformat(), marriage_id))
    conn.commit()
    conn.close()

    bot.answer_callback_query(call.id, "✅ ازدواج ثبت شد!")
    bot.edit_message_text(
        "💍 <b>ازدواج با موفقیت ثبت شد!</b>\n\nتبریک می‌گویم 🎉",
        call.message.chat.id, call.message.message_id
    )

    other_id = wife_id if user_id == husband_id else husband_id
    try:
        bot.send_message(other_id, f"🎉 پیشنهاد ازدواج شما توسط {call.from_user.first_name} پذیرفته شد!")
    except Exception:
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_reject_"))
def propose_reject(call):
    try:
        marriage_id = int(call.data.replace("propose_reject_", ""))
    except Exception:
        return bot.answer_callback_query(call.id, "خطا در شناسایی پیشنهاد", show_alert=True)

    user_id = call.from_user.id

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT husband_id, wife_id, status FROM marriages WHERE id=?", (marriage_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return bot.answer_callback_query(call.id, "پیشنهاد پیدا نشد", show_alert=True)

    husband_id, wife_id, status = row
    if status != "pending":
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد دیگر معتبر نیست", show_alert=True)

    if user_id not in (husband_id, wife_id):
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد برای شما نیست", show_alert=True)

    c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (marriage_id,))
    conn.commit()
    conn.close()

    bot.answer_callback_query(call.id, "پیشنهاد رد شد")
    bot.edit_message_text(
        "❌ پیشنهاد ازدواج رد شد.",
        call.message.chat.id, call.message.message_id
    )

    other_id = wife_id if user_id == husband_id else husband_id
    try:
        bot.send_message(other_id, f"❌ پیشنهاد ازدواج شما توسط {call.from_user.first_name} رد شد.")
    except Exception:
        pass


# ---------- ساختمون ----------
@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_buy_"))
def cb_buy_building(call):
    building_id = call.data.replace("bldg_buy_", "")
    success, msg = buy_building(call.from_user.id, building_id)
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success:
        send_build_menu(call.message.chat.id, call.from_user.id, call.message.message_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_manage_"))
def cb_manage_building(call):
    building_id = call.data.replace("bldg_manage_", "")
    show_building_details(call.message.chat.id, call.message.message_id,
                          call.from_user.id, building_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_upgrade_"))
def cb_upgrade_building(call):
    building_id = call.data.replace("bldg_upgrade_", "")
    success, msg = upgrade_building(call.from_user.id, building_id)
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success:
        show_building_details(call.message.chat.id, call.message.message_id,
                              call.from_user.id, building_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_collect_"))
def cb_collect_building(call):
    building_id = call.data.replace("bldg_collect_", "")
    production, error = collect_building(call.from_user.id, building_id)
    if error:
        return bot.answer_callback_query(call.id, error, show_alert=True)

    icons = {"food": "🍖", "wood": "🪵", "stone": "🪨",
             "iron": "⛏️", "horse": "🐎", "science": "📚", "gold": "🪙"}
    parts = [f"{icons.get(r, r)} +{amt:,} {r}" for r, amt in production.items()]

    bot.answer_callback_query(call.id, "✅ برداشت شد")
    bot.send_message(call.message.chat.id,
                     "💰 <b>برداشت موفق!</b>\n\n" + "\n".join(parts))


@bot.callback_query_handler(func=lambda c: c.data == "bldg_back")
def cb_bldg_back(call):
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    send_build_menu(call.message.chat.id, call.from_user.id)

# ============================================================
# کالبک‌های منوی شیشه‌ای اصلی
# ============================================================
@bot.callback_query_handler(func=lambda c: c.data.startswith("menu_"))
def cb_main_menu(call):
    action = call.data.replace("menu_", "")
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if action == "castle":
        player = get_player(user_id)
        text = (f"<b>🏰 قلعه سلطنتی سطح {player['castle_level']}</b>\n\n"
                f"فرمانروا: {player['name']}\n"
                f"قلمرو: {REALMS.get(player['realm'], {}).get('name', '-')}\n\n"
                f"{format_resources(player)}")
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
        bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)

    elif action == "economy":
        player = get_player(user_id)
        text = "<b>💰 منابع و اقتصاد</b>\n\n"
        text += (f"🪙 طلا: {player['gold']:,}   🪵 چوب: {player['wood']:,}\n"
                 f"🪨 سنگ: {player['stone']:,}   🍖 غذا: {player['food']:,}\n"
                 f"💎 جواهر: {player['gem']:,}   🧵 ابریشم: {player['silk']:,}\n\n")
        text += format_new_resources(player)
        
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(types.InlineKeyboardButton("🏗️ ورود به بخش ساخت و ساز", callback_data="menu_build"))
        kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
        bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)

    elif action == "build":
        send_build_menu(chat_id, user_id, msg_id)

    elif action == "status":
        player = get_player(user_id)
        text = (f"<b>📊 وضعیت فرمانروا {player['name']}</b>\n\n"
                f"⭐ سطح: {player['level']}\n"
                f"🏰 قلعه: سطح {player['castle_level']}\n\n"
                f"{format_resources(player)}\n\n"
                f"{format_new_resources(player)}")
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
        bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)

    elif action == "marriage":
        # بستن پیام و اجرای تابع ازدواج
        bot.delete_message(chat_id, msg_id)
        class FakeMessage:
            def __init__(self, chat_id, user_id):
                self.chat = type('obj', (object,), {'id': chat_id})
                self.from_user = type('obj', (object,), {'id': user_id})
        marriage_menu(FakeMessage(chat_id, user_id))

    elif action == "back":
        bot.edit_message_text("🏰 <b>منوی اصلی شاهان پارس</b>\n\nیک گزینه را انتخاب کنید:", 
                              chat_id, msg_id, reply_markup=main_inline_menu())

    else:
        bot.answer_callback_query(call.id, "⏳ این بخش به زودی فعال می‌شود.")


# ============================================================
# سایر Callbackهای ساده (باید همیشه آخر باشد)
# ============================================================
@bot.callback_query_handler(func=lambda c: True)
def other_callbacks(call):
    data = call.data

    if data == "marriage_rules":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id,
            "<b>📜 قوانین ازدواج</b>\n\n"
            "• پیشنهاد ازدواج با ریپلای کردن و نوشتن کلمه «ازدواج»\n"
            "• بعد از طلاق فقط ۱ روز عده وجود دارد\n"
            "• اگر ۷ روز رابطه نداشته باشید، وضعیت بیوه می‌شوید\n"
            "• همسر دوم فقط با تحقیق «حرم‌سرای سلطنتی» و برای مردان")

    elif data == "my_proposals":
        bot.answer_callback_query(call.id, "بخش پیشنهادات به زودی کامل می‌شود.", show_alert=True)

    elif data == "my_children":
        bot.answer_callback_query(call.id, "لیست فرزندان به زودی اضافه می‌شود.", show_alert=True)

    elif data == "cancel":
        bot.answer_callback_query(call.id, "لغو شد.")
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass

    else:
        bot.answer_callback_query(call.id, "⏳ این بخش به زودی فعال می‌شود")
# ---------- ساختمون ----------
@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_buy_"))
def cb_buy_building(call):
    building_id = call.data.replace("bldg_buy_", "")
    success, msg = buy_building(call.from_user.id, building_id)
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success:
        send_build_menu(call.message.chat.id, call.from_user.id, call.message.message_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_manage_"))
def cb_manage_building(call):
    building_id = call.data.replace("bldg_manage_", "")
    show_building_details(call.message.chat.id, call.message.message_id,
                          call.from_user.id, building_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_upgrade_"))
def cb_upgrade_building(call):
    building_id = call.data.replace("bldg_upgrade_", "")
    success, msg = upgrade_building(call.from_user.id, building_id)
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success:
        show_building_details(call.message.chat.id, call.message.message_id,
                              call.from_user.id, building_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_collect_"))
def cb_collect_building(call):
    building_id = call.data.replace("bldg_collect_", "")
    production, error = collect_building(call.from_user.id, building_id)
    if error:
        return bot.answer_callback_query(call.id, error, show_alert=True)

    icons = {"food": "🍖", "wood": "🪵", "stone": "🪨",
             "iron": "⛏️", "horse": "🐎", "science": "📚", "gold": "🪙"}
    parts = [f"{icons.get(r, r)} +{amt:,} {r}" for r, amt in production.items()]

    bot.answer_callback_query(call.id, "✅ برداشت شد")
    bot.send_message(call.message.chat.id,
                     "💰 <b>برداشت موفق!</b>\n\n" + "\n".join(parts))


@bot.callback_query_handler(func=lambda c: c.data == "bldg_back")
def cb_bldg_back(call):
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    send_build_menu(call.message.chat.id, call.from_user.id)


# ---------- Callbackهای ساده (باید LAST باشد) ----------
@bot.callback_query_handler(func=lambda c: True)
def other_callbacks(call):
    data = call.data

    if data == "marriage_rules":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id,
            "<b>📜 قوانین ازدواج</b>\n\n"
            "• پیشنهاد ازدواج با ریپلای کردن و نوشتن کلمه «ازدواج»\n"
            "• بعد از طلاق فقط ۱ روز عده وجود دارد\n"
            "• اگر ۷ روز رابطه نداشته باشید، وضعیت بیوه می‌شوید\n"
            "• رابطه می‌تواند با پیشگیری یا بدون پیشگیری باشد\n"
            "• همسر دوم فقط با تحقیق «حرم‌سرای سلطنتی» و فقط برای مردان")

    elif data == "my_proposals":
        user_id = call.from_user.id
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''SELECT id, husband_id, wife_id, proposal_date 
                     FROM marriages 
                     WHERE (husband_id=? OR wife_id=?) AND status='pending'
                     ORDER BY id DESC''', (user_id, user_id))
        rows = c.fetchall()
        conn.close()

        if not rows:
            bot.answer_callback_query(call.id, "هیچ پیشنهاد فعالی ندارید", show_alert=True)
            return

        bot.answer_callback_query(call.id)
        text = "<b>📥 پیشنهادات ازدواج دریافتی</b>\n\n"
        kb = types.InlineKeyboardMarkup(row_width=1)

        for mid, hid, wid, pdate in rows:
            other_id = wid if hid == user_id else hid
            other = get_player(other_id)
            name = other["name"] if other else "ناشناس"
            text += f"• از طرف <b>{name}</b>\n"
            kb.add(types.InlineKeyboardButton(
                f"✅ قبول {name}", callback_data=f"propose_accept_{mid}"))
            kb.add(types.InlineKeyboardButton(
                f"❌ رد {name}", callback_data=f"propose_reject_{mid}"))

        bot.send_message(call.message.chat.id, text, reply_markup=kb)

    elif data == "my_children":
        bot.answer_callback_query(call.id, "لیست فرزندان به زودی اضافه می‌شود.", show_alert=True)

    elif data == "cancel":
        bot.answer_callback_query(call.id, "لغو شد.")
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass

    else:
        bot.answer_callback_query(call.id, "این بخش به زودی فعال می‌شود ⏳")


# ============================================================
# بخش ۱۴: دیسپچر مرکزی دستورات
# ============================================================

# اضافه کردن دستورات جدید به دیکشنری
PERSIAN_ALIASES.update({
    "منو": "start",
    "منابع": "economy",
    "ساخت": "build",
    "قلعه": "castle",
    "وضعیت": "status",
    "ازدواج": "marriage",
})

COMMAND_ROUTES = {
    "start":    start,
    "castle":   castle_handler,
    "status":   status_handler,
    "tech":     tech_handler,
    "marriage": marriage_menu,
    "help":     help_handler,
    "economy":  economy_handler,
    "build":    build_handler,
    "army":     not_ready,
    "hero":     not_ready,
    "quest":    not_ready,
    "shop":     not_ready,
}


@bot.message_handler(func=lambda m: m.text and not m.reply_to_message)
def command_dispatcher(message):
    text = message.text.strip()
    key = None

    if text.startswith("/"):
        raw = text[1:].split("@")[0].split(" ")[0].lower()
        if raw in COMMAND_ROUTES:
            key = raw

    if not key:
        key = resolve_persian(text)

    if not key:
        return

    handler = COMMAND_ROUTES.get(key)
    if handler:
        handler(message)


# ============================================================
# بخش ۱۵: راه‌اندازی نهایی
# ============================================================
if __name__ == "__main__":
    init_db()
    set_bot_commands()
    print("✅ دیتابیس و دستورات با موفقیت آماده شد")

    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()

    print("🤖 ربات شاهان پارس در حال اجرا...")
    bot.infinity_polling()