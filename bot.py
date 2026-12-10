# ============================================================
# bot.py — شاهان پارس (نسخه نهایی — ارتش با لول + ازدواج تمیز)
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
    app.run(host="0.0.0.0", port=port, threaded=True)
TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")
DB_PATH = "shahan_pars.db"

# ============================================================
# بخش ۲: داده‌های بازی
# ============================================================
REALMS = {
    "pars":  {"name": "پارس",  "desc": "سرزمین اصلی هخامنشیان"},
    "mad":   {"name": "ماد",   "desc": "سرزمین کوهستانی و جنگلی"},
    "parth": {"name": "پارت",  "desc": "سرزمین سواران ماهر"},
    "sasan": {"name": "ساسان", "desc": "امپراتوری ساسانی"},
    "elam":  {"name": "ایلام", "desc": "سرزمین ابریشم و تجارت"},
}

LEVEL_MULTIPLIER = 1.5
MAX_ACCUMULATION_HOURS = 8

HOURLY_INCOME = {
    "gold": 5000, "food": 10000, "wood": 8000, "stone": 8000, "iron": 5000,
    "gem": 3000, "silk": 3000, "horse": 3000, "science": 3000, "population": 3000,
}

BUILDINGS = {
    "gold_mine": {"name": "🪙 معدن طلا", "max_level": 10, "base_production": {"gold": 100}, "upgrade_cost": {"gold": 100000}, "cost_multiplier": 1.75},
    "farm": {"name": "🌾 مزرعه", "max_level": 10, "base_production": {"food": 50}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
    "lumberjack": {"name": "🪵 چوب‌بری", "max_level": 10, "base_production": {"wood": 30}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
    "quarry": {"name": "⛏️ معدن سنگ", "max_level": 10, "base_production": {"stone": 25}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
    "iron_mine": {"name": "⚒️ معدن آهن", "max_level": 10, "base_production": {"iron": 10}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
}

TIER_MULTIPLIER = {
    1: 1.0, 2: 1.5, 3: 2.0, 4: 2.5, 5: 3.0,
    6: 4.0, 7: 5.0, 8: 6.5, 9: 8.0, 10: 10.0,
}

BASE_COST_TIER1 = {"gold": 100, "food": 950, "iron": 600, "wood": 400}
BASE_UPGRADE_COST = {"gold": 20000, "food": 80000, "iron": 40000, "wood": 50000}
MAX_TRAINING_QUEUE = 5
MAX_UNIT_LEVEL = 10
ABILITY_UNLOCK_LEVEL = 8

DODGE_MAP = {
    "خیلی کند": 0, "کند": 0, "متوسط": 10,
    "سریع": 20, "خیلی سریع": 30,
}
RANGE_MULT_MAP = {
    "تنگاتنگ": 1.0, "کوتاه": 1.2, "متوسط": 1.3,
    "تنگاتنگ/متوسط": 1.15, "بلند": 1.5, "خیلی بلند": 1.7,
    "بدون حمله": 1.0,
}

ARMY_UNITS = {
    "dilamiyan": {"name": "دیلمیان", "category": "infantry", "role": "ترورچی", "tier": 10, "hp": 900, "dps": 150, "range": "تنگاتنگ", "speed": "سریع", "capacity": 8, "special": "+۵۰٪ آسیب به اهداف تنها", "weakness": "کمانداران متمرکز"},
    "gards_javdan": {"name": "گارد جاویدان", "category": "infantry", "role": "چندکاره", "tier": 9, "hp": 800, "dps": 90, "range": "تنگاتنگ/متوسط", "speed": "متوسط", "capacity": 8, "special": "+۱۰٪ آسیب در همه حالت‌ها (انعطاف برد)", "weakness": "هزینه بالا"},
    "separabara": {"name": "سپارابارا", "category": "infantry", "role": "تانک/پشتیبان", "tier": 8, "hp": 1200, "dps": 40, "range": "تنگاتنگ", "speed": "کند", "capacity": 5, "special": "کل تیم ۱۵٪ آسیب کمتر از کمانداران می‌گیرد", "weakness": "آسیب منطقه‌ای"},
    "kardas": {"name": "کارداس‌ها", "category": "infantry", "role": "متعادل", "tier": 7, "hp": 500, "dps": 70, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 4, "special": "هیچ ضعف سختی ندارد", "weakness": "یگان‌های نخبه"},
    "mozdor_yonani": {"name": "مزدور یونانی", "category": "infantry", "role": "تانک دفاعی", "tier": 6, "hp": 600, "dps": 45, "range": "تنگاتنگ", "speed": "کند", "capacity": 4, "special": "ضربه اول دشمن ۳۰٪ آسیب کمتر به او می‌زند", "weakness": "دور زدن"},
    "neyzedaran": {"name": "نیزه‌داران", "category": "infantry", "role": "ضدسواره", "tier": 5, "hp": 350, "dps": 40, "range": "کوتاه", "speed": "کند", "capacity": 3, "special": "۳ برابر آسیب به سواره‌نظام", "weakness": "کمانداران"},
    "takabara": {"name": "تکابارا", "category": "infantry", "role": "چپاولگر", "tier": 4, "hp": 200, "dps": 60, "range": "تنگاتنگ", "speed": "سریع", "capacity": 2, "special": "۲ برابر آسیب به یگان‌های محاصره دشمن", "weakness": "دفاعیات"},
    "payegan": {"name": "پایگان", "category": "infantry", "role": "انبوه+سپر", "tier": 3, "hp": 300, "dps": 35, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 2, "special": "۲۰٪ مقاومت در برابر تیر", "weakness": "آسیب منطقه‌ای"},
    "pedti": {"name": "پدتی", "category": "infantry", "role": "انبوه", "tier": 2, "hp": 120, "dps": 20, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 1, "special": "ارزان و سریع آموزش", "weakness": "همه‌چیز"},
    "dehghani": {"name": "دهقانی", "category": "infantry", "role": "انبوه", "tier": 1, "hp": 60, "dps": 12, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 1, "special": "به ازای هر ۱۰۰ دهقانی در ارتش +۵٪ DPS (حداکثر +۵۰٪)", "weakness": "آسیب منطقه‌ای"},
    "savare_javdan": {"name": "سواره‌نظام جاویدان", "category": "cavalry", "role": "ابرسنگین", "tier": 10, "hp": 1800, "dps": 220, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 15, "special": "یک بار با ۵۰٪ جان احیا می‌شود", "weakness": "نیزه‌داران"},
    "poshtiban_gard": {"name": "پشتیگبان", "category": "cavalry", "role": "گارد سلطنتی", "tier": 9, "hp": 1000, "dps": 180, "range": "تنگاتنگ", "speed": "سریع", "capacity": 10, "special": "+۳۰٪ آسیب به یگان‌های Tier 8+ دشمن", "weakness": "نیزه‌داران"},
    "asvaran": {"name": "اسواران", "category": "cavalry", "role": "سواره سنگین", "tier": 8, "hp": 1100, "dps": 140, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 8, "special": "۲۵٪ مقاومت در برابر تیر", "weakness": "نیزه‌داران"},
    "katafrakt": {"name": "کاتافراکت اشکانی", "category": "cavalry", "role": "ضربه‌زن", "tier": 7, "hp": 900, "dps": 110, "range": "تنگاتنگ", "speed": "کند", "capacity": 8, "special": "حمله اول ۳ برابر آسیب (Charge)", "weakness": "نیزه‌داران"},
    "fil_jangi": {"name": "فیل جنگی", "category": "cavalry", "role": "تانک متحرک", "tier": 10, "hp": 3500, "dps": 70, "range": "تنگاتنگ", "speed": "خیلی کند", "capacity": 15, "special": "به ۳ یگان دشمن همزمان آسیب می‌زند (AoE)", "weakness": "نیزه‌داران (۳ برابر)"},
    "savare_khishavandan": {"name": "سواره‌نظام خویشاوندان", "category": "cavalry", "role": "نخبه", "tier": 5, "hp": 650, "dps": 100, "range": "تنگاتنگ", "speed": "سریع", "capacity": 6, "special": "همیشه ۱۰٪ آسیب کمتر می‌گیرد", "weakness": "نیزه‌داران"},
    "azadegan": {"name": "آزادگان", "category": "cavalry", "role": "پشتیبان", "tier": 4, "hp": 500, "dps": 80, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 4, "special": "+۱۰٪ آسیب به کل تیم", "weakness": "نیزه‌داران"},
    "savare_lakhmi": {"name": "سواره‌نظام لخمی", "category": "cavalry", "role": "چپاولگر", "tier": 3, "hp": 350, "dps": 60, "range": "تنگاتنگ", "speed": "سریع", "capacity": 3, "special": "+۲۰٪ شانس دوج", "weakness": "نیزه‌داران"},
    "savare_saka": {"name": "سواره‌نظام سکا", "category": "cavalry", "role": "کماندار سواره", "tier": 2, "hp": 280, "dps": 55, "range": "کوتاه", "speed": "سریع", "capacity": 3, "special": "ضربه اول ×۱.۵ آسیب", "weakness": "نیزه‌داران"},
    "savare_sabok": {"name": "سواره‌نظام سبک", "category": "cavalry", "role": "پیشاهنگ", "tier": 1, "hp": 180, "dps": 30, "range": "تنگاتنگ", "speed": "خیلی سریع", "capacity": 2, "special": "+۳۰٪ شانس دوج", "weakness": "نیزه‌داران"},
    "kamandar_saka": {"name": "کمانداران سکا", "category": "archer", "role": "کماندار نخبه", "tier": 10, "hp": 400, "dps": 130, "range": "بلند", "speed": "سریع", "capacity": 6, "special": "+۳۰٪ آسیب به یگان‌های Tier 8+ دشمن", "weakness": "سواره سنگین"},
    "kamandar_javdan": {"name": "کمانداران جاویدان", "category": "archer", "role": "کماندار نخبه", "tier": 9, "hp": 250, "dps": 100, "range": "بلند", "speed": "متوسط", "capacity": 5, "special": "به ازای هر ۱۰۰ کماندار جاویدان +۵٪ DPS (حداکثر +۵۰٪)", "weakness": "آسیب منطقه‌ای"},
    "kamandar_parti": {"name": "کمانداران سواره پارتی", "category": "archer", "role": "جنگ و گریز", "tier": 8, "hp": 350, "dps": 90, "range": "بلند", "speed": "خیلی سریع", "capacity": 5, "special": "۳۰٪ شانس دوج", "weakness": "نیزه‌داران"},
    "kamandar_sasani_savare": {"name": "کمانداران سواره ساسانی", "category": "archer", "role": "کماندار متحرک", "tier": 7, "hp": 300, "dps": 70, "range": "بلند", "speed": "سریع", "capacity": 4, "special": "+۲۰٪ دوج + ضربه اول ×۱.۳ آسیب", "weakness": "نیزه‌داران"},
    "kamandar_separabara": {"name": "کمانداران سپارابارا", "category": "archer", "role": "محافظت‌شده", "tier": 6, "hp": 150, "dps": 65, "range": "بلند", "speed": "کند", "capacity": 3, "special": "۴۰٪ آسیب کمتر از تیر دشمن", "weakness": "سواره"},
    "kamandar_sasani_piyade": {"name": "کمانداران پیاده ساسانی", "category": "archer", "role": "کماندار دفاعی", "tier": 5, "hp": 180, "dps": 60, "range": "بلند", "speed": "کند", "capacity": 3, "special": "+۳۰٪ DPS در دفاع از قلعه (ذخیره برای سیستم قلعه)", "weakness": "سواره"},
    "kamandar_parsi": {"name": "کمانداران پارسی", "category": "archer", "role": "استاندارد", "tier": 4, "hp": 120, "dps": 55, "range": "بلند", "speed": "متوسط", "capacity": 2, "special": "+۱۰٪ آسیب به سواره‌نظام", "weakness": "سواره"},
    "kamandar_mad": {"name": "کمانداران ماد", "category": "archer", "role": "استاندارد", "tier": 3, "hp": 90, "dps": 40, "range": "متوسط", "speed": "متوسط", "capacity": 2, "special": "ارزان و کارآمد", "weakness": "سواره"},
    "kamandar_mozdor": {"name": "کمانداران مزدور", "category": "archer", "role": "ارزان", "tier": 2, "hp": 70, "dps": 35, "range": "متوسط", "speed": "متوسط", "capacity": 1, "special": "هزینه کم", "weakness": "روحیه پایین"},
    "kamandar_elami": {"name": "کمانداران ایلامی", "category": "archer", "role": "پایه", "tier": 1, "hp": 60, "dps": 25, "range": "متوسط", "speed": "متوسط", "capacity": 1, "special": "ارزان‌ترین کماندار", "weakness": "همه‌چیز"},
    "manjaniq": {"name": "منجنیق", "category": "siege", "role": "محاصره سنگین", "tier": 10, "hp": 600, "dps": 280, "range": "خیلی بلند", "speed": "خیلی کند", "capacity": 12, "special": "بالاترین برد و آسیب (ذخیره برای قلعه)", "weakness": "سواره سریع"},
    "borj_mohasere": {"name": "برج محاصره", "category": "siege", "role": "حمل سرباز", "tier": 9, "hp": 1500, "dps": 0, "range": "بدون حمله", "speed": "خیلی کند", "capacity": 10, "special": "عبور از دیوار در حمله به قلعه (ذخیره برای قلعه)", "weakness": "آتش مدافعان"},
    "dezhkub": {"name": "دژکوب", "category": "siege", "role": "دیوارشکن", "tier": 8, "hp": 750, "dps": 180, "range": "تنگاتنگ", "speed": "کند", "capacity": 8, "special": "۳ برابر آسیب به یگان‌های محاصره دشمن", "weakness": "سواره"},
    "kaman_gav": {"name": "کمان گاو", "category": "siege", "role": "محاصره سنگین", "tier": 7, "hp": 500, "dps": 140, "range": "بلند", "speed": "کند", "capacity": 6, "special": "بالاترین آسیب تک‌هدف", "weakness": "کندی"},
    "kaman_charkh": {"name": "کمان چرخ", "category": "siege", "role": "ضدسرباز", "tier": 6, "hp": 280, "dps": 110, "range": "بلند", "speed": "متوسط", "capacity": 5, "special": "به ۳ هدف همزمان آسیب می‌زند", "weakness": "ساختمان‌ها"},
    "arrade": {"name": "عراده", "category": "siege", "role": "محاصره سبک", "tier": 5, "hp": 380, "dps": 85, "range": "بلند", "speed": "متوسط", "capacity": 4, "special": "تعادل خوب سرعت و آسیب", "weakness": "آسیب کم"},
    "parir": {"name": "پریر", "category": "siege", "role": "محاصره اولیه", "tier": 4, "hp": 350, "dps": 70, "range": "بلند", "speed": "کند", "capacity": 5, "special": "ارزان", "weakness": "برد کم"},
    "koshkanjir": {"name": "کوشکنجیر", "category": "siege", "role": "محاصره تخصصی", "tier": 3, "hp": 220, "dps": 45, "range": "متوسط", "speed": "سریع", "capacity": 3, "special": "ضدساختمان (ذخیره برای قلعه)", "weakness": "آسیب کم"},
    "sang_andaz": {"name": "سنگ‌انداز", "category": "siege", "role": "محاصره پایه", "tier": 2, "hp": 180, "dps": 35, "range": "متوسط", "speed": "سریع", "capacity": 3, "special": "ارزان‌ترین محاصره", "weakness": "ضعیف"},
    "pil_borji": {"name": "پیل برجی", "category": "siege", "role": "برج متحرک", "tier": 1, "hp": 3500, "dps": 70, "range": "تنگاتنگ", "speed": "خیلی کند", "capacity": 15, "special": "به ۲ یگان دشمن همزمان آسیب می‌زند + جان بسیار بالا", "weakness": "نیزه‌داران"},
}

ARMY_CATEGORIES = {
    "infantry": {"name": "پیاده", "emoji": "⚔️"},
    "cavalry": {"name": "سواره", "emoji": "🐎"},
    "archer": {"name": "کماندار", "emoji": "🏹"},
    "siege": {"name": "محاصره", "emoji": "🏰"},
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
        last_collect TEXT, last_relation TEXT, divorce_date TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS marriages (
        id INTEGER PRIMARY KEY AUTOINCREMENT, husband_id INTEGER, wife_id INTEGER,
        status TEXT DEFAULT 'pending', proposal_date TEXT, marriage_date TEXT,
        dowry_gold INTEGER DEFAULT 0, dowry_gem INTEGER DEFAULT 0,
        love_level INTEGER DEFAULT 50, last_relation TEXT, dowry_paid INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS children (
        id INTEGER PRIMARY KEY AUTOINCREMENT, father_id INTEGER, mother_id INTEGER,
        name TEXT, gender TEXT, birth_date TEXT, talent TEXT, custody TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS buildings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, building_id TEXT,
        level INTEGER DEFAULT 1, last_collect TEXT, UNIQUE(user_id, building_id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS user_army (
        user_id INTEGER, unit_id TEXT, count INTEGER DEFAULT 0, level INTEGER DEFAULT 1,
        PRIMARY KEY (user_id, unit_id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS army_training (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, unit_id TEXT,
        amount INTEGER DEFAULT 1, level INTEGER DEFAULT 1, finish_time TEXT)''')

    add_column_if_not_exists(c, "players", "iron", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "horse", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "science", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "population", "INTEGER DEFAULT 100")
    add_column_if_not_exists(c, "players", "last_hourly_income", "TEXT")
    add_column_if_not_exists(c, "marriages", "dowry_paid", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "user_army", "level", "INTEGER DEFAULT 1")
    add_column_if_not_exists(c, "army_training", "level", "INTEGER DEFAULT 1")

    conn.commit()
    conn.close()

# ============================================================
# بخش ۴: توابع کمکی
# ============================================================
def calculate_hourly_income(level):
    mult = LEVEL_MULTIPLIER ** (level - 1)
    return {res: int(base * mult) for res, base in HOURLY_INCOME.items()}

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
        (user_id, username, name, gender, realm, level, xp, gold, wood, stone, food, gem, silk,
         castle_level, last_collect, last_relation, divorce_date, created_at,
         iron, horse, science, population, last_hourly_income)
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

# ---------- ازدواج ----------
def get_marriage(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT * FROM marriages WHERE (husband_id=? OR wife_id=?) AND status IN ("married", "widow") ORDER BY id DESC LIMIT 1', (user_id, user_id))
    row = c.fetchone()
    conn.close()
    return row

def get_spouse_id(user_id):
    m = get_marriage(user_id)
    return None if not m else (m[1] if m[1] != user_id else m[2])

def can_marry_again(user_id):
    p = get_player(user_id)
    if not p or not p.get("divorce_date"):
        return True
    try:
        return (datetime.now() - datetime.fromisoformat(p["divorce_date"])).total_seconds() >= 86400
    except Exception:
        return True

def get_pending_proposal(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM marriages WHERE (husband_id=? OR wife_id=?) AND status='pending'", (user_id, user_id))
    row = c.fetchone()
    conn.close()
    return row is not None

def get_unpaid_dowry(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT SUM(dowry_gold) FROM marriages WHERE husband_id=? AND status='divorced' AND dowry_paid=0", (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row and row[0] else 0

# ---------- ساختمان‌ها ----------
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
    if not bldg_info:
        return {}
    try:
        last = datetime.fromisoformat(bldg_data["last_collect"])
    except Exception:
        last = datetime.now()
    elapsed_hours = min((datetime.now() - last).total_seconds() / 3600, MAX_ACCUMULATION_HOURS)
    return {res: int(base * bldg_data["level"] * elapsed_hours) for res, base in bldg_info["base_production"].items() if int(base * bldg_data["level"] * elapsed_hours) > 0}

def upgrade_building(user_id, building_id):
    if building_id not in BUILDINGS:
        return False, "نامعتبر"
    bldg, player = BUILDINGS[building_id], get_player(user_id)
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
    cost = int(bldg["upgrade_cost"].get("gold", 0) * (bldg["cost_multiplier"] ** (lvl - 1)))
    if player["gold"] < cost:
        conn.close()
        return False, f"❌ {cost:,} طلا نیاز است"
    conn.execute("UPDATE players SET gold = gold - ? WHERE user_id=?", (cost, user_id))
    conn.execute("UPDATE buildings SET level = level + 1 WHERE user_id=? AND building_id=?", (user_id, building_id))
    conn.commit()
    conn.close()
    return True, f"✅ به سطح {lvl+1} رسید!"

def collect_building(user_id, building_id):
    if building_id not in BUILDINGS:
        return None, "نامعتبر"
    bldg = BUILDINGS[building_id]
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level, last_collect FROM buildings WHERE user_id=? AND building_id=?", (user_id, building_id))
    row = c.fetchone()
    if not row:
        conn.close()
        return None, "نداری"
    level, last_collect = row
    try:
        elapsed = min((datetime.now() - datetime.fromisoformat(last_collect)).total_seconds() / 3600, MAX_ACCUMULATION_HOURS)
    except Exception:
        elapsed = 0
    if elapsed < 0.1:
        conn.close()
        return None, "صبر کن"
    prod = {res: int(base * level * elapsed) for res, base in bldg["base_production"].items() if int(base * level * elapsed) > 0}
    if not prod:
        conn.close()
        return None, "خالی"
    for r, a in prod.items():
        conn.execute(f"UPDATE players SET {r} = {r} + ? WHERE user_id=?", (a, user_id))
    conn.execute("UPDATE buildings SET last_collect=? WHERE user_id=? AND building_id=?", (datetime.now().isoformat(), user_id, building_id))
    conn.commit()
    conn.close()
    return prod, None

# ============================================================
# بخش 4.5: توابع سیستم ارتش
# ============================================================
def get_user_army(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT unit_id, count, level FROM user_army WHERE user_id=? AND count > 0", (user_id,))
    rows = c.fetchall()
    conn.close()
    return {r["unit_id"]: {"count": r["count"], "level": r["level"]} for r in rows}

def get_training_queue(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT id, unit_id, amount, level, finish_time FROM army_training WHERE user_id=?", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def complete_finished_trainings(user_id):
    now = datetime.now()
    queue = get_training_queue(user_id)
    completed = []
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    for item in queue:
        try:
            finish = datetime.fromisoformat(item["finish_time"])
            if now >= finish:
                train_level = item.get("level", 1)
                c.execute("SELECT level FROM user_army WHERE user_id=? AND unit_id=?", (user_id, item["unit_id"]))
                row = c.fetchone()
                if row:
                    new_level = max(row[0], train_level)
                    c.execute("UPDATE user_army SET count = count + ?, level = ? WHERE user_id=? AND unit_id=?",
                              (item["amount"], new_level, user_id, item["unit_id"]))
                else:
                    c.execute("INSERT INTO user_army (user_id, unit_id, count, level) VALUES (?, ?, ?, ?)",
                              (user_id, item["unit_id"], item["amount"], train_level))
                c.execute("DELETE FROM army_training WHERE id=?", (item["id"],))
                completed.append(item)
        except Exception:
            pass
    conn.commit()
    conn.close()
    return completed

def get_train_cost(unit_id, level, amount):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return None
    mult = TIER_MULTIPLIER.get(unit["tier"], 1.0)
    level_mult = 1.5 ** (level - 1)
    factor = mult * amount * level_mult
    return {
        "gold": int(BASE_COST_TIER1["gold"] * factor),
        "food": int(BASE_COST_TIER1["food"] * factor),
        "iron": int(BASE_COST_TIER1["iron"] * factor),
        "wood": int(BASE_COST_TIER1["wood"] * factor),
    }

def get_train_time(unit_id, level, amount):
    amount_factor = (amount / 1000.0) ** 0.8
    level_factor = 1.15 ** (level - 1)
    return 2.0 * amount_factor * level_factor

def get_upgrade_cost(unit_id, level):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return None
    tier = unit["tier"]
    tier_mult = 1.5 + 0.25 * (tier - 1)
    level_mult = 1.3 ** (level - 1)
    factor = tier_mult * level_mult
    return {
        "gold": int(BASE_UPGRADE_COST["gold"] * factor),
        "food": int(BASE_UPGRADE_COST["food"] * factor),
        "iron": int(BASE_UPGRADE_COST["iron"] * factor),
        "wood": int(BASE_UPGRADE_COST["wood"] * factor),
    }

def get_unit_stats(unit_id, level):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return None
    hp_mult = 1.08 ** (level - 1)
    dps_mult = 1.05 ** (level - 1)
    return {
        "hp": int(unit["hp"] * hp_mult),
        "dps": int(unit["dps"] * dps_mult),
        "ability_unlocked": level >= ABILITY_UNLOCK_LEVEL,
    }

def start_training(user_id, unit_id, amount=1):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return False, "یگان نامعتبر"
    player = get_player(user_id)
    if not player:
        return False, "بازیکن یافت نشد"
    if amount <= 0:
        return False, "تعداد نامعتبر"
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM army_training WHERE user_id=?", (user_id,))
    if c.fetchone()[0] >= MAX_TRAINING_QUEUE:
        conn.close()
        return False, f"❌ حداکثر {MAX_TRAINING_QUEUE} صف آموزش همزمان مجاز است"
    c.execute("SELECT level FROM user_army WHERE user_id=? AND unit_id=?", (user_id, unit_id))
    row = c.fetchone()
    unit_level = row[0] if row else 1
    cost = get_train_cost(unit_id, unit_level, amount)
    if not cost:
        conn.close()
        return False, "خطا در محاسبه هزینه"
    missing = []
    if player.get("gold", 0) < cost["gold"]:
        missing.append(f"🪙 نیاز {cost['gold']:,} (دارید {player.get('gold', 0):,})")
    if player.get("food", 0) < cost["food"]:
        missing.append(f"🍖 نیاز {cost['food']:,} (دارید {player.get('food', 0):,})")
    if player.get("iron", 0) < cost["iron"]:
        missing.append(f"⛏️ نیاز {cost['iron']:,} (دارید {player.get('iron', 0):,})")
    if player.get("wood", 0) < cost["wood"]:
        missing.append(f"🪵 نیاز {cost['wood']:,} (دارید {player.get('wood', 0):,})")
    if missing:
        conn.close()
        return False, "❌ منابع کافی نیست:\n" + "\n".join(missing)
    c.execute("UPDATE players SET gold = gold - ?, food = food - ?, iron = iron - ?, wood = wood - ? WHERE user_id=?",
              (cost["gold"], cost["food"], cost["iron"], cost["wood"], user_id))
    minutes = get_train_time(unit_id, unit_level, amount)
    finish_time = (datetime.now() + timedelta(minutes=minutes)).isoformat()
    c.execute("INSERT INTO army_training (user_id, unit_id, amount, level, finish_time) VALUES (?, ?, ?, ?, ?)",
              (user_id, unit_id, amount, unit_level, finish_time))
    conn.commit()
    conn.close()
    return True, f"✅ آموزش {amount:,}× {unit['name']} شروع شد!\n⏱ زمان: {int(minutes)} دقیقه"

def upgrade_unit(user_id, unit_id):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return False, "یگان نامعتبر"
    player = get_player(user_id)
    if not player:
        return False, "بازیکن یافت نشد"
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level, count FROM user_army WHERE user_id=? AND unit_id=?", (user_id, unit_id))
    row = c.fetchone()
    if not row:
        conn.close()
        return False, "❌ ابتدا این یگان را آموزش دهید"
    current_level, count = row
    if count <= 0:
        conn.close()
        return False, "❌ تعداد یگان شما صفر است"
    if current_level >= MAX_UNIT_LEVEL:
        conn.close()
        return False, f"❌ این یگان به حداکثر لول ({MAX_UNIT_LEVEL}) رسیده است"
    cost = get_upgrade_cost(unit_id, current_level)
    if not cost:
        conn.close()
        return False, "خطا در محاسبه"
    missing = []
    if player.get("gold", 0) < cost["gold"]:
        missing.append(f"🪙 نیاز {cost['gold']:,}")
    if player.get("food", 0) < cost["food"]:
        missing.append(f"🍖 نیاز {cost['food']:,}")
    if player.get("iron", 0) < cost["iron"]:
        missing.append(f"⛏️ نیاز {cost['iron']:,}")
    if player.get("wood", 0) < cost["wood"]:
        missing.append(f"🪵 نیاز {cost['wood']:,}")
    if missing:
        conn.close()
        return False, "❌ منابع کافی نیست. نیاز: " + " | ".join(missing)
    c.execute("UPDATE players SET gold = gold - ?, food = food - ?, iron = iron - ?, wood = wood - ? WHERE user_id=?",
              (cost["gold"], cost["food"], cost["iron"], cost["wood"], user_id))
    c.execute("UPDATE user_army SET level = level + 1 WHERE user_id=? AND unit_id=?", (user_id, unit_id))
    conn.commit()
    conn.close()
    return True, f"✅ {unit['name']} به لول {current_level + 1} ارتقا یافت!"

# ============================================================
# بخش 5: کیبورد اصلی
# ============================================================
def main_inline_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🏰 قلعه من", callback_data="menu_castle"),
        types.InlineKeyboardButton("💰 منابع", callback_data="menu_economy"),
        types.InlineKeyboardButton("⚔️ ارتش", callback_data="menu_army"),
        types.InlineKeyboardButton("💍 ازدواج", callback_data="menu_marriage"),
        types.InlineKeyboardButton("📊 وضعیت من", callback_data="menu_status"),
        types.InlineKeyboardButton("👸 بانو سالار", callback_data="menu_banoo_salar"),
    )
    return kb

# ============================================================
# بخش 6: توابع نمایش منوها
# ============================================================
def show_economy(chat_id, user_id, msg_id=None):
    player = get_player(user_id)
    text = (f"<b>💰 منابع و اقتصاد</b>\n\n"
            f"🏰 سطح قلعه: {player['castle_level']}\n"
            f"⭐ سطح بازیکن: {player['level']}\n\n"
            f"{format_resources(player)}\n\n"
            f"<b>📈 درآمد ساعتی پایه:</b>\n"
            f"🪙 5,000 طلا | 🍖 10,000 غذا | 🪵 8,000 چوب | ⛏️ 5,000 آهن\n"
            f"(با هر لول ۱.۵ برابر می‌شود)")
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("🏗️ ورود به بخش ساخت و ساز", callback_data="menu_build"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except Exception:
            pass
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_build_menu(chat_id, user_id, edit_message_id=None):
    player = get_player(user_id)
    if not player:
        return
    buildings = get_user_buildings(user_id)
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
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منابع", callback_data="menu_economy"))
    if edit_message_id:
        try:
            bot.edit_message_text(text, chat_id, edit_message_id, reply_markup=kb)
        except Exception:
            pass
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_building_details(chat_id, message_id, user_id, building_id):
    if building_id not in BUILDINGS:
        return
    bldg = BUILDINGS[building_id]
    my_bldg = next((b for b in get_user_buildings(user_id) if b["building_id"] == building_id), None)
    if not my_bldg:
        return
    level = my_bldg["level"]
    cost_gold = int(bldg["upgrade_cost"].get("gold", 0) * (bldg["cost_multiplier"] ** (level - 1))) if level < bldg["max_level"] else 0
    upgrade_text = f"\n💰 هزینه ارتقا به سطح {level+1}: {cost_gold:,} طلا" if level < bldg["max_level"] else "\n✨ حداکثر سطح"
    acc = get_current_accumulation(my_bldg)
    acc_str = "، ".join(f"{amt:,} {res}" for res, amt in acc.items()) if acc else "خالی"
    text = f"<b>{bldg['name']} — سطح {level}/{bldg['max_level']}</b>\n\n📦 موجودی آماده برداشت: <b>{acc_str}</b>{upgrade_text}"
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton(f"💰 برداشت ({acc_str})" if acc else "💰 برداشت (خالی)", callback_data=f"bldg_collect_{building_id}"))
    if level < bldg["max_level"]:
        kb.add(types.InlineKeyboardButton(f"⬆️ ارتقا به سطح {level+1}", callback_data=f"bldg_upgrade_{building_id}"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به ساخت‌وساز", callback_data="menu_build"))
    bot.edit_message_text(text, chat_id, message_id, reply_markup=kb)

def show_upgrade_menu(chat_id, user_id):
    player = get_player(user_id)
    buildings = get_user_buildings(user_id)
    text = f"<b>⬆️ ارتقای ساختمون‌ها</b>\n\n🪙 موجودی طلا: {player['gold']:,}\n\nبرای ارتقا روی هر دکمه کلیک کن:"
    kb = types.InlineKeyboardMarkup(row_width=1)
    for b in buildings:
        bldg = BUILDINGS.get(b["building_id"])
        if bldg and b["level"] < bldg["max_level"]:
            cost = int(bldg["upgrade_cost"].get("gold", 0) * (bldg["cost_multiplier"] ** (b["level"] - 1)))
            kb.add(types.InlineKeyboardButton(f"{bldg['name']} (لول {b['level']} ➡️ {b['level']+1}) - {cost:,} طلا", callback_data=f"bldg_upgrade_{b['building_id']}"))
        elif bldg:
            kb.add(types.InlineKeyboardButton(f"{bldg['name']} (حداکثر سطح)", callback_data="noop"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
    bot.send_message(chat_id, text, reply_markup=kb)

# ---------- منوهای ارتش ----------
def show_army_menu(chat_id, user_id, msg_id=None):
    completed = complete_finished_trainings(user_id)
    player = get_player(user_id)
    queue = get_training_queue(user_id)
    text = "<b>⚔️ ارتش شاهان پارس</b>\n\n"
    text += f"🪙 {player['gold']:,} | 🍖 {player['food']:,} | ⛏️ {player.get('iron', 0):,} | 🪵 {player['wood']:,}\n\n"
    if completed:
        text += "✅ <b>یگان‌های تازه‌آموزش‌دیده:</b>\n"
        for item in completed:
            u = ARMY_UNITS[item["unit_id"]]
            text += f"• {item['amount']:,}× {u['name']}\n"
        text += "\n"
    if queue:
        text += "<b>⏳ در حال آموزش:</b>\n"
        now = datetime.now()
        for item in queue:
            u = ARMY_UNITS[item["unit_id"]]
            try:
                finish = datetime.fromisoformat(item["finish_time"])
                remaining = max(0, int((finish - now).total_seconds() // 60))
                text += f"• {item['amount']:,}× {u['name']} (لول {item['level']}) — {remaining} دقیقه\n"
            except Exception:
                text += f"• {item['amount']:,}× {u['name']}\n"
        text += "\n"
    text += "یک گزینه را انتخاب کن:"
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("📜 ارتش من", callback_data="army_view"))
    kb.add(types.InlineKeyboardButton("🎓 آموزش سرباز", callback_data="army_go_train"))
    kb.add(types.InlineKeyboardButton("⬆️ ارتقا یگان", callback_data="army_go_upgrade"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_back"))
    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except Exception:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_army_view(chat_id, user_id, msg_id=None):
    army = get_user_army(user_id)
    text = "<b>📜 ارتش من</b>\n\n"
    if not army:
        text += "هنوز هیچ یگانی نداری. از بخش آموزش، اولین سربازت رو بساز!"
    else:
        for cat_id, cat in ARMY_CATEGORIES.items():
            units_in_cat = [(uid, data) for uid, data in army.items() if ARMY_UNITS.get(uid, {}).get("category") == cat_id]
            if not units_in_cat:
                continue
            text += f"<b>{cat['emoji']} {cat['name']}:</b>\n"
            for uid, data in units_in_cat:
                u = ARMY_UNITS[uid]
                text += f"• {u['name']} (لول {data['level']}): {data['count']:,} واحد\n"
            text += "\n"
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_army"))
    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except Exception:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_army_categories(chat_id, user_id, mode, msg_id=None):
    mode_title = "🎓 آموزش سرباز" if mode == "train" else "⬆️ ارتقا یگان"
    text = f"<b>{mode_title}</b>\n\nدسته یگان را انتخاب کن:"
    kb = types.InlineKeyboardMarkup(row_width=2)
    for cat_id, cat in ARMY_CATEGORIES.items():
        kb.add(types.InlineKeyboardButton(f"{cat['emoji']} {cat['name']}", callback_data=f"army_cat_{mode}_{cat_id}"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_army"))
    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except Exception:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_army_category(chat_id, user_id, mode, category, msg_id=None):
    cat = ARMY_CATEGORIES.get(category)
    if not cat:
        return
    mode_title = "آموزش" if mode == "train" else "ارتقا"
    text = f"<b>{cat['emoji']} {cat['name']} — {mode_title}</b>\n\nروی یگان مورد نظر کلیک کن:"
    kb = types.InlineKeyboardMarkup(row_width=1)
    for uid, unit in ARMY_UNITS.items():
        if unit["category"] == category:
            kb.add(types.InlineKeyboardButton(f"{unit['name']} (Tier {unit['tier']})", callback_data=f"army_unit_{mode}_{uid}"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت", callback_data=f"army_go_{mode}"))
    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except Exception:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_unit_detail(chat_id, user_id, mode, unit_id, msg_id=None):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level, count FROM user_army WHERE user_id=? AND unit_id=?", (user_id, unit_id))
    row = c.fetchone()
    conn.close()
    current_level = row[0] if row else 1
    current_count = row[1] if row else 0
    stats = get_unit_stats(unit_id, current_level)
    dodge = DODGE_MAP.get(unit["speed"], 0)
    range_mult = RANGE_MULT_MAP.get(unit["range"], 1.0)

    text = f"<b>{unit['name']}</b> — Tier {unit['tier']}\n\n"
    text += f"📊 آمار پایه (لول {current_level}):\n"
    text += f"جان: {stats['hp']:,} | DPS: {stats['dps']:,}\n"
    text += f"برد: {unit['range']} (×{range_mult})\n"
    text += f"دوج: {dodge}% | ظرفیت غنیمت: {unit['capacity']}\n\n"
    if stats["ability_unlocked"]:
        text += f"✨ قدرت ویژه (باز شده):\n{unit['special']}\n\n"
    else:
        text += f"🔒 قدرت ویژه (باز شدن در لول {ABILITY_UNLOCK_LEVEL}):\n{unit['special']}\n\n"
    text += f"⚔️ ضعف: {unit['weakness']}\n\n"
    text += f"📈 وضعیت شما: لول {current_level}/{MAX_UNIT_LEVEL} | تعداد: {current_count:,}\n\n"

    if mode == "train":
        cost = get_train_cost(unit_id, current_level, 1000)
        time_1000 = get_train_time(unit_id, current_level, 1000)
        text += f"💰 هزینه ۱۰۰۰ واحد:\n🪙 {cost['gold']:,} | 🍖 {cost['food']:,} | ⛏️ {cost['iron']:,} | 🪵 {cost['wood']:,}\n\n"
        text += f"⏱ زمان (۱۰۰۰ واحد): {int(time_1000)} دقیقه"
    else:
        if current_level >= MAX_UNIT_LEVEL:
            text += "✨ این یگان به حداکثر لول رسیده است."
        elif current_count == 0:
            text += "❌ ابتدا این یگان را آموزش بده تا بتوانی ارتقا دهی."
        else:
            cost = get_upgrade_cost(unit_id, current_level)
            next_stats = get_unit_stats(unit_id, current_level + 1)
            text += f"⬆️ هزینه ارتقا به لول {current_level + 1}:\n🪙 {cost['gold']:,} | 🍖 {cost['food']:,} | ⛏️ {cost['iron']:,} | 🪵 {cost['wood']:,}\n\n"
            text += f"📊 آمار بعد از ارتقا:\nجان: {stats['hp']:,} → {next_stats['hp']:,}\nDPS: {stats['dps']:,} → {next_stats['dps']:,}"

    kb = types.InlineKeyboardMarkup(row_width=1)
    if mode == "train":
        kb.add(types.InlineKeyboardButton("🎓 انتخاب تعداد آموزش", callback_data=f"army_trainamt_{unit_id}"))
    else:
        if current_level < MAX_UNIT_LEVEL and current_count > 0:
            kb.add(types.InlineKeyboardButton("⬆️ تایید ارتقا", callback_data=f"army_do_upgrade_{unit_id}"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت", callback_data=f"army_cat_{mode}_{unit['category']}"))

    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except Exception:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_train_amounts(chat_id, user_id, unit_id, msg_id=None):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level FROM user_army WHERE user_id=? AND unit_id=?", (user_id, unit_id))
    row = c.fetchone()
    conn.close()
    unit_level = row[0] if row else 1
    text = f"<b>🎓 آموزش {unit['name']}</b>\nلول: {unit_level}/{MAX_UNIT_LEVEL}\n\nتعداد مورد نظر رو انتخاب کن:"
    kb = types.InlineKeyboardMarkup(row_width=2)
    for amt in [1000, 2500, 5000, 10000]:
        kb.add(types.InlineKeyboardButton(f"{amt:,}", callback_data=f"army_train_{unit_id}_{amt}"))
    kb.add(types.InlineKeyboardButton("🔢 حداکثر ممکن", callback_data=f"army_trainmax_{unit_id}"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت", callback_data=f"army_unit_train_{unit_id}"))
    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except Exception:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_marriage(chat_id, user_id):
    player = get_player(user_id)
    if not player:
        return
    m = get_marriage(user_id)
    unpaid = get_unpaid_dowry(user_id)
    text = "<b>💍 سیستم ازدواج سلطنتی</b>\n\n"
    kb = types.InlineKeyboardMarkup(row_width=2)
    if unpaid > 0:
        text += f"⚠️ شما {unpaid:,} طلا مهریه پرداخت نشده دارید!\n\n"
        kb.add(types.InlineKeyboardButton("💸 پرداخت مهریه", callback_data="dowry_pay_menu"))
    if m and m[3] == "married":
        spouse = get_player(get_spouse_id(user_id))
        text += f"وضعیت: <b>متأهل</b>\nهمسر: <b>{spouse['name']}</b>\nمیزان علاقه: {m[8]}/100\nمهریه: {m[6]:,} طلا"
        kb.add(types.InlineKeyboardButton("❤️ رابطه", callback_data="relation_menu"))
        kb.add(types.InlineKeyboardButton("👶 فرزندان", callback_data="my_children"))
        kb.add(types.InlineKeyboardButton("💔 طلاق", callback_data="divorce_menu"))
    elif m and m[3] == "widow":
        text += "وضعیت: <b>بیوه</b>"
        kb.add(types.InlineKeyboardButton("💌 ازدواج مجدد", callback_data="propose_info"))
    else:
        text += "وضعیت: <b>مجرد</b>\n\nبرای پیشنهاد، روی پیام طرف <b>ریپلای</b> کن و بنویس <code>ازدواج</code>"
        kb.add(types.InlineKeyboardButton("📜 قوانین", callback_data="marriage_rules"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
    bot.send_message(chat_id, text, reply_markup=kb)
    
# ============================================================
# بخش 7: هندلر Start و ثبت‌نام
# ============================================================
@bot.message_handler(commands=['start', 'menu'])
def start_handler(message):
    user_id = message.from_user.id
    player = get_player(user_id)
    if not player:
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(types.InlineKeyboardButton("👨 مرد", callback_data="gender_male"), types.InlineKeyboardButton("👩 زن", callback_data="gender_female"))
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
        "user_id": user_id, "username": call.from_user.username, "name": name, "gender": gender,
        "realm": realm, "level": 1, "xp": 0, "gold": 5000, "wood": 5000, "stone": 3000,
        "food": 8000, "gem": 30, "silk": 10, "iron": 12000, "horse": 0, "science": 0,
        "population": 100, "castle_level": 1, "last_collect": datetime.now().isoformat(),
        "last_relation": None, "divorce_date": None, "created_at": datetime.now().isoformat(),
        "last_hourly_income": datetime.now().isoformat(),
    }
    save_player(player)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    for b_id in BUILDINGS.keys():
        c.execute("INSERT INTO buildings (user_id, building_id, level, last_collect) VALUES (?, ?, 1, ?)",
                  (user_id, b_id, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    bot.edit_message_text(f"✅ ثبت‌نام کامل شد!\nجنسیت: {'مرد' if gender == 'male' else 'زن'}\nقلمرو: <b>{REALMS[realm]['name']}</b>", call.message.chat.id, call.message.message_id)
    bot.send_message(call.message.chat.id, "منوی اصلی آماده است:", reply_markup=main_inline_menu())

# ============================================================
# بخش 8: کال‌بک‌های منو و ساختمان
# ============================================================
@bot.callback_query_handler(func=lambda c: c.data.startswith("menu_"))
def cb_main_menu(call):
    action = call.data.replace("menu_", "")
    if action == "economy":
        show_economy(call.message.chat.id, call.from_user.id, call.message.message_id)
    elif action == "build":
        show_build_menu(call.message.chat.id, call.from_user.id, call.message.message_id)
    elif action == "army":
        show_army_menu(call.message.chat.id, call.from_user.id, call.message.message_id)
    elif action == "marriage":
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass
        show_marriage(call.message.chat.id, call.from_user.id)
    elif action == "banoo_salar":
        text = "👸 <b>بانو سالار</b>\n\nعلی سگ همه دخترا هست 🐶"
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)
    elif action == "back":
        bot.edit_message_text("🏰 <b>منوی اصلی شاهان پارس</b>\n\nیک گزینه را انتخاب کنید:", call.message.chat.id, call.message.message_id, reply_markup=main_inline_menu())

@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_manage_"))
def cb_manage(call):
    show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_manage_", ""))

@bot.callback_query_handler(func=lambda c: c.data.startswith("bldg_upgrade_"))
def cb_upgrade(call):
    success, msg = upgrade_building(call.from_user.id, call.data.replace("bldg_upgrade_", ""))
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success:
        try:
            show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_upgrade_", ""))
        except Exception:
            show_upgrade_menu(call.message.chat.id, call.from_user.id)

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
        try:
            show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_collect_", ""))
        except Exception:
            pass

@bot.callback_query_handler(func=lambda c: c.data == "noop")
def cb_noop(call):
    bot.answer_callback_query(call.id)

# ============================================================
# بخش 8.5: کال‌بک‌های ارتش
# ============================================================
@bot.callback_query_handler(func=lambda c: c.data == "army_view")
def cb_army_view(call):
    complete_finished_trainings(call.from_user.id)
    show_army_view(call.message.chat.id, call.from_user.id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data in ["army_go_train", "army_go_upgrade"])
def cb_army_mode(call):
    mode = "train" if call.data == "army_go_train" else "upgrade"
    show_army_categories(call.message.chat.id, call.from_user.id, mode, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_cat_"))
def cb_army_cat(call):
    parts = call.data.replace("army_cat_", "").split("_", 1)
    if len(parts) < 2:
        return
    mode, category = parts[0], parts[1]
    show_army_category(call.message.chat.id, call.from_user.id, mode, category, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_unit_"))
def cb_army_unit(call):
    parts = call.data.replace("army_unit_", "").split("_", 1)
    if len(parts) < 2:
        return
    mode, unit_id = parts[0], parts[1]
    show_unit_detail(call.message.chat.id, call.from_user.id, mode, unit_id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_trainamt_"))
def cb_army_trainamt(call):
    unit_id = call.data.replace("army_trainamt_", "")
    show_train_amounts(call.message.chat.id, call.from_user.id, unit_id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_train_"))
def cb_army_train(call):
    parts = call.data.replace("army_train_", "").split("_")
    if len(parts) < 2:
        return
    unit_id, amount = parts[0], int(parts[1])
    success, msg = start_training(call.from_user.id, unit_id, amount)
    bot.answer_callback_query(call.id, msg, show_alert=True)
    if success:
        show_unit_detail(call.message.chat.id, call.from_user.id, "train", unit_id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_trainmax_"))
def cb_army_trainmax(call):
    unit_id = call.data.replace("army_trainmax_", "")
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return
    player = get_player(call.from_user.id)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT level FROM user_army WHERE user_id=? AND unit_id=?", (call.from_user.id, unit_id))
    row = c.fetchone()
    conn.close()
    unit_level = row[0] if row else 1
    one_cost = get_train_cost(unit_id, unit_level, 1)
    limits = []
    if one_cost["gold"] > 0:
        limits.append(player.get("gold", 0) // one_cost["gold"])
    if one_cost["food"] > 0:
        limits.append(player.get("food", 0) // one_cost["food"])
    if one_cost["iron"] > 0:
        limits.append(player.get("iron", 0) // one_cost["iron"])
    if one_cost["wood"] > 0:
        limits.append(player.get("wood", 0) // one_cost["wood"])
    max_amount = min(limits) if limits else 0
    if max_amount <= 0:
        return bot.answer_callback_query(call.id, "❌ منابع کافی برای حتی ۱ واحد نیست", show_alert=True)
    if max_amount > 100000:
        max_amount = 100000
    success, msg = start_training(call.from_user.id, unit_id, max_amount)
    bot.answer_callback_query(call.id, msg, show_alert=True)
    if success:
        show_unit_detail(call.message.chat.id, call.from_user.id, "train", unit_id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_do_upgrade_"))
def cb_army_do_upgrade(call):
    unit_id = call.data.replace("army_do_upgrade_", "")
    success, msg = upgrade_unit(call.from_user.id, unit_id)
    bot.answer_callback_query(call.id, msg, show_alert=not success)
    if success:
        show_unit_detail(call.message.chat.id, call.from_user.id, "upgrade", unit_id, call.message.message_id)
        
# ============================================================
# بخش 9: سیستم ازدواج
# ============================================================
def send_marriage_proposal(proposer_id, target_id, dowry):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)",
              (proposer_id, target_id, datetime.now().isoformat(), dowry))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"),
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}"),
    )
    try:
        bot.send_message(target_id, f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{dowry:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except Exception:
        pass
    return marriage_id

@bot.message_handler(func=lambda m: m.reply_to_message and m.text and m.text.strip().startswith("ازدواج"))
def propose_by_reply(message):
    user_id = message.from_user.id
    target_id = message.reply_to_message.from_user.id
    if user_id == target_id:
        return bot.reply_to(message, "نمی‌تونی به خودت پیشنهاد بدی!")
    if not can_marry_again(user_id):
        return bot.reply_to(message, "❌ هنوز در زمان عده هستی (۱ روز بعد از طلاق).")
    if get_pending_proposal(user_id):
        return bot.reply_to(message, "❌ شما یک پیشنهاد در انتظار پاسخ دارید.")
    if get_pending_proposal(target_id):
        return bot.reply_to(message, "❌ طرف مقابل یک پیشنهاد در انتظار پاسخ دارد.")
    if get_marriage(user_id) or get_marriage(target_id):
        return bot.reply_to(message, "❌ یکی از طرفین متأهل است.")
    unpaid = get_unpaid_dowry(user_id)
    if unpaid > 0:
        return bot.reply_to(message, f"❌ شما {unpaid:,} طلا مهریه پرداخت نشده دارید! ابتدا آن را پرداخت کنید.")
    parts = message.text.strip().split()
    if len(parts) > 1 and parts[1].isdigit():
        dowry = int(parts[1])
        send_marriage_proposal(user_id, target_id, dowry)
        bot.reply_to(message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")
        return
    kb = types.InlineKeyboardMarkup(row_width=2)
    amounts = [10000, 50000, 100000, 200000, 500000]
    for amount in amounts:
        kb.add(types.InlineKeyboardButton(f"{amount:,} طلا", callback_data=f"dowry_select_{target_id}_{amount}"))
    kb.add(types.InlineKeyboardButton("✍️ مبلغ دلخواه", callback_data=f"dowry_custom_{target_id}"))
    bot.reply_to(message, "💍 <b>لطفاً مبلغ مهریه را انتخاب کنید:</b>", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_select_"))
def cb_dowry_select(call):
    parts = call.data.split("_")
    target_id = int(parts[2])
    amount = int(parts[3])
    send_marriage_proposal(call.from_user.id, target_id, amount)
    bot.edit_message_text(f"✅ پیشنهاد با مهریه {amount:,} طلا ارسال شد.", call.message.chat.id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_custom_"))
def cb_dowry_custom(call):
    target_id = int(call.data.split("_")[2])
    msg = bot.send_message(call.message.chat.id, "✍️ لطفاً مبلغ مهریه را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
    bot.register_next_step_handler(msg, process_custom_dowry, target_id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass

def process_custom_dowry(message, target_id):
    if not message.text or not message.text.strip().isdigit():
        return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    dowry = int(message.text.strip())
    if dowry < 1000:
        return bot.reply_to(message, "❌ مهریه نمی‌تواند کمتر از ۱۰۰۰ طلا باشد.")
    send_marriage_proposal(message.from_user.id, target_id, dowry)
    bot.reply_to(message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")

@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_"))
def cb_propose(call):
    parts = call.data.split("_")
    action = parts[1]
    m_id = int(parts[-1])
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT husband_id, wife_id, status, dowry_gold FROM marriages WHERE id=?", (m_id,))
    row = c.fetchone()
    if not row or row[2] != "pending":
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد منقضی شده است.", show_alert=True)
    husband_id, wife_id, _, dowry = row
    if action == "accept":
        if get_marriage(husband_id) or get_marriage(wife_id):
            c.execute("UPDATE marriages SET status='cancelled' WHERE id=?", (m_id,))
            conn.commit()
            conn.close()
            return bot.answer_callback_query(call.id, "یکی از طرفین قبلاً متأهل شده", show_alert=True)
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        conn.commit()
        conn.close()
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
        try:
            bot.send_message(husband_id, f"🎉 پیشنهاد شما قبول شد! شما با مهریه {dowry:,} طلا ازدواج کردید.")
        except Exception:
            pass
    elif action == "reject":
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        conn.commit()
        conn.close()
        bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
        try:
            bot.send_message(husband_id, "❌ پیشنهاد ازدواج شما رد شد.")
        except Exception:
            pass
    elif action == "negotiate":
        conn.close()
        msg = bot.send_message(wife_id, "🤝 لطفاً مبلغ مهریه جدید را به عدد بنویسید:", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, process_negotiation, m_id, husband_id, wife_id)

def process_negotiation(message, m_id, husband_id, wife_id):
    if not message.text or not message.text.strip().isdigit():
        return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    new_dowry = int(message.text.strip())
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE marriages SET dowry_gold=? WHERE id=?", (new_dowry, m_id))
    conn.commit()
    conn.close()
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{m_id}"),
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{m_id}"),
    )
    bot.send_message(wife_id, "پیشنهاد جدید ارسال شد.")
    try:
        bot.send_message(husband_id, f"🤝 طرف مقابل با مهریه {new_dowry:,} طلا موافقت کرد.\nآیا قبول می‌کنید؟", reply_markup=kb)
    except Exception:
        pass

@bot.callback_query_handler(func=lambda c: c.data == "relation_menu")
def relation_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("❤️ رابطه با پیشگیری", callback_data="relation_safe"),
        types.InlineKeyboardButton("💕 رابطه بدون پیشگیری", callback_data="relation_risk"),
        types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"),
    )
    bot.edit_message_text("نوع رابطه را انتخاب کنید:", call.message.chat.id, call.message.message_id, reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data in ["relation_safe", "relation_risk"])
def do_relation(call):
    user_id = call.from_user.id
    spouse_id = get_spouse_id(user_id)
    if not spouse_id:
        return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)
    m = get_marriage(user_id)
    last_rel = m[9]
    if last_rel:
        try:
            if (datetime.now() - datetime.fromisoformat(last_rel)).total_seconds() < 3600:
                return bot.answer_callback_query(call.id, "⏳ باید ۱ ساعت از رابطه قبلی بگذرد!", show_alert=True)
        except Exception:
            pass
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM children WHERE father_id=? AND mother_id=?", (m[1], m[2]))
    child_count = c.fetchone()[0]
    love = m[8] or 50
    new_love = min(100, love + random.randint(4, 9))
    c.execute("UPDATE marriages SET love_level=?, last_relation=? WHERE id=?", (new_love, datetime.now().isoformat(), m[0]))
    c.execute("UPDATE players SET last_relation=? WHERE user_id IN (?, ?)", (datetime.now().isoformat(), user_id, spouse_id))
    text = f"❤️ رابطه انجام شد!\nعلاقه: {love} → <b>{new_love}</b>"
    if call.data == "relation_risk" and new_love >= 55 and child_count < 6 and random.random() < 0.28:
        gender = random.choice(["پسر", "دختر"])
        talent = random.choice(["نظامی", "اقتصادی", "دیپلماتیک", "علمی", "شجاع"])
        c.execute("INSERT INTO children (father_id, mother_id, name, gender, birth_date, talent, custody) VALUES (?, ?, ?, ?, ?, ?, 'mother')",
                  (m[1], m[2], f"فرزند {gender}", gender, datetime.now().isoformat(), talent))
        text += f"\n\n🎉 <b>فرزند جدید متولد شد!</b>\nجنسیت: {gender}\nاستعداد: {talent}"
    conn.commit()
    conn.close()
    bot.answer_callback_query(call.id, "رابطه ثبت شد")
    bot.send_message(call.message.chat.id, text)

@bot.callback_query_handler(func=lambda c: c.data == "my_children")
def show_children(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m:
        return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name, gender, talent, birth_date FROM children WHERE father_id=? AND mother_id=?", (m[1], m[2]))
    rows = c.fetchall()
    conn.close()
    if not rows:
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"))
        return bot.edit_message_text("👶 شما هنوز فرزندی ندارید.", call.message.chat.id, call.message.message_id, reply_markup=kb)
    text = "<b>👶 لیست فرزندان شما:</b>\n\n"
    for r in rows:
        age_days = (datetime.now() - datetime.fromisoformat(r[3])).days
        age_years = age_days // 365
        custody = "مادر" if age_years < 7 else "پدر/مادر"
        text += f"• {r[0]} ({r[1]}) | سن: {age_years} سال\n   استعداد: {r[2]} | حضانت: {custody}\n"
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"))
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "divorce_menu")
def divorce_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("بله، طلاق می‌خواهم", callback_data="confirm_divorce"),
        types.InlineKeyboardButton("انصراف", callback_data="menu_marriage"),
    )
    bot.send_message(call.message.chat.id, "⚠️ آیا مطمئن هستید؟\nبا طلاق، مرد باید مهریه را بپردازد.", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "confirm_divorce")
def confirm_divorce(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m:
        return
    husband_id, wife_id, dowry = m[1], m[2], m[6] or 0
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE marriages SET status='divorced' WHERE id=?", (m[0],))
    c.execute("UPDATE players SET divorce_date=? WHERE user_id IN (?, ?)", (datetime.now().isoformat(), husband_id, wife_id))
    conn.commit()
    conn.close()
    bot.edit_message_text(f"💔 طلاق ثبت شد.\nمرد باید {dowry:,} طلا مهریه بدهد.", call.message.chat.id, call.message.message_id)
    try:
        bot.send_message(wife_id, f"💔 همسر شما طلاق داد.\nاو باید {dowry:,} طلا مهریه بدهد.")
    except Exception:
        pass

def get_dowry_keyboard(amount, total_unpaid):
    kb = types.InlineKeyboardMarkup(row_width=3)
    kb.row(
        types.InlineKeyboardButton("➖ 10k", callback_data=f"dowry_adjust_{amount}_minus"),
        types.InlineKeyboardButton(f"{amount:,} طلا", callback_data="dowry_noop"),
        types.InlineKeyboardButton("➕ 10k", callback_data=f"dowry_adjust_{amount}_plus"),
    )
    kb.add(types.InlineKeyboardButton("✅ تایید و پرداخت", callback_data=f"dowry_confirm_{amount}"))
    kb.add(types.InlineKeyboardButton("🔙 انصراف", callback_data="menu_marriage"))
    return kb

@bot.callback_query_handler(func=lambda c: c.data == "dowry_pay_menu")
def dowry_pay_menu(call):
    total_unpaid = get_unpaid_dowry(call.from_user.id)
    if total_unpaid <= 0:
        return bot.answer_callback_query(call.id, "شما هیچ مهریه پرداخت نشده‌ای ندارید.", show_alert=True)
    initial_amount = min(10000, total_unpaid)
    text = f"💸 <b>پرداخت مهریه</b>\n\nکل بدهی شما: <b>{total_unpaid:,} طلا</b>\nمبلغ انتخابی: <b>{initial_amount:,} طلا</b>"
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=get_dowry_keyboard(initial_amount, total_unpaid))

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_adjust_"))
def adjust_dowry(call):
    parts = call.data.split("_")
    current_amount = int(parts[2])
    action = parts[3]
    total_unpaid = get_unpaid_dowry(call.from_user.id)
    new_amount = current_amount + 10000 if action == "plus" else current_amount - 10000
    new_amount = max(0, min(new_amount, total_unpaid))
    text = f"💸 <b>پرداخت مهریه</b>\n\nکل بدهی شما: <b>{total_unpaid:,} طلا</b>\nمبلغ انتخابی: <b>{new_amount:,} طلا</b>"
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=get_dowry_keyboard(new_amount, total_unpaid))

@bot.callback_query_handler(func=lambda c: c.data == "dowry_noop")
def dowry_noop(call):
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_confirm_"))
def confirm_dowry_payment(call):
    amount_to_pay = int(call.data.split("_")[2])
    user_id = call.from_user.id
    player = get_player(user_id)
    if amount_to_pay <= 0:
        return bot.answer_callback_query(call.id, "مبلغ نامعتبر است.", show_alert=True)
    if player["gold"] < amount_to_pay:
        return bot.answer_callback_query(call.id, f"❌ شما {amount_to_pay:,} طلا ندارید!", show_alert=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE players SET gold = gold - ? WHERE user_id=?", (amount_to_pay, user_id))
    remaining_payment = amount_to_pay
    c.execute("SELECT id, wife_id, dowry_gold FROM marriages WHERE husband_id=? AND status='divorced' AND dowry_paid=0 ORDER BY id ASC", (user_id,))
    debts = c.fetchall()
    for debt_id, wife_id, debt_amount in debts:
        if remaining_payment <= 0:
            break
        if remaining_payment >= debt_amount:
            c.execute("UPDATE marriages SET dowry_paid=1, dowry_gold=0 WHERE id=?", (debt_id,))
            c.execute("UPDATE players SET gold = gold + ? WHERE user_id=?", (debt_amount, wife_id))
            remaining_payment -= debt_amount
        else:
            c.execute("UPDATE marriages SET dowry_gold = dowry_gold - ? WHERE id=?", (remaining_payment, debt_id))
            c.execute("UPDATE players SET gold = gold + ? WHERE user_id=?", (remaining_payment, wife_id))
            remaining_payment = 0
    conn.commit()
    conn.close()
    bot.answer_callback_query(call.id, f"✅ مبلغ {amount_to_pay:,} طلا پرداخت شد!")
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    show_marriage(call.message.chat.id, user_id)
    
# ============================================================
# بخش 10: سایر کال‌بک‌ها و دیسپچر مرکزی
# ============================================================
# این کال‌بک باید حتماً آخرین کال‌بک باشد
@bot.callback_query_handler(func=lambda c: True)
def other_callbacks(call):
    if call.data == "cancel":
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass
    elif call.data == "marriage_rules":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "<b>📜 قوانین ازدواج</b>\n\n• عده ۱ روزه بعد از طلاق\n• فاصله ۱ ساعت بین هر رابطه\n• حداکثر ۶ فرزند\n• مهریه با توافق تعیین می‌شود\n• فرزندان زیر ۷ سال با مادر و بالای ۷ سال با پدر/مادر هستند.\n• هر ۲۴ ساعت، فرزندان ۱ سال بزرگ‌تر می‌شوند.")
    else:
        bot.answer_callback_query(call.id, "⏳ این بخش به زودی...")

COMMAND_ROUTES = {
    "start": start_handler,
    "menu": start_handler,
    "economy": lambda m: show_economy(m.chat.id, m.from_user.id),
    "castle": lambda m: show_economy(m.chat.id, m.from_user.id),
    "status": lambda m: show_economy(m.chat.id, m.from_user.id),
    "build": lambda m: show_build_menu(m.chat.id, m.from_user.id),
    "upgrade": lambda m: show_upgrade_menu(m.chat.id, m.from_user.id),
    "marriage": lambda m: show_marriage(m.chat.id, m.from_user.id),
    "army": lambda m: show_army_menu(m.chat.id, m.from_user.id),
}

PERSIAN_ALIASES = {
    "استارت": "start", "شروع": "start", "منو": "menu", "منابع": "economy",
    "اقتصاد": "economy", "قلعه": "castle", "قلعه من": "castle", "ازدواج": "marriage",
    "وضعیت": "status", "وضعیت من": "status", "ساخت": "build", "ساخت و ساز": "build",
    "ارتقا": "upgrade", "ارتقا ساخت و ساز": "upgrade", "ارتش": "army",
    "سپاه": "army", "نظامی": "army",
}

@bot.message_handler(func=lambda m: m.text and not m.reply_to_message)
def dispatcher(message):
    text = message.text.strip()
    key = text[1:].split("@")[0].split(" ")[0].lower() if text.startswith("/") else PERSIAN_ALIASES.get(text)
    if key in COMMAND_ROUTES:
        COMMAND_ROUTES[key](message)

# ============================================================
# بخش 11: اجرای نهایی
# ============================================================
if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    init_db()
    print("🤖 Bot is running...")
    bot.infinity_polling()
