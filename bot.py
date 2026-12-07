# ============================================================
# bot.py — شاهان پارس (نسخه یکپارچه + سیستم ازدواج پیشرفته)
# ============================================================
# ساختار فایل:
#   ۱) ایمپورت‌ها و کتابخانه‌ها
#   ۲) Flask Keep-Alive
#   ۳) تنظیمات و توکن
#   ۴) داده‌های بازی (قلمروها و فناوری)
#   ۵) دیتابیس (ساخت و اتصال)
#   ۶) توابع کمکی بازیکن
#   ۷) توابع کمکی ازدواج
#   ۸) کیبوردها (Reply و Inline)
#   ۹) دیکشنری دستورات فارسی + توابع مسیریابی
#  ۱۰) هندلر /start و ثبت‌نام
#  ۱۱) هندلر پیشنهاد ازدواج (با ریپلای)
#  ۱۲) توابع اصلی بخش‌ها (قلعه/وضعیت/فناوری/ازدواج)
#  ۱۳) هندلرهای Callback (رابطه، طلاق، فرمان مشترک)
#  ۱۴) دیسپچر مرکزی دستورات (فارسی + انگلیسی)
#  ۱۵) راه‌اندازی نهایی
# ============================================================


# ============================================================
# بخش ۱: ایمپورت‌ها و کتابخانه‌ها
# ============================================================
import os
import sqlite3
import threading
import random
from datetime import datetime
import telebot
from telebot import types
from flask import Flask


# ============================================================
# بخش ۲: Flask Keep-Alive (برای هاست‌هایی مثل Render)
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
# =========================================================
REALMS = {
    "pars":  {"name": "پارس",  "desc": "سرزمین اصلی هخامنشیان"},
    "mad":   {"name": "ماد",   "desc": "سرزمین کوهستانی و جنگلی"},
    "parth": {"name": "پارت",  "desc": "سرزمین سواران ماهر"},
    "sasan": {"name": "ساسان", "desc": "امپراتوری ساسانی"},
    "elam":  {"name": "ایلام", "desc": "سرزمین ابریشم و تجارت"},
}

TECH_TREE = {
    "agriculture": {
        "name": "کشاورزی پیشرفته",
        "max_level": 10,
        "cost_base": {"gold": 200, "food": 100},
    },
    "mining": {
        "name": "معدن‌کاری",
        "max_level": 10,
        "cost_base": {"gold": 250, "stone": 150},
    },
    "military_training": {
        "name": "آموزش نظامی",
        "max_level": 10,
        "cost_base": {"gold": 400, "food": 200},
    },
    "architecture": {
        "name": "معماری ایرانی",
        "max_level": 10,
        "cost_base": {"stone": 300, "wood": 250},
    },
    "second_wife": {
        "name": "حرم‌سرای سلطنتی",
        "max_level": 1,
        "cost_base": {"gold": 50000, "gem": 200, "silk": 100},
        "desc": "اجازه داشتن همسر دوم (فقط مردان)",
    },
}

# ---------------------- داده‌های ساختمون‌ها ----------------------
MAX_ACCUMULATION_HOURS = 8  # حداکثر ۸ ساعت تولید انبار می‌شه

