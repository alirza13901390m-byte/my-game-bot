# ============================================================
# bot.py — شاهان پارس (نسخه نهایی + سیستم ارتش پیشرفته)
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
# بخش ۲: داده‌های بازی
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

# ساختمون‌ها (هزینه‌ها فقط طلا، ضریب ۱.۷۵، معدن طلا ۱۰۰ هزار، بقیه ۷۵ هزار)
BUILDINGS = {
    "gold_mine": {"name": "🪙 معدن طلا", "max_level": 10, "base_production": {"gold": 100}, "upgrade_cost": {"gold": 100000}, "cost_multiplier": 1.75},
    "farm": {"name": "🌾 مزرعه", "max_level": 10, "base_production": {"food": 50}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
    "lumberjack": {"name": "🪵 چوب‌بری", "max_level": 10, "base_production": {"wood": 30}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
    "quarry": {"name": "⛏️ معدن سنگ", "max_level": 10, "base_production": {"stone": 25}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
    "iron_mine": {"name": "⚒️ معدن آهن", "max_level": 10, "base_production": {"iron": 10}, "upgrade_cost": {"gold": 75000}, "cost_multiplier": 1.75},
}

# ==================== سیستم ارتش ====================
ARMY_UNITS = {
    # ---------- پیاده (Infantry) ----------
    "dilamiyan": {
        "name": "دیلمیان", "category": "infantry", "role": "ترورچی",
        "hp": 900, "dps": 150, "range": "تنگاتنگ", "speed": "سریع", "capacity": 8,
        "special": "+۵۰٪ آسیب به اهداف تنها", "weakness": "کمانداران متمرکز",
        "gold": 8500, "food": 420
    },
    "gards_javdan": {
        "name": "گارد جاویدان", "category": "infantry", "role": "چندکاره",
        "hp": 800, "dps": 90, "range": "تنگاتنگ/متوسط", "speed": "متوسط", "capacity": 8,
        "special": "جابه‌جایی بین شمشیر و کمان در نبرد", "weakness": "هزینه بالا",
        "gold": 12000, "food": 550
    },
    "separabara": {
        "name": "سپارابارا", "category": "infantry", "role": "تانک/پشتیبان",
        "hp": 1200, "dps": 40, "range": "تنگاتنگ", "speed": "کند", "capacity": 5,
        "special": "کمانداران مجاور ۳۰٪ آسیب کمتر می‌گیرند", "weakness": "آسیب منطقه‌ای",
        "gold": 9500, "food": 480
    },
    "kardas": {
        "name": "کارداس‌ها", "category": "infantry", "role": "متعادل",
        "hp": 500, "dps": 70, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 4,
        "special": "هیچ ضعف سختی ندارد", "weakness": "یگان‌های نخبه",
        "gold": 4800, "food": 280
    },
    "mozdor_yonani": {
        "name": "مزدور یونانی", "category": "infantry", "role": "تانک دفاعی",
        "hp": 600, "dps": 45, "range": "تنگاتنگ", "speed": "کند", "capacity": 4,
        "special": "در حالت سکون ۵۰٪ زره بیشتر (فالانکس)", "weakness": "دور زدن",
        "gold": 5200, "food": 300
    },
    "neyzedaran": {
        "name": "نیزه‌داران", "category": "infantry", "role": "ضدسواره",
        "hp": 350, "dps": 40, "range": "کوتاه (۱.۵)", "speed": "کند", "capacity": 3,
        "special": "۳ برابر آسیب به سواره‌نظام", "weakness": "کمانداران",
        "gold": 3200, "food": 180
    },
    "takabara": {
        "name": "تکابارا", "category": "infantry", "role": "چپاولگر",
        "hp": 200, "dps": 60, "range": "تنگاتنگ", "speed": "سریع", "capacity": 2,
        "special": "۲ برابر آسیب به ساختمان‌ها", "weakness": "دفاعیات",
        "gold": 2100, "food": 120
    },
    "payegan": {
        "name": "پایگان", "category": "infantry", "role": "انبوه+سپر",
        "hp": 300, "dps": 35, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 2,
        "special": "۲۰٪ مقاومت در برابر تیر", "weakness": "آسیب منطقه‌ای",
        "gold": 1800, "food": 100
    },
    "pedti": {
        "name": "پدتی", "category": "infantry", "role": "انبوه",
        "hp": 120, "dps": 20, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 1,
        "special": "ارزان و سریع آموزش", "weakness": "همه‌چیز",
        "gold": 650, "food": 45
    },
    "dehghani": {
        "name": "دهقانی", "category": "infantry", "role": "انبوه",
        "hp": 60, "dps": 12, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 1,
        "special": "+۱۰٪ DPS به ازای هر ۱۰ دهقانی مجاور", "weakness": "آسیب منطقه‌ای",
        "gold": 280, "food": 25
    },

    # ---------- سواره (Cavalry) ----------
    "savare_javdan": {
        "name": "سواره‌نظام جاویدان", "category": "cavalry", "role": "ابرسنگین",
        "hp": 1800, "dps": 220, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 15,
        "special": "یک بار با ۵۰٪ جان احیا می‌شود", "weakness": "نیزه‌داران",
        "gold": 28000, "food": 1200
    },
    "poshtiban_gard": {
        "name": "پشتیگبان گارد سلطنتی", "category": "cavalry", "role": "گارد سلطنتی",
        "hp": 1000, "dps": 180, "range": "تنگاتنگ", "speed": "سریع", "capacity": 10,
        "special": "+۵۰٪ آسیب به قهرمانان دشمن", "weakness": "نیزه‌داران",
        "gold": 18500, "food": 850
    },
    "asvaran": {
        "name": "اسواران", "category": "cavalry", "role": "سواره سنگین",
        "hp": 1100, "dps": 140, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 8,
        "special": "۲۵٪ مقاومت در برابر تیر", "weakness": "نیزه‌داران",
        "gold": 14500, "food": 700
    },
    "katafrakt": {
        "name": "کاتافراکت اشکانی", "category": "cavalry", "role": "ضربه‌زن",
        "hp": 900, "dps": 110, "range": "تنگاتنگ", "speed": "کند", "capacity": 8,
        "special": "حمله اول ۳ برابر آسیب (Charge)", "weakness": "نیزه‌داران",
        "gold": 12500, "food": 620
    },
    "fil_jangi": {
        "name": "فیل جنگی", "category": "cavalry", "role": "تانک متحرک",
        "hp": 3500, "dps": 70, "range": "تنگاتنگ (AoE)", "speed": "خیلی کند", "capacity": 15,
        "special": "آسیب منطقه‌ای + حمل ۲ کماندار", "weakness": "نیزه‌داران (۳ برابر)",
        "gold": 45000, "food": 1800
    },
    "savare_khishavandan": {
        "name": "سواره‌نظام خویشاوندان", "category": "cavalry", "role": "نخبه",
        "hp": 650, "dps": 100, "range": "تنگاتنگ", "speed": "سریع", "capacity": 6,
        "special": "مصون از ترس (روحیه ثابت)", "weakness": "نیزه‌داران",
        "gold": 7800, "food": 420
    },
    "azadegan": {
        "name": "آزادگان", "category": "cavalry", "role": "پشتیبان",
        "hp": 500, "dps": 80, "range": "تنگاتنگ", "speed": "متوسط", "capacity": 4,
        "special": "+۱۵٪ روحیه به یگان‌های مجاور", "weakness": "نیزه‌داران",
        "gold": 5500, "food": 320
    },
    "savare_lakhmi": {
        "name": "سواره‌نظام لخمی", "category": "cavalry", "role": "چپاولگر",
        "hp": 350, "dps": 60, "range": "تنگاتنگ", "speed": "سریع", "capacity": 3,
        "special": "+۳۰٪ سرعت در بیابان", "weakness": "نیزه‌داران",
        "gold": 3800, "food": 210
    },
    "savare_saka": {
        "name": "سواره‌نظام سکا", "category": "cavalry", "role": "کماندار سواره",
        "hp": 280, "dps": 55, "range": "کوتاه (۳)", "speed": "سریع", "capacity": 3,
        "special": "در حال حرکت شلیک می‌کند", "weakness": "نیزه‌داران",
        "gold": 3200, "food": 180
    },
    "savare_sabok": {
        "name": "سواره‌نظام سبک", "category": "cavalry", "role": "پیشاهنگ",
        "hp": 180, "dps": 30, "range": "تنگاتنگ", "speed": "خیلی سریع", "capacity": 2,
        "special": "تله‌ها را آشکار می‌کند + ۵۰٪ سرعت", "weakness": "نیزه‌داران",
        "gold": 1900, "food": 110
    },

    # ---------- کماندار (Archer) ----------
    "kamandar_saka": {
        "name": "کمانداران سکا", "category": "archer", "role": "کماندار نخبه",
        "hp": 400, "dps": 130, "range": "بلند (۸)", "speed": "سریع", "capacity": 6,
        "special": "+۵۰٪ آسیب به اهداف پرنده/وحوش", "weakness": "سواره سنگین",
        "gold": 9800, "food": 480
    },
    "kamandar_javdan": {
        "name": "کمانداران جاویدان", "category": "archer", "role": "کماندار نخبه",
        "hp": 250, "dps": 100, "range": "بلند (۸)", "speed": "متوسط", "capacity": 5,
        "special": "+۲۰٪ DPS به ازای هر جاویدان مجاور", "weakness": "آسیب منطقه‌ای",
        "gold": 8500, "food": 420
    },
    "kamandar_parti": {
        "name": "کمانداران سواره پارتی", "category": "archer", "role": "جنگ و گریز",
        "hp": 350, "dps": 90, "range": "بلند (۷)", "speed": "خیلی سریع", "capacity": 5,
        "special": "در حال عقب‌نشینی شلیک می‌کند", "weakness": "نیزه‌داران",
        "gold": 9200, "food": 450
    },
    "kamandar_sasani_savare": {
        "name": "کمانداران سواره ساسانی", "category": "archer", "role": "کماندار متحرک",
        "hp": 300, "dps": 70, "range": "بلند (۷)", "speed": "سریع", "capacity": 4,
        "special": "حرکت + شلیک همزمان", "weakness": "نیزه‌داران",
        "gold": 6800, "food": 350
    },
    "kamandar_separabara": {
        "name": "کمانداران سپارابارا", "category": "archer", "role": "محافظت‌شده",
        "hp": 150, "dps": 65, "range": "بلند (۷)", "speed": "کند", "capacity": 3,
        "special": "۴۰٪ آسیب کمتر از تیر دشمن", "weakness": "سواره",
        "gold": 4200, "food": 240
    },
    "kamandar_sasani_piyade": {
        "name": "کمانداران پیاده ساسانی", "category": "archer", "role": "کماندار دفاعی",
        "hp": 180, "dps": 60, "range": "بلند (۷)", "speed": "کند", "capacity": 3,
        "special": "+۳۰٪ DPS در دفاع از قلعه", "weakness": "سواره",
        "gold": 3800, "food": 220
    },
    "kamandar_parsi": {
        "name": "کمانداران پارسی", "category": "archer", "role": "استاندارد",
        "hp": 120, "dps": 55, "range": "بلند (۷)", "speed": "متوسط", "capacity": 2,
        "special": "کمان ترکیبی: +۱ برد", "weakness": "سواره",
        "gold": 2800, "food": 160
    },
    "kamandar_mad": {
        "name": "کمانداران ماد", "category": "archer", "role": "استاندارد",
        "hp": 90, "dps": 40, "range": "متوسط (۵)", "speed": "متوسط", "capacity": 2,
        "special": "ارزان و کارآمد", "weakness": "سواره",
        "gold": 1600, "food": 95
    },
    "kamandar_mozdor": {
        "name": "کمانداران مزدور", "category": "archer", "role": "ارزان",
        "hp": 70, "dps": 35, "range": "متوسط (۵)", "speed": "متوسط", "capacity": 1,
        "special": "هزینه کم", "weakness": "روحیه پایین",
        "gold": 950, "food": 60
    },
    "kamandar_elami": {
        "name": "کمانداران ایلامی", "category": "archer", "role": "پایه",
        "hp": 60, "dps": 25, "range": "متوسط (۵)", "speed": "متوسط", "capacity": 1,
        "special": "ارزان‌ترین کماندار", "weakness": "همه‌چیز",
        "gold": 480, "food": 35
    },

    # ---------- محاصره (Siege) ----------
    "manjaniq": {
        "name": "منجنیق", "category": "siege", "role": "محاصره سنگین",
        "hp": 600, "dps": 280, "range": "خیلی بلند (۱۰)", "speed": "خیلی کند", "capacity": 12,
        "special": "بالاترین برد و آسیب منطقه‌ای", "weakness": "سواره سریع",
        "gold": 22000, "food": 900
    },
    "borj_mohasere": {
        "name": "برج محاصره", "category": "siege", "role": "حمل سرباز",
        "hp": 1500, "dps": 0, "range": "—", "speed": "خیلی کند", "capacity": 10,
        "special": "۱۰ سرباز را از روی دیوار عبور می‌دهد", "weakness": "آتش مدافعان",
        "gold": 18500, "food": 750
    },
    "dezhkub": {
        "name": "دژکوب", "category": "siege", "role": "دیوارشکن",
        "hp": 750, "dps": 180, "range": "تنگاتنگ", "speed": "کند", "capacity": 8,
        "special": "۱۰ برابر آسیب به دیوار", "weakness": "سواره",
        "gold": 14500, "food": 680
    },
    "kaman_gav": {
        "name": "کمان گاو", "category": "siege", "role": "محاصره سنگین",
        "hp": 500, "dps": 140, "range": "بلند (۸)", "speed": "کند", "capacity": 6,
        "special": "بالاترین آسیب تک‌هدف", "weakness": "کندی",
        "gold": 11000, "food": 520
    },
    "kaman_charkh": {
        "name": "کمان چرخ", "category": "siege", "role": "ضدسرباز",
        "hp": 280, "dps": 110, "range": "بلند (۷)", "speed": "متوسط", "capacity": 5,
        "special": "به ۳ هدف همزمان آسیب می‌زند", "weakness": "ساختمان‌ها",
        "gold": 7800, "food": 380
    },
    "arrade": {
        "name": "عراده", "category": "siege", "role": "محاصره سبک",
        "hp": 380, "dps": 85, "range": "بلند (۷)", "speed": "متوسط", "capacity": 4,
        "special": "تعادل خوب سرعت و آسیب", "weakness": "آسیب کم",
        "gold": 6200, "food": 310
    },
    "parir": {
        "name": "پریر", "category": "siege", "role": "محاصره اولیه",
        "hp": 350, "dps": 70, "range": "بلند (۷)", "speed": "کند", "capacity": 5,
        "special": "ارزان", "weakness": "برد کم",
        "gold": 4800, "food": 250
    },
    "koshkanjir": {
        "name": "کوشکنجیر", "category": "siege", "role": "محاصره تخصصی",
        "hp": 220, "dps": 45, "range": "متوسط (۵)", "speed": "سریع", "capacity": 3,
        "special": "ضدساختمان ارزان", "weakness": "آسیب کم",
        "gold": 2900, "food": 160
    },
    "sang_andaz": {
        "name": "سنگ‌انداز", "category": "siege", "role": "محاصره پایه",
        "hp": 180, "dps": 35, "range": "متوسط (۵)", "speed": "سریع", "capacity": 3,
        "special": "ارزان‌ترین محاصره", "weakness": "ضعیف",
        "gold": 1600, "food": 95
    },
    "fil_sokoy_partab": {
        "name": "فیل جنگی (سکوی پرتاب)", "category": "siege", "role": "برج متحرک",
        "hp": 3500, "dps": 70, "range": "تنگاتنگ", "speed": "خیلی کند", "capacity": 15,
        "special": "حمل ۲ کماندار + تانک", "weakness": "نیزه‌داران",
        "gold": 48000, "food": 1900
    },
}

ARMY_CATEGORIES = {
    "infantry": {"name": "پیاده", "emoji": "⚔️"},
    "cavalry":  {"name": "سواره", "emoji": "🐎"},
    "archer":   {"name": "کماندار", "emoji": "🏹"},
    "siege":    {"name": "محاصره", "emoji": "🏰"},
}

TRAIN_TIME_MINUTES = 10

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
        love_level INTEGER DEFAULT 50, last_relation TEXT, dowry_paid INTEGER DEFAULT 0
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS children (
        id INTEGER PRIMARY KEY AUTOINCREMENT, father_id INTEGER, mother_id INTEGER, 
        name TEXT, gender TEXT, birth_date TEXT, talent TEXT, custody TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS buildings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, building_id TEXT, 
        level INTEGER DEFAULT 1, last_collect TEXT, UNIQUE(user_id, building_id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS user_army (
        user_id INTEGER,
        unit_id TEXT,
        count INTEGER DEFAULT 0,
        PRIMARY KEY (user_id, unit_id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS army_training (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        unit_id TEXT,
        amount INTEGER DEFAULT 1,
        finish_time TEXT
    )''')

    add_column_if_not_exists(c, "players", "iron", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "horse", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "science", "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "population", "INTEGER DEFAULT 100")
    add_column_if_not_exists(c, "players", "last_hourly_income", "TEXT")
    add_column_if_not_exists(c, "marriages", "dowry_paid", "INTEGER DEFAULT 0")

    conn.commit()
    conn.close()

# ============================================================
# بخش ۴: توابع کمکی اصلی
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

def can_marry_again(user_id):
    p = get_player(user_id)
    if not p or not p.get("divorce_date"): return True
    try:
        return (datetime.now() - datetime.fromisoformat(p["divorce_date"])).total_seconds() >= 86400
    except: return True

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
    try: last = datetime.fromisoformat(bldg_data["last_collect"])
    except: last = datetime.now()
    elapsed_hours = min((datetime.now() - last).total_seconds() / 3600, MAX_ACCUMULATION_HOURS)
    return {res: int(base * bldg_data["level"] * elapsed_hours) for res, base in bldg_info["base_production"].items() if int(base * bldg_data["level"] * elapsed_hours) > 0}

def upgrade_building(user_id, building_id):
    if building_id not in BUILDINGS: return False, "نامعتبر"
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

# ==================== توابع سیستم ارتش ====================
def get_user_army(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT unit_id, count FROM user_army WHERE user_id=? AND count > 0", (user_id,))
    rows = c.fetchall()
    conn.close()
    return {r["unit_id"]: r["count"] for r in rows}

def get_training_queue(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT id, unit_id, amount, finish_time FROM army_training WHERE user_id=?", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def complete_finished_trainings(user_id):
    """یگان‌هایی که زمان آموزششان تمام شده را به ارتش اضافه می‌کند"""
    now = datetime.now()
    queue = get_training_queue(user_id)
    completed = []
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    for item in queue:
        try:
            finish = datetime.fromisoformat(item["finish_time"])
            if now >= finish:
                c.execute('''INSERT INTO user_army (user_id, unit_id, count) VALUES (?, ?, ?)
                             ON CONFLICT(user_id, unit_id) DO UPDATE SET count = count + ?''',
                          (user_id, item["unit_id"], item["amount"], item["amount"]))
                c.execute("DELETE FROM army_training WHERE id=?", (item["id"],))
                completed.append(item)
        except:
            pass

    conn.commit()
    conn.close()
    return completed

def start_training(user_id, unit_id, amount=1):
    unit = ARMY_UNITS.get(unit_id)
    if not unit:
        return False, "یگان نامعتبر"

    player = get_player(user_id)
    if not player:
        return False, "بازیکن یافت نشد"

    total_gold = unit["gold"] * amount
    total_food = unit["food"] * amount

    if player["gold"] < total_gold:
        return False, f"❌ طلای کافی ندارید! نیاز: {total_gold:,}"
    if player["food"] < total_food:
        return False, f"❌ غذای کافی ندارید! نیاز: {total_food:,}"

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE players SET gold = gold - ?, food = food - ? WHERE user_id=?",
              (total_gold, total_food, user_id))

    finish_time = (datetime.now() + timedelta(minutes=TRAIN_TIME_MINUTES)).isoformat()
    c.execute("INSERT INTO army_training (user_id, unit_id, amount, finish_time) VALUES (?, ?, ?, ?)",
              (user_id, unit_id, amount, finish_time))
    conn.commit()
    conn.close()
    return True, f"✅ آموزش {amount}× {unit['name']} شروع شد!\n⏱ زمان باقی‌مانده: {TRAIN_TIME_MINUTES} دقیقه"

# ============================================================
# بخش ۵: کیبوردها
# ============================================================
def main_inline_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🏰 قلعه من", callback_data="menu_castle"),
        types.InlineKeyboardButton("💰 منابع", callback_data="menu_economy"),
        types.InlineKeyboardButton("⚔️ ارتش", callback_data="menu_army"),
        types.InlineKeyboardButton("💍 ازدواج", callback_data="menu_marriage"),
        types.InlineKeyboardButton("📊 وضعیت من", callback_data="menu_status"),
        types.InlineKeyboardButton("👸 بانو سالار", callback_data="menu_banoo_salar"), # 👈 این خط جدید
    )
    return kb

# ============================================================
# بخش ۶: توابع نمایش منوها
# ============================================================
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
    else: bot.send_message(chat_id, text, reply_markup=kb)

def show_build_menu(chat_id, user_id, edit_message_id=None):
    player = get_player(user_id)
    if not player: return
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
        try: bot.edit_message_text(text, chat_id, edit_message_id, reply_markup=kb)
        except: pass
    else: bot.send_message(chat_id, text, reply_markup=kb)

def show_building_details(chat_id, message_id, user_id, building_id):
    if building_id not in BUILDINGS: return
    bldg = BUILDINGS[building_id]
    my_bldg = next((b for b in get_user_buildings(user_id) if b["building_id"] == building_id), None)
    if not my_bldg: return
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

def show_marriage(chat_id, user_id):
    player = get_player(user_id)
    if not player: return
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

# ---------- منوهای ارتش ----------
def show_army_menu(chat_id, user_id, msg_id=None):
    completed = complete_finished_trainings(user_id)
    player = get_player(user_id)
    army = get_user_army(user_id)
    queue = get_training_queue(user_id)

    text = f"<b>⚔️ ارتش شاهان پارس</b>\n\n"
    text += f"🪙 طلا: {player['gold']:,}   🍖 غذا: {player['food']:,}\n\n"

    if completed:
        text += "✅ <b>یگان‌های تازه‌آموزش‌دیده:</b>\n"
        for item in completed:
            u = ARMY_UNITS[item["unit_id"]]
            text += f"• {item['amount']}× {u['name']}\n"
        text += "\n"

    if army:
        text += "<b>📜 یگان‌های فعلی شما:</b>\n"
        for uid, cnt in army.items():
            u = ARMY_UNITS.get(uid)
            if u:
                text += f"• {u['name']}: <b>{cnt}</b>\n"
        text += "\n"
    else:
        text += "📜 هنوز هیچ یگانی ندارید.\n\n"

    if queue:
        text += "<b>⏳ در حال آموزش:</b>\n"
        now = datetime.now()
        for item in queue:
            u = ARMY_UNITS[item["unit_id"]]
            try:
                finish = datetime.fromisoformat(item["finish_time"])
                remaining = max(0, int((finish - now).total_seconds() // 60))
                text += f"• {item['amount']}× {u['name']} — {remaining} دقیقه\n"
            except:
                text += f"• {item['amount']}× {u['name']}\n"
        text += "\n"

    text += "یک دسته را انتخاب کنید:"

    kb = types.InlineKeyboardMarkup(row_width=2)
    for cat_id, cat in ARMY_CATEGORIES.items():
        kb.add(types.InlineKeyboardButton(f"{cat['emoji']} {cat['name']}", callback_data=f"army_cat_{cat_id}"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منو", callback_data="menu_back"))

    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_army_category(chat_id, user_id, category, msg_id=None):
    cat = ARMY_CATEGORIES.get(category)
    if not cat:
        return

    text = f"<b>{cat['emoji']} یگان‌های {cat['name']}</b>\n\nروی هر یگان کلیک کنید تا آموزش شروع شود (۱۰ دقیقه):\n\n"

    kb = types.InlineKeyboardMarkup(row_width=1)
    for uid, unit in ARMY_UNITS.items():
        if unit["category"] == category:
            btn_text = f"{unit['name']} | 🪙{unit['gold']:,} 🍖{unit['food']}"
            kb.add(types.InlineKeyboardButton(btn_text, callback_data=f"army_train_{uid}"))

    kb.add(types.InlineKeyboardButton("🔙 بازگشت به ارتش", callback_data="menu_army"))

    if msg_id:
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
        except:
            bot.send_message(chat_id, text, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)


# ============================================================
# بخش ۷: هندلر Start و ثبت‌نام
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
        "realm": realm, "level": 1, "xp": 0, "gold": 800, "wood": 600, "stone": 500, 
        "food": 1000, "gem": 30, "silk": 10, "iron": 0, "horse": 0, "science": 0, 
        "population": 100, "castle_level": 1, "last_collect": datetime.now().isoformat(), 
        "last_relation": None, "divorce_date": None, "created_at": datetime.now().isoformat(), 
        "last_hourly_income": datetime.now().isoformat()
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
# بخش ۸: کالبک‌های منو و ساختمون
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
        try: bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
        show_marriage(call.message.chat.id, call.from_user.id)
    elif action == "banoo_salar": # 👈 بخش جدید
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
        try: show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_upgrade_", ""))
        except: show_upgrade_menu(call.message.chat.id, call.from_user.id)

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
        try: show_building_details(call.message.chat.id, call.message.message_id, call.from_user.id, call.data.replace("bldg_collect_", ""))
        except: pass

@bot.callback_query_handler(func=lambda c: c.data == "noop")
def cb_noop(call): 
    bot.answer_callback_query(call.id) # 👈 پرانتز جا افتاده اینجا درست شد

# ---------- کالبک‌های ارتش ----------
@bot.callback_query_handler(func=lambda c: c.data == "menu_army")
def cb_army_menu(call):
    show_army_menu(call.message.chat.id, call.from_user.id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_cat_"))
def cb_army_category(call):
    category = call.data.replace("army_cat_", "")
    show_army_category(call.message.chat.id, call.from_user.id, category, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("army_train_"))
def cb_army_train(call):
    unit_id = call.data.replace("army_train_", "")
    success, msg = start_training(call.from_user.id, unit_id, amount=1)
    bot.answer_callback_query(call.id, msg, show_alert=True)
    if success:
        unit = ARMY_UNITS.get(unit_id)
        if unit:
            show_army_category(call.message.chat.id, call.from_user.id, unit["category"], call.message.message_id)
# ============================================================
# بخش ۹: کالبک‌های ازدواج
# ============================================================
@bot.message_handler(func=lambda m: m.reply_to_message and m.text and m.text.strip().startswith("ازدواج"))
def propose_by_reply(message):
    user_id, target_id = message.from_user.id, message.reply_to_message.from_user.id
    if user_id == target_id: return bot.reply_to(message, "نمی‌تونی به خودت پیشنهاد بدی!")
    if not can_marry_again(user_id): return bot.reply_to(message, "❌ هنوز در زمان عده هستی (۱ روز بعد از طلاق).")
    if get_pending_proposal(user_id): return bot.reply_to(message, "❌ شما یک پیشنهاد در انتظار پاسخ دارید.")
    if get_pending_proposal(target_id): return bot.reply_to(message, "❌ طرف مقابل یک پیشنهاد در انتظار پاسخ دارد.")
    if get_marriage(user_id) or get_marriage(target_id): return bot.reply_to(message, "❌ یکی از طرفین متأهل است.")

    unpaid = get_unpaid_dowry(user_id)
    if unpaid > 0: return bot.reply_to(message, f"❌ شما {unpaid:,} طلا مهریه پرداخت نشده دارید! ابتدا آن را پرداخت کنید.")

    parts = message.text.split()
    dowry = 50000
    if len(parts) > 1 and parts[1].isdigit(): dowry = int(parts[1])

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)", (user_id, target_id, datetime.now().isoformat(), dowry))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}")
    )
    try: bot.send_message(target_id, f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{dowry:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: pass

@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_"))
def cb_propose(call):
    action = call.data.split("_")[1]
    m_id = int(call.data.split("_")[-1])
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT husband_id, wife_id, status, dowry_gold FROM marriages WHERE id=?", (m_id,))
    row = c.fetchone()

    if not row or row[2] != 'pending':
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد منقضی شده است.", show_alert=True)

    husband_id, wife_id, _, dowry = row
    user_id = call.from_user.id

    if action == "accept":
        if get_marriage(husband_id) or get_marriage(wife_id):
            c.execute("UPDATE marriages SET status='cancelled' WHERE id=?", (m_id,))
            conn.commit()
            conn.close()
            return bot.answer_callback_query(call.id, "یکی از طرفین قبلاً متأهل شده", show_alert=True)
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        conn.commit()
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
        try:
            bot.send_message(husband_id, f"🎉 پیشنهاد شما قبول شد! شما با مهریه {dowry:,} طلا ازدواج کردید.")
        except:
            pass

    elif action == "reject":
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        conn.commit()
        bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
        try:
            bot.send_message(husband_id, "❌ پیشنهاد ازدواج شما رد شد.")
        except:
            pass

    elif action == "negotiate":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(wife_id, "🤝 لطفاً مبلغ مهریه جدید را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, process_negotiation, m_id, husband_id, wife_id)
        return

    conn.close()
            return bot.answer_callback_query(call.id, "یکی از طرفین قبلاً متأهل شده", show_alert=True)
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        conn.commit()
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
        try: bot.send_message(husband_id, f"🎉 پیشنهاد شما قبول شد! شما با مهریه {dowry:,} طلا ازدواج کردید.")
        except: pass
    elif action == "reject":
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        conn.commit()
            bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
        try: bot.send_message(husband_id, "❌ پیشنهاد ازدواج شما رد شد.")
        except: pass
    elif action == "negotiate":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(wife_id, "🤝 لطفاً مبلغ مهریه جدید را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, process_negotiation, m_id, husband_id, wife_id)
        return
    conn.close()


def process_negotiation(message, m_id, husband_id, wife_id):
    if not message.text.isdigit(): return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    new_dowry = int(message.text)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE marriages SET dowry_gold=? WHERE id=?", (new_dowry, m_id))
    conn.commit()
    conn.close()

    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{m_id}"), types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{m_id}"))
    bot.send_message(wife_id, "پیشنهاد جدید برای طرف مقابل ارسال شد.")
    try: bot.send_message(husband_id, f"🤝 همسر مورد نظر با مهریه {new_dowry:,} طلا موافقت کرد.\nآیا قبول می‌کنید؟", reply_markup=kb)
    except: pass


@bot.callback_query_handler(func=lambda c: c.data == "relation_menu")
def relation_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("❤️ رابطه با پیشگیری", callback_data="relation_safe"), types.InlineKeyboardButton("💕 رابطه بدون پیشگیری", callback_data="relation_risk"), types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"))
    bot.edit_message_text("نوع رابطه را انتخاب کنید:", call.message.chat.id, call.message.message_id, reply_markup=kb)
@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_"))
def cb_propose(call):
    action = call.data.split("_")[1]
    m_id = int(call.data.split("_")[-1])
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT husband_id, wife_id, status, dowry_gold FROM marriages WHERE id=?", (m_id,))
    row = c.fetchone()

    if not row or row[2] != 'pending':
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد منقضی شده است.", show_alert=True)

    husband_id, wife_id, _, dowry = row
    user_id = call.from_user.id

    if action == "accept":
        if get_marriage(husband_id) or get_marriage(wife_id):
            c.execute("UPDATE marriages SET status='cancelled' WHERE id=?", (m_id,))
            conn.commit()
            conn.close()
            return bot.answer_callback_query(call.id, "یکی از طرفین قبلاً متأهل شده", show_alert=True)
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        conn.commit()
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
        try:
            bot.send_message(husband_id, f"🎉 پیشنهاد شما قبول شد! شما با مهریه {dowry:,} طلا ازدواج کردید.")
        except:
            pass

    elif action == "reject":
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        conn.commit()
        bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
        try:
            bot.send_message(husband_id, "❌ پیشنهاد ازدواج شما رد شد.")
        except:
            pass

    elif action == "negotiate":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(wife_id, "🤝 لطفاً مبلغ مهریه جدید را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, process_negotiation, m_id, husband_id, wife_id)
        return

    conn.close()


def process_negotiation(message, m_id, husband_id, wife_id):
    if not message.text.isdigit():
        return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    new_dowry = int(message.text)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE marriages SET dowry_gold=? WHERE id=?", (new_dowry, m_id))
    conn.commit()
    conn.close()

    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{m_id}"),
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{m_id}")
    )
    bot.send_message(wife_id, "پیشنهاد جدید برای طرف مقابل ارسال شد.")
    try:
        bot.send_message(husband_id, f"🤝 همسر مورد نظر با مهریه {new_dowry:,} طلا موافقت کرد.\nآیا قبول می‌کنید؟", reply_markup=kb)
    except:
        pass
    bot.answer_callback_query(call.id, "رابطه ثبت شد")
    bot.send_message(call.message.chat.id, text)
    if random.random() < 0.3:
        events = ["همسرت امروز خیلی مهربان بود.", "یک بحث کوچک پیش آمد...", "شبی به یادماندنی داشتید."]
        bot.send_message(call.message.chat.id, f"🎲 {random.choice(events)}")

@bot.callback_query_handler(func=lambda c: c.data == "my_children")
def show_children(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m: return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name, gender, talent, birth_date FROM children WHERE father_id=? AND mother_id=?", (m[1], m[2]))
    rows = c.fetchall()
    conn.close()

    if not rows:
        return bot.edit_message_text("👶 شما هنوز فرزندی ندارید.", call.message.chat.id, call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage")))

    text = "<b>👶 لیست فرزندان شما:</b>\n\n"
    for r in rows:
        age_days = (datetime.now() - datetime.fromisoformat(r[3])).days
        age_years = age_days // 1 
        custody = "مادر" if age_years < 7 else "پدر/مادر"
        text += f"• {r[0]} ({r[1]}) | سن: {age_years} سال\n   استعداد: {r[2]} | حضانت: {custody}\n"

# ============================================================
# سیستم کامل ازدواج (پیشنهاد و مهریه)
# ============================================================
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

    # اگر کاربر مستقیماً عدد نوشته بود (مثال: ازدواج 50000)
    parts = message.text.strip().split()
    if len(parts) > 1 and parts[1].isdigit():
        dowry = int(parts[1])
        send_marriage_proposal(user_id, target_id, dowry, message)
        return

    # در غیر این صورت منوی انتخاب مهریه را نشان بده
    kb = types.InlineKeyboardMarkup(row_width=2)
    amounts = [10000, 50000, 100000, 200000, 500000]
    buttons = []
    for amount in amounts:
        buttons.append(types.InlineKeyboardButton(f"{amount:,} طلا", callback_data=f"dowry_select_{target_id}_{amount}"))
    kb.add(*buttons)
    kb.add(types.InlineKeyboardButton("✍️ مبلغ دلخواه", callback_data=f"dowry_custom_{target_id}"))

    bot.reply_to(message, "💍 <b>لطفاً مبلغ مهریه را انتخاب کنید:</b>", reply_markup=kb)


def send_marriage_proposal(user_id, target_id, dowry, message):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)", (user_id, target_id, datetime.now().isoformat(), dowry))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}")
    )
    try: 
        bot.send_message(target_id, f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{dowry:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: 
        pass

    bot.reply_to(message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}")
    )
    try: 
        bot.send_message(target_id, f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{dowry:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: 
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_select_"))
def cb_dowry_select(call):
    parts = call.data.split("_")
    target_id = int(parts[2])
    amount = int(parts[3])
    user_id = call.from_user.id

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)", (user_id, target_id, datetime.now().isoformat(), amount))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.edit_message_text(f"✅ پیشنهاد با مهریه {amount:,} طلا ارسال شد.", call.message.chat.id, call.message.message_id)
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}")
    )
    try: 
        bot.send_message(target_id, f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{amount:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: 
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_custom_"))
def cb_dowry_custom(call):
    target_id = int(call.data.split("_")[2])
    msg = bot.send_message(call.message.chat.id, "✍️ لطفاً مبلغ مهریه را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
    bot.register_next_step_handler(msg, process_custom_dowry, target_id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass


def process_custom_dowry(message, target_id):
    if not message.text.isdigit():
        return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    
    dowry = int(message.text)
    user_id = message.from_user.id
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)", (user_id, target_id, datetime.now().isoformat(), dowry))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")
    def send_marriage_proposal(proposer_id, target_id, dowry, original_message=None):
    """پیشنهاد ازدواج را برای طرف مقابل ارسال می‌کند"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)",
        (proposer_id, target_id, datetime.now().isoformat(), dowry)
    )
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    if original_message:
        bot.reply_to(original_message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")
    else:
        bot.send_message(proposer_id, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")

    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"),
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}")
    )
    try:
        bot.send_message(
            target_id,
            f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{dowry:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟",
            reply_markup=kb
        )
    except:
        pass


def process_custom_dowry(message, target_id):
    """پردازش مبلغ دلخواه مهریه"""
    if not message.text or not message.text.strip().isdigit():
        bot.reply_to(message, "❌ لطفاً فقط یک عدد معتبر بنویسید (مثلاً 75000).")
        return

    dowry = int(message.text.strip())
    if dowry < 1000:
        bot.reply_to(message, "❌ مهریه نمی‌تواند کمتر از ۱۰۰۰ طلا باشد.")
        return

    def process_custom_dowry(message, target_id):
    if not message.text.isdigit():
        return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    
    dowry = int(message.text)
    user_id = message.from_user.id
    
    send_marriage_proposal(user_id, target_id, dowry, message)


@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_"))
def cb_propose(call):
    action = call.data.split("_")[1]
    m_id = int(call.data.split("_")[-1])
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT husband_id, wife_id, status, dowry_gold FROM marriages WHERE id=?", (m_id,))
    row = c.fetchone()
    
    if not row or row[2] != 'pending': 
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد منقضی شده است.", show_alert=True)
        
    husband_id, wife_id, _, dowry = row
    user_id = call.from_user.id

    if action == "accept":
        if get_marriage(husband_id) or get_marriage(wife_id):
            c.execute("UPDATE marriages SET status='cancelled' WHERE id=?", (m_id,))
            conn.commit()
            conn.close()
            return bot.answer_callback_query(call.id, "یکی از طرفین قبلاً متأهل شده", show_alert=True)
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        conn.commit()
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
        try: bot.send_message(husband_id, f"🎉 پیشنهاد شما قبول شد! شما با مهریه {dowry:,} طلا ازدواج کردید.")
        except: pass
    elif action == "reject":
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        conn.commit()
        bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
        try: bot.send_message(husband_id, "❌ پیشنهاد ازدواج شما رد شد.")
        except: pass
    elif action == "negotiate":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(wife_id, "🤝 لطفاً مبلغ مهریه جدید را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, process_negotiation, m_id, husband_id, wife_id)
        return
    conn.close()


def process_negotiation(message, m_id, husband_id, wife_id):
    if not message.text.isdigit(): return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    new_dowry = int(message.text)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE marriages SET dowry_gold=? WHERE id=?", (new_dowry, m_id))
    conn.commit()
    conn.close()
    
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{m_id}"), types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{m_id}"))
    bot.send_message(wife_id, "پیشنهاد جدید برای طرف مقابل ارسال شد.")
    try: bot.send_message(husband_id, f"🤝 همسر مورد نظر با مهریه {new_dowry:,} طلا موافقت کرد.\nآیا قبول می‌کنید؟", reply_markup=kb)
    except: pass


@bot.callback_query_handler(func=lambda c: c.data == "relation_menu")
def relation_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("❤️ رابطه با پیشگیری", callback_data="relation_safe"), types.InlineKeyboardButton("💕 رابطه بدون پیشگیری", callback_data="relation_risk"), types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"))
    bot.edit_message_text("نوع رابطه را انتخاب کنید:", call.message.chat.id, call.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data in ["relation_safe", "relation_risk"])
def do_relation(call):
    user_id = call.from_user.id
    spouse_id = get_spouse_id(user_id)
    if not spouse_id: return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    m = get_marriage(user_id)
    last_rel = m[9]
    if last_rel:
        try:
            if (datetime.now() - datetime.fromisoformat(last_rel)).total_seconds() < 3600:
                return bot.answer_callback_query(call.id, "⏳ باید ۱ ساعت از رابطه قبلی بگذرد!", show_alert=True)
        except: pass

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
        c.execute('''INSERT INTO children (father_id, mother_id, name, gender, birth_date, talent, custody) VALUES (?, ?, ?, ?, ?, ?, 'mother')''', (m[1], m[2], f"فرزند {gender}", gender, datetime.now().isoformat(), talent))
        text += f"\n\n🎉 <b>فرزند جدید متولد شد!</b>\nجنسیت: {gender}\nاستعداد: {talent}\n(تا ۷ سالگی با مادر است)"

    conn.commit()
    conn.close()
    bot.answer_callback_query(call.id, "رابطه ثبت شد")
    bot.send_message(call.message.chat.id, text)
    if random.random() < 0.3:
        events = ["همسرت امروز خیلی مهربان بود.", "یک بحث کوچک پیش آمد...", "شبی به یادماندنی داشتید."]
        bot.send_message(call.message.chat.id, f"🎲 {random.choice(events)}")


@bot.callback_query_handler(func=lambda c: c.data == "my_children")
def show_children(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m: return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name, gender, talent, birth_date FROM children WHERE father_id=? AND mother_id=?", (m[1], m[2]))
    rows = c.fetchall()
    conn.close()

    if not rows:
        return bot.edit_message_text("👶 شما هنوز فرزندی ندارید.", call.message.chat.id, call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage")))

    text = "<b>👶 لیست فرزندان شما:</b>\n\n"
    for r in rows:
        age_days = (datetime.now() - datetime.fromisoformat(r[3])).days
        age_years = age_days // 1 
        custody = "مادر" if age_years < 7 else "پدر/مادر"
        text += f"• {r[0]} ({r[1]}) | سن: {age_years} سال\n   استعداد: {r[2]} | حضانت: {custody}\n"

    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"))
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data == "divorce_menu")
def divorce_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("بله، طلاق می‌خواهم", callback_data="confirm_divorce"), types.InlineKeyboardButton("انصراف", callback_data="menu_marriage"))
    bot.send_message(call.message.chat.id, "⚠️ آیا مطمئن هستید؟\nبا طلاق، مرد باید مهریه را بپردازد.", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data == "confirm_divorce")
def confirm_divorce(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m: return
    husband_id, wife_id, dowry = m[1], m[2], m[6] or 0

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE marriages SET status='divorced' WHERE id=?", (m[0],))
    c.execute("UPDATE players SET divorce_date=? WHERE user_id IN (?, ?)", (datetime.now().isoformat(), husband_id, wife_id))
    conn.commit()
    conn.close()

    bot.edit_message_text(f"💔 طلاق ثبت شد.\nمرد باید {dowry:,} طلا مهریه بدهد.", call.message.chat.id, call.message.message_id)
    try: bot.send_message(wife_id, f"💔 همسر شما طلاق داد.\nاو باید {dowry:,} طلا مهریه بدهد.")
    except: pass

# ---------- سیستم پرداخت مهریه ----------
def get_dowry_keyboard(amount, total_unpaid):
    kb = types.InlineKeyboardMarkup(row_width=3)
    btn_minus = types.InlineKeyboardButton("➖ 10k", callback_data=f"dowry_adjust_{amount}_minus")
    btn_amount = types.InlineKeyboardButton(f"{amount:,} طلا", callback_data="dowry_noop")
    btn_plus = types.InlineKeyboardButton("➕ 10k", callback_data=f"dowry_adjust_{amount}_plus")
    kb.row(btn_minus, btn_amount, btn_plus)
    kb.add(types.InlineKeyboardButton("✅ تایید و پرداخت", callback_data=f"dowry_confirm_{amount}"))
    kb.add(types.InlineKeyboardButton("🔙 انصراف", callback_data="menu_marriage"))
    return kb

@bot.callback_query_handler(func=lambda c: c.data == "dowry_pay_menu")
def dowry_pay_menu(call):
    total_unpaid = get_unpaid_dowry(call.from_user.id)
    if total_unpaid <= 0: return bot.answer_callback_query(call.id, "شما هیچ مهریه پرداخت نشده‌ای ندارید.", show_alert=True)
    initial_amount = min(10000, total_unpaid)
    text = f"💸 <b>پرداخت مهریه</b>\n\nکل بدهی شما: <b>{total_unpaid:,} طلا</b>\nمبلغ انتخابی برای پرداخت: <b>{initial_amount:,} طلا</b>\n\nبا دکمه‌های + و - مبلغ رو تنظیم کن."
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=get_dowry_keyboard(initial_amount, total_unpaid))

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_adjust_"))
def adjust_dowry(call):
    parts = call.data.split("_")
    current_amount = int(parts[2])
    action = parts[3]
    total_unpaid = get_unpaid_dowry(call.from_user.id)

    new_amount = current_amount + 10000 if action == "plus" else current_amount - 10000
    new_amount = max(0, min(new_amount, total_unpaid))

    text = f"💸 <b>پرداخت مهریه</b>\n\nکل بدهی شما: <b>{total_unpaid:,} طلا</b>\nمبلغ انتخابی برای پرداخت: <b>{new_amount:,} طلا</b>\n\nبا دکمه‌های + و - مبلغ رو تنظیم کن."
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=get_dowry_keyboard(new_amount, total_unpaid))

@bot.callback_query_handler(func=lambda c: c.data == "dowry_noop")
def dowry_noop(call): bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_confirm_"))
def confirm_dowry_payment(call):
    amount_to_pay = int(call.data.split("_")[2])
    user_id = call.from_user.id
    player = get_player(user_id)
    total_unpaid = get_unpaid_dowry(user_id)

    if amount_to_pay <= 0: return bot.answer_callback_query(call.id, "مبلغ نامعتبر است.", show_alert=True)
    if player["gold"] < amount_to_pay: return bot.answer_callback_query(call.id, f"❌ شما {amount_to_pay:,} طلا ندارید!", show_alert=True)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE players SET gold = gold - ? WHERE user_id=?", (amount_to_pay, user_id))

    remaining_payment = amount_to_pay
    c.execute("SELECT id, wife_id, dowry_gold FROM marriages WHERE husband_id=? AND status='divorced' AND dowry_paid=0 ORDER BY id ASC", (user_id,))
    debts = c.fetchall()

    for debt_id, wife_id, debt_amount in debts:
        if remaining_payment <= 0: break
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
    bot.delete_message(call.message.chat.id, call.message.message_id)
    show_marriage(call.message.chat.id, user_id)

# ============================================================
# بخش ۱۰: سایر کالبک‌ها و دیسپچر مرکزی
# ============================================================

# کالبک‌های مربوط به مبلغ دلخواه مهریه (باید قبل از other_callbacks باشند)
@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_custom_"))
def cb_dowry_custom(call):
    target_id = int(call.data.split("_")[2])
    msg = bot.send_message(call.message.chat.id, "✍️ لطفاً مبلغ مهریه را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
    bot.register_next_step_handler(msg, process_custom_dowry, target_id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass

def process_custom_dowry(message, target_id):
    if not message.text.isdigit():
        return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    
    dowry = int(message.text)
    user_id = message.from_user.id
# ============================================================
# بخش ۹: کالبک‌های ازدواج (پیشنهاد، مهریه، رابطه، طلاق)
# ============================================================
@bot.message_handler(func=lambda m: m.reply_to_message and m.text and m.text.strip().startswith("ازدواج"))
def propose_by_reply(message):
    user_id, target_id = message.from_user.id, message.reply_to_message.from_user.id
    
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
        send_marriage_proposal(user_id, target_id, dowry, message)
        return

    kb = types.InlineKeyboardMarkup(row_width=2)
    amounts = [10000, 50000, 100000, 200000, 500000]
    buttons = []
    for amount in amounts:
        buttons.append(types.InlineKeyboardButton(f"{amount:,} طلا", callback_data=f"dowry_select_{target_id}_{amount}"))
    kb.add(*buttons)
    kb.add(types.InlineKeyboardButton("✍️ مبلغ دلخواه", callback_data=f"dowry_custom_{target_id}"))

    bot.reply_to(message, "💍 <b>لطفاً مبلغ مهریه را انتخاب کنید:</b>", reply_markup=kb)


def send_marriage_proposal(user_id, target_id, dowry, message):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)", (user_id, target_id, datetime.now().isoformat(), dowry))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(message, f"✅ پیشنهاد با مهریه {dowry:,} طلا ارسال شد.")
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}")
    )
    try: 
        bot.send_message(target_id, f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{dowry:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: 
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_select_"))
def cb_dowry_select(call):
    parts = call.data.split("_")
    target_id = int(parts[2])
    amount = int(parts[3])
    user_id = call.from_user.id

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level, dowry_gold) VALUES (?, ?, 'pending', ?, 40, ?)", (user_id, target_id, datetime.now().isoformat(), amount))
    marriage_id = c.lastrowid
    conn.commit()
    conn.close()

    bot.edit_message_text(f"✅ پیشنهاد با مهریه {amount:,} طلا ارسال شد.", call.message.chat.id, call.message.message_id)
    
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{marriage_id}"), 
        types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{marriage_id}"),
        types.InlineKeyboardButton("🤝 مذاکره", callback_data=f"propose_negotiate_{marriage_id}")
    )
    try: 
        bot.send_message(target_id, f"💍 <b>پیشنهاد ازدواج جدید</b>\n\nمهریه پیشنهادی: <b>{amount:,} طلا</b>\n\nآیا این پیشنهاد را می‌پذیرید؟", reply_markup=kb)
    except: 
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_custom_"))
def cb_dowry_custom(call):
    target_id = int(call.data.split("_")[2])
    msg = bot.send_message(call.message.chat.id, "✍️ لطفاً مبلغ مهریه را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
    bot.register_next_step_handler(msg, process_custom_dowry, target_id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass


def process_custom_dowry(message, target_id):
    if not message.text.isdigit():
        return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    
    dowry = int(message.text)
    user_id = message.from_user.id
    
    send_marriage_proposal(user_id, target_id, dowry, message)


@bot.callback_query_handler(func=lambda c: c.data.startswith("propose_"))
def cb_propose(call):
    action = call.data.split("_")[1]
    m_id = int(call.data.split("_")[-1])
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT husband_id, wife_id, status, dowry_gold FROM marriages WHERE id=?", (m_id,))
    row = c.fetchone()

    if not row or row[2] != 'pending': 
        conn.close()
        return bot.answer_callback_query(call.id, "این پیشنهاد منقضی شده است.", show_alert=True)

    husband_id, wife_id, _, dowry = row
    user_id = call.from_user.id

    if action == "accept":
        if get_marriage(husband_id) or get_marriage(wife_id):
            c.execute("UPDATE marriages SET status='cancelled' WHERE id=?", (m_id,))
            conn.commit()
            conn.close()
            return bot.answer_callback_query(call.id, "یکی از طرفین قبلاً متأهل شده", show_alert=True)
        c.execute("UPDATE marriages SET status='married', marriage_date=? WHERE id=?", (datetime.now().isoformat(), m_id))
        conn.commit()
        bot.edit_message_text("💍 ازدواج ثبت شد! 🎉", call.message.chat.id, call.message.message_id)
        try: bot.send_message(husband_id, f"🎉 پیشنهاد شما قبول شد! شما با مهریه {dowry:,} طلا ازدواج کردید.")
        except: pass
    elif action == "reject":
        c.execute("UPDATE marriages SET status='rejected' WHERE id=?", (m_id,))
        conn.commit()
        bot.edit_message_text("❌ پیشنهاد رد شد.", call.message.chat.id, call.message.message_id)
        try: bot.send_message(husband_id, "❌ پیشنهاد ازدواج شما رد شد.")
        except: pass
    elif action == "negotiate":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(wife_id, "🤝 لطفاً مبلغ مهریه جدید را به عدد (طلا) بنویسید:", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, process_negotiation, m_id, husband_id, wife_id)
        return
    conn.close()


def process_negotiation(message, m_id, husband_id, wife_id):
    if not message.text.isdigit(): return bot.reply_to(message, "❌ لطفاً فقط عدد بنویسید.")
    new_dowry = int(message.text)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE marriages SET dowry_gold=? WHERE id=?", (new_dowry, m_id))
    conn.commit()
    conn.close()

    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("✅ قبول", callback_data=f"propose_accept_{m_id}"), types.InlineKeyboardButton("❌ رد", callback_data=f"propose_reject_{m_id}"))
    bot.send_message(wife_id, "پیشنهاد جدید برای طرف مقابل ارسال شد.")
    try: bot.send_message(husband_id, f"🤝 همسر مورد نظر با مهریه {new_dowry:,} طلا موافقت کرد.\nآیا قبول می‌کنید؟", reply_markup=kb)
    except: pass


@bot.callback_query_handler(func=lambda c: c.data == "relation_menu")
def relation_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("❤️ رابطه با پیشگیری", callback_data="relation_safe"), types.InlineKeyboardButton("💕 رابطه بدون پیشگیری", callback_data="relation_risk"), types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"))
    bot.edit_message_text("نوع رابطه را انتخاب کنید:", call.message.chat.id, call.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data in ["relation_safe", "relation_risk"])
def do_relation(call):
    user_id = call.from_user.id
    spouse_id = get_spouse_id(user_id)
    if not spouse_id: return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    m = get_marriage(user_id)
    last_rel = m[9]
    if last_rel:
        try:
            if (datetime.now() - datetime.fromisoformat(last_rel)).total_seconds() < 3600:
                return bot.answer_callback_query(call.id, "⏳ باید ۱ ساعت از رابطه قبلی بگذرد!", show_alert=True)
        except: pass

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
        c.execute('''INSERT INTO children (father_id, mother_id, name, gender, birth_date, talent, custody) VALUES (?, ?, ?, ?, ?, ?, 'mother')''', (m[1], m[2], f"فرزند {gender}", gender, datetime.now().isoformat(), talent))
        text += f"\n\n🎉 <b>فرزند جدید متولد شد!</b>\nجنسیت: {gender}\nاستعداد: {talent}\n(تا ۷ سالگی با مادر است)"

    conn.commit()
    conn.close()
    bot.answer_callback_query(call.id, "رابطه ثبت شد")
    bot.send_message(call.message.chat.id, text)
    if random.random() < 0.3:
        events = ["همسرت امروز خیلی مهربان بود.", "یک بحث کوچک پیش آمد...", "شبی به یادماندنی داشتید."]
        bot.send_message(call.message.chat.id, f"🎲 {random.choice(events)}")


@bot.callback_query_handler(func=lambda c: c.data == "my_children")
def show_children(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m: return bot.answer_callback_query(call.id, "همسر نداری!", show_alert=True)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name, gender, talent, birth_date FROM children WHERE father_id=? AND mother_id=?", (m[1], m[2]))
    rows = c.fetchall()
    conn.close()

    if not rows:
        return bot.edit_message_text("👶 شما هنوز فرزندی ندارید.", call.message.chat.id, call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage")))

    text = "<b>👶 لیست فرزندان شما:</b>\n\n"
    for r in rows:
        age_days = (datetime.now() - datetime.fromisoformat(r[3])).days
        age_years = age_days // 1 
        custody = "مادر" if age_years < 7 else "پدر/مادر"
        text += f"• {r[0]} ({r[1]}) | سن: {age_years} سال\n   استعداد: {r[2]} | حضانت: {custody}\n"

    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="menu_marriage"))
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data == "divorce_menu")
def divorce_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("بله، طلاق می‌خواهم", callback_data="confirm_divorce"), types.InlineKeyboardButton("انصراف", callback_data="menu_marriage"))
    bot.send_message(call.message.chat.id, "⚠️ آیا مطمئن هستید؟\nبا طلاق، مرد باید مهریه را بپردازد.", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data == "confirm_divorce")
def confirm_divorce(call):
    user_id = call.from_user.id
    m = get_marriage(user_id)
    if not m: return
    husband_id, wife_id, dowry = m[1], m[2], m[6] or 0

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE marriages SET status='divorced' WHERE id=?", (m[0],))
    c.execute("UPDATE players SET divorce_date=? WHERE user_id IN (?, ?)", (datetime.now().isoformat(), husband_id, wife_id))
    conn.commit()
    conn.close()

    bot.edit_message_text(f"💔 طلاق ثبت شد.\nمرد باید {dowry:,} طلا مهریه بدهد.", call.message.chat.id, call.message.message_id)
    try: bot.send_message(wife_id, f"💔 همسر شما طلاق داد.\nاو باید {dowry:,} طلا مهریه بدهد.")
    except: pass


# ---------- سیستم پرداخت مهریه ----------
def get_dowry_keyboard(amount, total_unpaid):
    kb = types.InlineKeyboardMarkup(row_width=3)
    btn_minus = types.InlineKeyboardButton("➖ 10k", callback_data=f"dowry_adjust_{amount}_minus")
    btn_amount = types.InlineKeyboardButton(f"{amount:,} طلا", callback_data="dowry_noop")
    btn_plus = types.InlineKeyboardButton("➕ 10k", callback_data=f"dowry_adjust_{amount}_plus")
    kb.row(btn_minus, btn_amount, btn_plus)
    kb.add(types.InlineKeyboardButton("✅ تایید و پرداخت", callback_data=f"dowry_confirm_{amount}"))
    kb.add(types.InlineKeyboardButton("🔙 انصراف", callback_data="menu_marriage"))
    return kb

@bot.callback_query_handler(func=lambda c: c.data == "dowry_pay_menu")
def dowry_pay_menu(call):
    total_unpaid = get_unpaid_dowry(call.from_user.id)
    if total_unpaid <= 0: return bot.answer_callback_query(call.id, "شما هیچ مهریه پرداخت نشده‌ای ندارید.", show_alert=True)
    initial_amount = min(10000, total_unpaid)
    text = f"💸 <b>پرداخت مهریه</b>\n\nکل بدهی شما: <b>{total_unpaid:,} طلا</b>\nمبلغ انتخابی برای پرداخت: <b>{initial_amount:,} طلا</b>\n\nبا دکمه‌های + و - مبلغ رو تنظیم کن."
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=get_dowry_keyboard(initial_amount, total_unpaid))

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_adjust_"))
def adjust_dowry(call):
    parts = call.data.split("_")
    current_amount = int(parts[2])
    action = parts[3]
    total_unpaid = get_unpaid_dowry(call.from_user.id)

    new_amount = current_amount + 10000 if action == "plus" else current_amount - 10000
    new_amount = max(0, min(new_amount, total_unpaid))

    text = f"💸 <b>پرداخت مهریه</b>\n\nکل بدهی شما: <b>{total_unpaid:,} طلا</b>\nمبلغ انتخابی برای پرداخت: <b>{new_amount:,} طلا</b>\n\nبا دکمه‌های + و - مبلغ رو تنظیم کن."
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=get_dowry_keyboard(new_amount, total_unpaid))

@bot.callback_query_handler(func=lambda c: c.data == "dowry_noop")
def dowry_noop(call): bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dowry_confirm_"))
def confirm_dowry_payment(call):
    amount_to_pay = int(call.data.split("_")[2])
    user_id = call.from_user.id
    player = get_player(user_id)
    total_unpaid = get_unpaid_dowry(user_id)

    if amount_to_pay <= 0: return bot.answer_callback_query(call.id, "مبلغ نامعتبر است.", show_alert=True)
    if player["gold"] < amount_to_pay: return bot.answer_callback_query(call.id, f"❌ شما {amount_to_pay:,} طلا ندارید!", show_alert=True)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE players SET gold = gold - ? WHERE user_id=?", (amount_to_pay, user_id))

    remaining_payment = amount_to_pay
    c.execute("SELECT id, wife_id, dowry_gold FROM marriages WHERE husband_id=? AND status='divorced' AND dowry_paid=0 ORDER BY id ASC", (user_id,))
    debts = c.fetchall()

    for debt_id, wife_id, debt_amount in debts:
        if remaining_payment <= 0: break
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
    bot.delete_message(call.message.chat.id, call.message.message_id)
    show_marriage(call.message.chat.id, user_id)


# ============================================================
# بخش ۱۰: سایر کالبک‌ها و دیسپچر مرکزی
# ============================================================
# این کال‌بک باید حتماً آخرین کال‌بک باشد
@bot.callback_query_handler(func=lambda c: True)
def other_callbacks(call):
    if call.data == "cancel":
        try: 
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except: 
            pass
    elif call.data == "marriage_rules":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "<b>📜 قوانین ازدواج</b>\n\n• عده ۱ روزه بعد از طلاق\n• فاصله ۱ ساعت بین هر رابطه\n• حداکثر ۶ فرزند\n• مهریه با توافق تعیین میشود\n• فرزندان زیر ۷ سال با مادر و بالای ۷ سال با پدر/مادر هستند.\n• هر ۲۴ ساعت، فرزندان ۱ سال بزرگتر میشوند.")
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
    "ارتقا": "upgrade", "ارتقا ساخت و ساز": "upgrade", "ارتقای ساخت و ساز": "upgrade",
    "ارتش": "army", "سپاه": "army", "نظامی": "army",
}

@bot.message_handler(func=lambda m: m.text and not m.reply_to_message)
def dispatcher(message):
    text = message.text.strip()
    key = text[1:].split("@")[0].split(" ")[0].lower() if text.startswith("/") else PERSIAN_ALIASES.get(text)

    if key in COMMAND_ROUTES:
        COMMAND_ROUTES[key](message)

# ============================================================
# بخش ۱۱: اجرای نهایی
# ============================================================
if __name__ == "__main__":
    init_db()
    threading.Thread(target=run_flask, daemon=True).start()
    print("🤖 Bot is running...")
    bot.infinity_polling()
