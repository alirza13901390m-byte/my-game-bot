# ============================================================
# bot.py  —  شاهان پارس (نسخه نهایی بدون خطا)
# دکمه‌های شیشه‌ای + منوی فارسی + دستورات معتبر
# ============================================================

import os
import sqlite3
import threading
from datetime import datetime
from flask import Flask
import telebot
from telebot import types

# ---------------------- Flask Keep-Alive ----------------------
app = Flask(__name__)

@app.route('/')
def home():
    return "شاهان پارس زنده است 🏰"

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# ---------------------- تنظیمات ----------------------
TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# ---------------------- داده‌های ساده ----------------------
REALMS = {
    "pars":  {"name": "پارس",  "desc": "سرزمین اصلی هخامنشیان"},
    "mad":   {"name": "ماد",   "desc": "سرزمین کوهستانی و جنگلی"},
    "parth": {"name": "پارت",  "desc": "سرزمین سواران ماهر"},
    "sasan": {"name": "ساسان", "desc": "امپراتوری ساسانی"},
    "elam":  {"name": "ایلام", "desc": "سرزمین ابریشم و تجارت"},
}

# ---------------------- دیتابیس ----------------------
DB_PATH = "shahan_pars.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS players (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        name TEXT,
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
        created_at TEXT
    )''')
    conn.commit()
    conn.close()

def get_player(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM players WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    if row:
        cols = ["user_id","username","name","realm","level","xp","gold","wood",
                "stone","food","gem","silk","castle_level","last_collect","created_at"]
        return dict(zip(cols, row))
    return None

def save_player(player):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO players 
        (user_id,username,name,realm,level,xp,gold,wood,stone,food,gem,silk,castle_level,last_collect,created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (player["user_id"], player.get("username"), player.get("name"), player.get("realm"),
         player["level"], player["xp"], player["gold"], player["wood"], player["stone"],
         player["food"], player["gem"], player["silk"], player["castle_level"],
         player.get("last_collect"), player.get("created_at")))
    conn.commit()
    conn.close()

def format_resources(player):
    return (f"🪙 {player['gold']:,}   🪵 {player['wood']:,}   🪨 {player['stone']:,}\n"
            f"🍖 {player['food']:,}   💎 {player['gem']:,}   🧵 {player['silk']:,}")

# ============================================================
# منوها
# ============================================================
def main_reply_keyboard():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add("🏰 قلعه من", "⚔️ ارتش من")
    kb.add("🏗️ ساخت‌وساز", "💰 اقتصاد")
    kb.add("👑 قهرمانان", "📜 مأموریت‌ها")
    kb.add("🤝 اتحاد", "🔬 فناوری")
    kb.add("🛒 فروشگاه", "📊 وضعیت من")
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

# ============================================================
# ثبت دستورات (فقط انگلیسی - مهم!)
# ============================================================
def set_bot_commands():
    commands = [
        types.BotCommand("start", "شروع بازی و انتخاب قلمرو"),
        types.BotCommand("castle", "قلعه سلطنتی"),
        types.BotCommand("army", "ارتش و نیروها"),
        types.BotCommand("economy", "اقتصاد و منابع"),
        types.BotCommand("build", "ساخت‌وساز"),
        types.BotCommand("hero", "قهرمانان"),
        types.BotCommand("quest", "مأموریت‌ها"),
        types.BotCommand("alliance", "اتحادها"),
        types.BotCommand("tech", "فناوری"),
        types.BotCommand("shop", "فروشگاه"),
        types.BotCommand("status", "وضعیت بازیکن"),
        types.BotCommand("help", "راهنما"),
    ]
    bot.set_my_commands(commands)

# ============================================================
# هندلرها
# ============================================================

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    player = get_player(user_id)

    if not player:
        kb = types.InlineKeyboardMarkup(row_width=1)
        for rid, data in REALMS.items():
            kb.add(types.InlineKeyboardButton(
                f"🏞 {data['name']} — {data['desc']}",
                callback_data=f"realm_{rid}"
            ))
        bot.send_message(
            message.chat.id,
            "سلام فرمانروای جوان 👑\n\n"
            "به بازی <b>شاهان پارس</b> خوش آمدی!\n"
            "قلمرو خودت رو انتخاب کن:",
            reply_markup=kb
        )
    else:
        bot.send_message(
            message.chat.id,
            f"دوباره خوش اومدی <b>{player['name']}</b>!\n"
            f"قلمرو: <b>{REALMS[player['realm']]['name']}</b>\n\n"
            f"{format_resources(player)}",
            reply_markup=main_reply_keyboard()
        )

@bot.callback_query_handler(func=lambda c: c.data.startswith("realm_"))
def choose_realm(call):
    realm = call.data.split("_")[1]
    user_id = call.from_user.id
    name = call.from_user.first_name or "فرمانروا"

    player = {
        "user_id": user_id,
        "username": call.from_user.username,
        "name": name,
        "realm": realm,
        "level": 1,
        "xp": 0,
        "gold": 800,
        "wood": 600,
        "stone": 500,
        "food": 1000,
        "gem": 30,
        "silk": 10,
        "castle_level": 1,
        "last_collect": datetime.now().isoformat(),
        "created_at": datetime.now().isoformat()
    }
    save_player(player)

    bot.edit_message_text(
        f"✅ قلمرو <b>{REALMS[realm]['name']}</b> انتخاب شد!\n\nحالا امپراتوری‌ات رو بساز 🏰",
        call.message.chat.id, call.message.message_id
    )
    bot.send_message(call.message.chat.id, "منوی اصلی:", reply_markup=main_reply_keyboard())

# ---------------------- منوی پایین + دستورات ----------------------

@bot.message_handler(commands=['castle'])
@bot.message_handler(func=lambda m: m.text in ["🏰 قلعه من", "قلعه"])
def castle_handler(message):
    player = get_player(message.from_user.id)
    if not player:
        return bot.reply_to(message, "اول با /start وارد بازی شو.")
    
    text = (
        f"<b>🏰 قلعه سلطنتی سطح {player['castle_level']}</b>\n\n"
        f"فرمانروا: {player['name']}\n"
        f"قلمرو: {REALMS[player['realm']]['name']}\n\n"
        f"{format_resources(player)}"
    )
    kb = glassy_inline(
        ("⬆️ ارتقای قلعه", "upgrade_castle"),
        ("🏗️ ساختمان‌ها", "buildings_list"),
        ("📦 جمع‌آوری منابع", "collect")
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.message_handler(commands=['army'])
@bot.message_handler(func=lambda m: m.text in ["⚔️ ارتش من", "ارتش"])
def army_handler(message):
    text = (
        "<b>⚔️ ارتش شاهان پارس</b>\n\n"
        "🗡️ سرباز پارسی\n🏹 کماندار هخامنشی\n"
        "🐎 سواره‌نظام ساسانی\n🏗️ منجنیق\n🐘 فیل جنگی"
    )
    kb = glassy_inline(
        ("🛡️ آموزش نیرو", "train_units"),
        ("📋 لیست نیروها", "my_units"),
        ("⚔️ حمله", "attack_menu")
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.message_handler(commands=['economy'])
@bot.message_handler(func=lambda m: m.text in ["💰 اقتصاد", "اقتصاد"])
def economy_handler(message):
    player = get_player(message.from_user.id)
    if not player:
        return bot.reply_to(message, "اول /start بزن.")
    
    text = f"<b>💰 وضعیت اقتصادی</b>\n\n{format_resources(player)}"
    kb = glassy_inline(
        ("📦 جمع‌آوری منابع", "collect"),
        ("🏪 بازار تبریز", "market"),
        ("🧾 مالیات", "tax")
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.message_handler(commands=['build'])
@bot.message_handler(func=lambda m: m.text in ["🏗️ ساخت‌وساز", "ساخت"])
def build_handler(message):
    text = (
        "<b>🏗️ سیستم ساخت‌وساز</b>\n\n"
        "قلعه سلطنتی • مزرعه • معدن • پادگان\n"
        "میدان تیراندازی • آخور اسب • کارگاه\n"
        "بازار تبریز • انبار • دیوار دفاعی"
    )
    kb = glassy_inline(
        ("🏰 ارتقای قلعه", "upgrade_castle"),
        ("🌾 ساختمان اقتصادی", "eco_buildings"),
        ("⚔️ ساختمان نظامی", "mil_buildings")
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.message_handler(commands=['hero'])
@bot.message_handler(func=lambda m: m.text in ["👑 قهرمانان", "قهرمان"])
def heroes_handler(message):
    text = (
        "<b>👑 قهرمانان افسانه‌ای</b>\n\n"
        "👑 کوروش بزرگ\n🛡️ داریوش اول\n"
        "⚔️ رستم\n🏹 آرش کمانگیر"
    )
    kb = glassy_inline(
        ("👑 مشاهده قهرمانان", "heroes_list"),
        ("⬆️ ارتقای قهرمان", "upgrade_hero")
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.message_handler(commands=['quest'])
@bot.message_handler(func=lambda m: m.text in ["📜 مأموریت‌ها", "ماموریت"])
def quests_handler(message):
    text = (
        "<b>📜 مأموریت‌های روزانه</b>\n\n"
        "• جمع‌آوری ۵۰۰ غذا\n"
        "• آموزش ۱۰ سرباز\n"
        "• ارتقای یک ساختمان"
    )
    kb = glassy_inline(
        ("✅ دریافت پاداش", "claim_quests"),
        ("📅 مأموریت هفتگی", "weekly_quests")
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.message_handler(commands=['alliance'])
@bot.message_handler(func=lambda m: m.text in ["🤝 اتحاد", "اتحاد"])
def alliance_handler(message):
    bot.send_message(
        message.chat.id,
        "<b>🤝 سیستم اتحاد</b>\n\nبه زودی فعال می‌شود.",
        reply_markup=glassy_inline(
            ("➕ ساخت اتحاد", "create_alliance"),
            ("🔍 پیدا کردن اتحاد", "find_alliance")
        )
    )

@bot.message_handler(commands=['tech'])
@bot.message_handler(func=lambda m: m.text in ["🔬 فناوری", "فناوری"])
def tech_handler(message):
    bot.send_message(
        message.chat.id,
        "<b>🔬 درخت فناوری</b>\n\nکشاورزی • معدن‌کاری • آموزش نظامی\nمعماری ایرانی • فرمان سلطنتی",
        reply_markup=glassy_inline(
            ("🌳 مشاهده درخت", "tech_tree"),
            ("⬆️ تحقیق", "research")
        )
    )

@bot.message_handler(commands=['shop'])
@bot.message_handler(func=lambda m: m.text in ["🛒 فروشگاه", "فروشگاه"])
def shop_handler(message):
    text = (
        "<b>🛒 فروشگاه سلطنتی</b>\n\n"
        "💎 ۵۰ جواهر ← ۱۰۰۰ طلا\n"
        "💎 ۱۰۰ جواهر ← بسته منابع\n"
        "💎 ۲۰۰ جواهر ← قهرمان تصادفی"
    )
    kb = glassy_inline(
        ("💎 خرید جواهر", "buy_gem"),
        ("🎁 بسته‌های ویژه", "special_packs")
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.message_handler(commands=['status'])
@bot.message_handler(func=lambda m: m.text in ["📊 وضعیت من", "وضعیت"])
def status_handler(message):
    player = get_player(message.from_user.id)
    if not player:
        return bot.reply_to(message, "اول /start بزن.")
    
    text = (
        f"<b>📊 وضعیت فرمانروا {player['name']}</b>\n\n"
        f"🏞 قلمرو: {REALMS[player['realm']]['name']}\n"
        f"⭐ سطح: {player['level']} | XP: {player['xp']}\n"
        f"🏰 سطح قلعه: {player['castle_level']}\n\n"
        f"{format_resources(player)}"
    )
    bot.send_message(message.chat.id, text, reply_markup=main_reply_keyboard())

@bot.message_handler(commands=['help'])
def help_handler(message):
    text = (
        "<b>📖 راهنمای دستورات</b>\n\n"
        "/start — شروع بازی\n"
        "/castle — قلعه\n"
        "/army — ارتش\n"
        "/economy — اقتصاد\n"
        "/build — ساخت‌وساز\n"
        "/hero — قهرمانان\n"
        "/quest — مأموریت‌ها\n"
        "/alliance — اتحاد\n"
        "/tech — فناوری\n"
        "/shop — فروشگاه\n"
        "/status — وضعیت\n\n"
        "همچنین از دکمه‌های پایین صفحه استفاده کن."
    )
    bot.send_message(message.chat.id, text, reply_markup=main_reply_keyboard())

# ---------------------- کال‌بک‌ها ----------------------
@bot.callback_query_handler(func=lambda c: True)
def callback_handler(call):
    data = call.data
    if data == "collect":
        bot.answer_callback_query(call.id, "✅ منابع جمع شد", show_alert=False)
        bot.send_message(call.message.chat.id, "📦 منابع با موفقیت جمع‌آوری شد!")
    else:
        bot.answer_callback_query(call.id, "این بخش به زودی فعال می‌شود ⏳")

# ============================================================
# راه‌اندازی
# ============================================================
if __name__ == "__main__":
    init_db()
    set_bot_commands()
    print("✅ دستورات با موفقیت ثبت شد")

    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()

    print("🤖 ربات شاهان پارس در حال اجرا...")
    bot.infinity_polling()