BUILDINGS = {
    "farm": {
        "name": "🌾 مزرعه",
        "desc": "تولید غذا",
        "max_level": 10,
        "base_production": {"food": 50},
        "upgrade_cost": {"gold": 500, "wood": 200, "stone": 100},
        "cost_multiplier": 1.5,
    },
    "lumberjack": {
        "name": "🪵 چوب‌بری",
        "desc": "تولید چوب",
        "max_level": 10,
        "base_production": {"wood": 30},
        "upgrade_cost": {"gold": 400, "stone": 150},
        "cost_multiplier": 1.5,
    },
    "quarry": {
        "name": "⛏️ معدن سنگ",
        "desc": "تولید سنگ",
        "max_level": 10,
        "base_production": {"stone": 25},
        "upgrade_cost": {"gold": 450, "wood": 200},
        "cost_multiplier": 1.5,
    },
    "iron_mine": {
        "name": "⚒️ معدن آهن",
        "desc": "تولید آهن",
        "max_level": 10,
        "base_production": {"iron": 10},
        "upgrade_cost": {"gold": 800, "stone": 300, "wood": 200},
        "cost_multiplier": 1.6,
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

    # --- ستون‌های منابع جدید به جدول players ---
    add_column_if_not_exists(c, "players", "iron",       "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "horse",      "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "science",    "INTEGER DEFAULT 0")
    add_column_if_not_exists(c, "players", "population", "INTEGER DEFAULT 100")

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
    c = conn.cursor()
    c.execute("SELECT * FROM players WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    if row:
        cols = ["user_id", "username", "name", "gender", "realm", "level", "xp",
                "gold", "wood", "stone", "food", "gem", "silk", "castle_level",
                "last_collect", "last_relation", "divorce_date", "created_at"]
        return dict(zip(cols, row))
    return None


def save_player(player):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO players 
        (user_id,username,name,gender,realm,level,xp,gold,wood,stone,food,gem,silk,
         castle_level,last_collect,last_relation,divorce_date,created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (player["user_id"], player.get("username"), player.get("name"), player.get("gender"),
         player.get("realm"), player["level"], player["xp"], player["gold"], player["wood"],
         player["stone"], player["food"], player["gem"], player["silk"], player["castle_level"],
         player.get("last_collect"), player.get("last_relation"), player.get("divorce_date"),
         player.get("created_at")))
    conn.commit()
    conn.close()


def format_resources(player):
    return (f"🪙 {player['gold']:,}   🪵 {player['wood']:,}   🪨 {player['stone']:,}\n"
            f"🍖 {player['food']:,}   💎 {player['gem']:,}   🧵 {player['silk']:,}")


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
        return (datetime.now() - divorce_time).total_seconds() >= 86400  # ۱ روز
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
# بخش ۸: کیبوردها
# ============================================================
def main_reply_keyboard():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add("🏰 قلعه من", "⚔️ ارتش من")
    kb.add("🏗️ ساخت‌وساز", "💰 اقتصاد")
    kb.add("💍 ازدواج", "👑 قهرمانان")
    kb.add("📜 مأموریت‌ها", "🔬 فناوری")
    kb.add("🛒 فروشگاه", "📊 وضعیت من")
    return kb


def glassy_inline(*buttons):
    """چند دکمه Inline به صورت دو-ستونه"""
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
    """فقط دستورات انگلیسی — تلگرام دستور فارسی قبول نمی‌کند"""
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
# هر متنی که کاربر ممکن است تایپ کند → کلید مسیر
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
    """متن فارسی → کلید انگلیسی. اگر پیدا نشد None."""
    if not text:
        return None
    t = text.strip()
    if t in PERSIAN_ALIASES:
        return PERSIAN_ALIASES[t]
    # در صورتی که کاربر اسلش گذاشت: /استارت
    if t.startswith("/"):
        s = t[1:].strip()
        if s in PERSIAN_ALIASES:
            return PERSIAN_ALIASES[s]
    # جستجوی نسبی (مثلاً با ایموجی اضافه)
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
        "castle_level": 1,
        "last_collect": datetime.now().isoformat(),
        "last_relation": None,
        "divorce_date": None,
        "created_at": datetime.now().isoformat(),
    }
    save_player(player)

    bot.edit_message_text(
        f"✅ ثبت‌نام کامل شد!\n"
        f"جنسیت: {'مرد' if gender == 'male' else 'زن'}\n"
        f"قلمرو: <b>{REALMS[realm]['name']}</b>",
        call.message.chat.id, call.message.message_id,
    )
    bot.send_message(call.message.chat.id, "منوی اصلی آماده است:", reply_markup=main_reply_keyboard())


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

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO marriages (husband_id, wife_id, status, proposal_date, love_level)
                 VALUES (?, ?, 'pending', ?, 40)''',
              (user_id, target_id, datetime.now().isoformat()))
    conn.commit()
    conn.close()

    bot.reply_to(message,
        f"✅ پیشنهاد ازدواج برای {message.reply_to_message.from_user.first_name} ارسال شد.")
    try:
        bot.send_message(target_id,
            "💍 <b>پیشنهاد ازدواج جدید</b>\n\n"
            f"{message.from_user.first_name} به شما پیشنهاد ازدواج داده است.\n"
            "به بخش ازدواج بروید و پاسخ دهید.")
    except Exception:
        pass


# ============================================================
# بخش ۱۲: توابع اصلی بخش‌ها (بدون دکوراتور — توسط دیسپچر صدا زده می‌شوند)
# ============================================================
def not_ready(message):
    """برای بخش‌هایی که هنوز ساخته نشده‌اند"""
    bot.reply_to(message, "⏳ این بخش به زودی فعال می‌شود.")


def help_handler(message):
    bot.reply_to(message,
        "<b>📖 راهنما</b>\n\n"
        "از منوی پایین یا دستورات زیر استفاده کن:\n"
        "• قلعه — وضعیت قلعه\n"
        "• وضعیت — آمار کامل\n"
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
            f"{format_resources(player)}")
    bot.send_message(message.chat.id, text, reply_markup=main_reply_keyboard())


def tech_handler(message):
    text = "<b>🔬 درخت فناوری</b>\n\n"
    for tid, t in TECH_TREE.items():
        text += f"• {t['name']}\n"
    text += "\n(سیستم ارتقا به زودی کامل می‌شود)"
    bot.send_message(message.chat.id, text, reply_markup=main_reply_keyboard())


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
@bot.callback_query_handler(func=lambda c: c.data == "relation_menu")
def relation_menu(call):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("❤️ رابطه با پیشگیری (فقط +علاقه)", callback_data="relation_safe"),
        types.InlineKeyboardButton("💕 رابطه بدون پیشگیری (شانس فرزند)", callback_data="relation_risk"),
    )
    bot.edit_message_text("نوع رابطه را انتخاب کنید:",
                          call.message.chat.id, call.message.message_id, reply_markup=kb)


# ============================================================
# بخش ۱۳: هندلرهای Callback
# ============================================================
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


# ============================================================
# بخش ۱۳.۵: Callbackهای ساده (باید LAST باشد)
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
            "• رابطه می‌تواند با پیشگیری یا بدون پیشگیری باشد\n"
            "• همسر دوم فقط با تحقیق «حرم‌سرای سلطنتی» و فقط برای مردان")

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
        bot.answer_callback_query(call.id, "این بخش به زودی فعال می‌شود ⏳")


# ============================================================
# بخش ۱۴: دیسپچر مرکزی دستورات (فارسی + انگلیسی)
# ============================================================
# جدول مسیرها: کلید انگلیسی → تابع اجرا
COMMAND_ROUTES = {
    "start":    start,
    "castle":   castle_handler,
    "status":   status_handler,
    "tech":     tech_handler,
    "marriage": marriage_menu,
    "help":     help_handler,
    "army":     not_ready,
    "economy":  not_ready,
    "build":    not_ready,
    "hero":     not_ready,
    "quest":    not_ready,
    "shop":     not_ready,
}


@bot.message_handler(func=lambda m: m.text and not m.reply_to_message)
def command_dispatcher(message):
    """
    تنها نقطه ورود برای دستورات متنی.
    هم /castle انگلیسی و هم «قلعه» فارسی و هم «🏰 قلعه من» را می‌گیرد.
    """
    text = message.text.strip()
    key = None

    # حالت ۱: دستور انگلیسی با اسلش
    if text.startswith("/"):
        raw = text[1:].split("@")[0].split(" ")[0].lower()
        if raw in COMMAND_ROUTES:
            key = raw

    # حالت ۲: دستور فارسی (با/بدون ایموجی)
    if not key:
        key = resolve_persian(text)

    if not key:
        return  # متن ناشناخته — سکوت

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

    # اجرای Flask در پس‌زمینه
    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()

    print("🤖 ربات شاهان پارس (نسخه یکپارچه + ازدواج) در حال اجرا...")
    bot.infinity_polling()