"""
🎮 بازی استراتژیک تلگرامی - نسخه ساده و کامل
نصب: pip install aiogram
اجرا: فقط TOKEN و OWNER_ID رو تنظیم کن، بعد python bot.py
"""

import asyncio, sqlite3, time, random
from datetime import datetime

from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BotCommand
)
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

# ═══════════════ تنظیمات ═══════════════
TOKEN = 9058983264:AAHeWuhjtxqJxXJAkt1HVMTfV5bkqhnEd6Q
OWNER_ID = 8461453111

# ═══════════════ داده‌های بازی ═══════════════

BUILDINGS = {
    "castle":      {"name": "قلعه",             "icon": "🏰"},
    "farm":        {"name": "مزرعه",            "icon": "🌾"},
    "gold_mine":   {"name": "معدن طلا",         "icon": "🪙"},
    "stone_mine":  {"name": "معدن سنگ",         "icon": "🪨"},
    "lumber":      {"name": "الوارگاه",         "icon": "🪵"},
    "barracks_inf":{"name": "آموزشگاه پیاده",   "icon": "⚔️"},
    "barracks_cav":{"name": "آموزشگاه سواره",   "icon": "🐎"},
    "barracks_arc":{"name": "آموزشگاه کمان",    "icon": "🏹"},
    "barracks_cat":{"name": "آموزشگاه منجنیق",  "icon": "💣"},
    "warehouse":   {"name": "انبار",            "icon": "📦"},
    "wall":        {"name": "دیوار",            "icon": "🧱"},
    "hospital":    {"name": "بیمارستان",        "icon": "🏥"},
    "college":     {"name": "کالج",             "icon": "🎓"},
}

TROOPS = {
    "inf1": {"name": "سرباز",              "cat": "inf", "power": 10},
    "inf2": {"name": "سرباز شجاع",         "cat": "inf", "power": 20},
    "inf3": {"name": "پیاده نظام",         "cat": "inf", "power": 40},
    "inf4": {"name": "پیاده نظام سایه",    "cat": "inf", "power": 80},
    "inf5": {"name": "گارد سنگین",         "cat": "inf", "power": 160},
    "inf6": {"name": "گارد جاویدان",       "cat": "inf", "power": 320},
    "inf7": {"name": "گارد آسمانی",        "cat": "inf", "power": 2000000, "owner": True},
    "cav1": {"name": "اسب سوار",           "cat": "cav", "power": 15},
    "cav2": {"name": "اسب سوار باهوش",     "cat": "cav", "power": 30},
    "cav3": {"name": "اسب سوار تنومند",    "cat": "cav", "power": 60},
    "cav4": {"name": "سوار کار سپیده دم",  "cat": "cav", "power": 120},
    "cav5": {"name": "شوالیه سفید",        "cat": "cav", "power": 240},
    "cav6": {"name": "شوالیه سلطنتی",      "cat": "cav", "power": 480},
    "cav7": {"name": "شوالیه آسمانی",      "cat": "cav", "power": 2000000, "owner": True},
    "arc1": {"name": "کمان دار",           "cat": "arc", "power": 12},
    "arc2": {"name": "کمان دار بی همتا",   "cat": "arc", "power": 24},
    "arc3": {"name": "کمان دار جاوید",     "cat": "arc", "power": 48},
    "arc4": {"name": "کمان دار حرفه ای",   "cat": "arc", "power": 96},
    "arc5": {"name": "کمان دار زره پوش",   "cat": "arc", "power": 192},
    "arc6": {"name": "شبح کمان دار",       "cat": "arc", "power": 384},
    "arc7": {"name": "آسترا",              "cat": "arc", "power": 2000000, "owner": True},
    "cat1": {"name": "منجنیق چوبی",        "cat": "cat", "power": 20},
    "cat2": {"name": "منجنیق حلبی",        "cat": "cat", "power": 40},
    "cat3": {"name": "منجنیق آهنی",        "cat": "cat", "power": 80},
    "cat4": {"name": "منجنیق آلومینیومی",  "cat": "cat", "power": 160},
    "cat5": {"name": "منجنیق مسی",         "cat": "cat", "power": 320},
    "cat6": {"name": "منجنیق طلایی",       "cat": "cat", "power": 640},
    "cat7": {"name": "منجنیق فولادی",      "cat": "cat", "power": 2000000, "owner": True},
}

ANIMALS = {
    "drg": {"name": "اژدها",     "price": 5000, "power": 500},
    "smr": {"name": "سیمرغ",     "price": 3500, "power": 400},
    "phx": {"name": "ققنوس",     "price": 2500, "power": 350},
    "lon": {"name": "شیر",       "price": 1500, "power": 300},
    "elp": {"name": "فیل جنگی",  "price": 1200, "power": 250},
    "wlf": {"name": "گرگ",       "price": 800,  "power": 150},
    "egl": {"name": "عقاب",      "price": 600,  "power": 120},
    "lpd": {"name": "پلنگ",      "price": 500,  "power": 100},
    "rno": {"name": "کرگدن",     "price": 400,  "power": 90},
    "sdm": {"name": "دیو سنگی",  "price": 300,  "power": 80},
}

ITEMS = {
    "swd": {"name": "شمشیر",       "price": 500, "research": True},
    "arm": {"name": "زره",         "price": 500, "research": True},
    "shr": {"name": "اسب چابک",    "price": 800, "research": True},
    "gun": {"name": "تفنگ",        "price": 700, "research": True},
    "bow": {"name": "کمان جنگی",   "price": 600, "research": True},
    "hlm": {"name": "کلاه خود",    "price": 400, "research": True},
    "bts": {"name": "چکمه سرعت",   "price": 400, "research": True},
    "shd": {"name": "سپر صلح",     "price": 1000, "research": False},
    "ins": {"name": "کتیبه",       "price": 2000, "research": False},
}

COMMANDERS = {
    "cyr": {"name": "کوروش",        "desc": "+۳۰٪ منابع"},
    "dar": {"name": "داریوش",       "desc": "+۲۵٪ طلا"},
    "ara": {"name": "آرش",          "desc": "+۳۰٪ کمان‌دار"},
    "ros": {"name": "رستم",         "desc": "+۳۰٪ پیاده"},
    "soh": {"name": "سهراب",        "desc": "+۲۰٪ حمله"},
    "sor": {"name": "سورنا",        "desc": "+۲۵٪ سرعت"},
    "ari": {"name": "آریوبرزن",     "desc": "+۲۵٪ دفاع"},
    "bab": {"name": "بابک",         "desc": "+۲۰٪ دفاع، +۱۰٪ حمله"},
    "yag": {"name": "یعقوب لیث",    "desc": "+۳۰٪ سرعت آموزش"},
    "nad": {"name": "نادرشاه",      "desc": "+۳۵٪ حمله"},
}

REALMS = ["غرب", "شرق", "جنوب", "شمال"]

# ═══════════════ دیتابیس ═══════════════
DB = "game.db"

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    conn = db()
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY, username TEXT, kingdom TEXT,
        gold INTEGER DEFAULT 0, stone INTEGER DEFAULT 0, wood INTEGER DEFAULT 0,
        food INTEGER DEFAULT 0, gems INTEGER DEFAULT 0, commander TEXT,
        mines_ts INTEGER DEFAULT 0, daily_ts INTEGER DEFAULT 0,
        last_attack INTEGER DEFAULT 0, peace_until INTEGER DEFAULT 0,
        banned INTEGER DEFAULT 0, created_at INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS buildings (
        user_id INTEGER, building TEXT, level INTEGER DEFAULT 1,
        upgrade_until INTEGER DEFAULT 0, PRIMARY KEY (user_id, building)
    );
    CREATE TABLE IF NOT EXISTS troops (
        user_id INTEGER, troop TEXT, count INTEGER DEFAULT 0,
        PRIMARY KEY (user_id, troop)
    );
    CREATE TABLE IF NOT EXISTS training_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
        troop TEXT, count INTEGER, finish_at INTEGER
    );
    CREATE TABLE IF NOT EXISTS animals (
        user_id INTEGER, animal TEXT, count INTEGER DEFAULT 0,
        PRIMARY KEY (user_id, animal)
    );
    CREATE TABLE IF NOT EXISTS hospital (
        user_id INTEGER, troop TEXT, count INTEGER DEFAULT 0,
        PRIMARY KEY (user_id, troop)
    );
    CREATE TABLE IF NOT EXISTS research (
        user_id INTEGER, item TEXT, level INTEGER DEFAULT 0,
        PRIMARY KEY (user_id, item)
    );
    CREATE TABLE IF NOT EXISTS research_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
        item TEXT, target INTEGER, finish_at INTEGER
    );
    CREATE TABLE IF NOT EXISTS inventory (
        user_id INTEGER, item TEXT, count INTEGER DEFAULT 0,
        PRIMARY KEY (user_id, item)
    );
    CREATE TABLE IF NOT EXISTS attacks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, attacker INTEGER, defender INTEGER,
        arrive_at INTEGER, resolved INTEGER DEFAULT 0, result TEXT, ts INTEGER
    );
    CREATE TABLE IF NOT EXISTS realms (name TEXT PRIMARY KEY, owner INTEGER);
    """)
    for r in REALMS:
        c.execute("INSERT OR IGNORE INTO realms (name, owner) VALUES (?, NULL)", (r,))
    conn.commit()
    conn.close()

# ═══════════════ کمکی‌ها ═══════════════
def fmt(n): return f"{int(n):,}"

def pbar(cur, mx, length=10):
    if mx <= 0: return "░" * length
    f = min(int(cur / mx * length), length)
    return "█" * f + "░" * (length - f)

def frame(title, body):
    return f"╭─── {title} ───╮\n{body}\n╰─────────────╯"

def is_owner(uid): return uid == OWNER_ID

def ensure_user(uid, username):
    conn = db(); c = conn.cursor()
    c.execute("SELECT 1 FROM users WHERE user_id=?", (uid,))
    if c.fetchone():
        conn.close(); return False
    now = int(time.time())
    kingdom = f"پادشاهی {username}" if username else "پادشاهی جدید"
    c.execute("""INSERT INTO users
        (user_id,username,kingdom,gold,stone,wood,food,gems,mines_ts,created_at)
        VALUES (?,?,?,2000,500,500,1000,50,?,?)""",
        (uid, username, kingdom, now, now))
    for b in BUILDINGS:
        c.execute("INSERT INTO buildings (user_id,building,level) VALUES (?,?,1)", (uid, b))
    c.execute("INSERT INTO troops VALUES (?, 'inf1', 50)", (uid,))
    c.execute("INSERT INTO troops VALUES (?, 'cav1', 20)", (uid,))
    c.execute("INSERT INTO troops VALUES (?, 'arc1', 30)", (uid,))
    conn.commit()
    if uid == OWNER_ID:
        give_owner_pack(uid, conn)
    conn.close()
    return True

def give_owner_pack(uid, conn=None):
    own = conn is None
    if own: conn = db()
    c = conn.cursor()
    c.execute("""UPDATE users SET gold=1000000000, stone=1000000000,
        wood=1000000000, food=1000000000, gems=1000000 WHERE user_id=?""", (uid,))
    c.execute("UPDATE buildings SET level=25 WHERE user_id=?", (uid,))
    for t in ["inf7", "cav7", "arc7", "cat7"]:
        c.execute("INSERT OR REPLACE INTO troops VALUES (?,?,2000000)", (uid, t))
    for item in ITEMS:
        if ITEMS[item]["research"]:
            c.execute("INSERT OR REPLACE INTO research VALUES (?,?,25)", (uid, item))
    conn.commit()
    if own: conn.close()

def get_user(uid):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    r = c.fetchone(); conn.close()
    return dict(r) if r else None

def set_user(uid, **kw):
    if not kw: return
    conn = db(); c = conn.cursor()
    keys = ", ".join(f"{k}=?" for k in kw)
    c.execute(f"UPDATE users SET {keys} WHERE user_id=?", (*kw.values(), uid))
    conn.commit(); conn.close()

def get_buildings(uid):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM buildings WHERE user_id=?", (uid,))
    rows = c.fetchall(); conn.close()
    return {r["building"]: dict(r) for r in rows}

def get_building(uid, name):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM buildings WHERE user_id=? AND building=?", (uid, name))
    r = c.fetchone(); conn.close()
    return dict(r) if r else {"level": 1, "upgrade_until": 0}

def set_building(uid, name, level=None, upgrade_until=None):
    conn = db(); c = conn.cursor()
    if level is not None:
        c.execute("UPDATE buildings SET level=? WHERE user_id=? AND building=?", (level, uid, name))
    if upgrade_until is not None:
        c.execute("UPDATE buildings SET upgrade_until=? WHERE user_id=? AND building=?", (upgrade_until, uid, name))
    conn.commit(); conn.close()

def get_troops(uid):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM troops WHERE user_id=?", (uid,))
    rows = c.fetchall(); conn.close()
    return {r["troop"]: r["count"] for r in rows}

def add_troop(uid, troop, n):
    conn = db(); c = conn.cursor()
    c.execute("SELECT count FROM troops WHERE user_id=? AND troop=?", (uid, troop))
    r = c.fetchone()
    if r:
        c.execute("UPDATE troops SET count=count+? WHERE user_id=? AND troop=?", (n, uid, troop))
    else:
        c.execute("INSERT INTO troops VALUES (?,?,?)", (uid, troop, n))
    conn.commit(); conn.close()

def sub_troop(uid, troop, n):
    conn = db(); c = conn.cursor()
    c.execute("UPDATE troops SET count=MAX(0, count-?) WHERE user_id=? AND troop=?", (n, uid, troop))
    conn.commit(); conn.close()

def set_troop(uid, troop, n):
    conn = db(); c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO troops VALUES (?,?,?)", (uid, troop, n))
    conn.commit(); conn.close()

def get_hospital(uid):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM hospital WHERE user_id=?", (uid,))
    rows = c.fetchall(); conn.close()
    return {r["troop"]: r["count"] for r in rows}

def add_hospital(uid, troop, n):
    conn = db(); c = conn.cursor()
    c.execute("SELECT count FROM hospital WHERE user_id=? AND troop=?", (uid, troop))
    r = c.fetchone()
    if r:
        c.execute("UPDATE hospital SET count=count+? WHERE user_id=? AND troop=?", (n, uid, troop))
    else:
        c.execute("INSERT INTO hospital VALUES (?,?,?)", (uid, troop, n))
    conn.commit(); conn.close()

def get_research(uid):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM research WHERE user_id=?", (uid,))
    rows = c.fetchall(); conn.close()
    return {r["item"]: r["level"] for r in rows}

def get_research_level(uid, item):
    conn = db(); c = conn.cursor()
    c.execute("SELECT level FROM research WHERE user_id=? AND item=?", (uid, item))
    r = c.fetchone(); conn.close()
    return r["level"] if r else 0

def set_research(uid, item, lvl):
    conn = db(); c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO research VALUES (?,?,?)", (uid, item, lvl))
    conn.commit(); conn.close()

def get_animals(uid):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM animals WHERE user_id=?", (uid,))
    rows = c.fetchall(); conn.close()
    return {r["animal"]: r["count"] for r in rows}

def add_animal(uid, animal, n=1):
    conn = db(); c = conn.cursor()
    c.execute("SELECT count FROM animals WHERE user_id=? AND animal=?", (uid, animal))
    r = c.fetchone()
    if r:
        c.execute("UPDATE animals SET count=count+? WHERE user_id=? AND animal=?", (n, uid, animal))
    else:
        c.execute("INSERT INTO animals VALUES (?,?,?)", (uid, animal, n))
    conn.commit(); conn.close()

def get_inventory(uid):
    conn = db(); c = conn.cursor()
    c.execute("SELECT * FROM inventory WHERE user_id=?", (uid,))
    rows = c.fetchall(); conn.close()
    return {r["item"]: r["count"] for r in rows}

def add_item(uid, item, n=1):
    conn = db(); c = conn.cursor()
    c.execute("SELECT count FROM inventory WHERE user_id=? AND item=?", (uid, item))
    r = c.fetchone()
    if r:
        c.execute("UPDATE inventory SET count=count+? WHERE user_id=? AND item=?", (n, uid, item))
    else:
        c.execute("INSERT INTO inventory VALUES (?,?,?)", (uid, item, n))
    conn.commit(); conn.close()

# ═══════════════ محاسبات بازی ═══════════════
def upgrade_time(level): return level * 5  # ثانیه
def upgrade_cost(level):
    return {"gold": 100*level, "stone": 50*level, "wood": 50*level}

def army_cap(uid):
    b = get_building(uid, "barracks_inf")
    return 1000 + (b["level"] - 1) * 1625

def army_count(uid):
    total = 0
    for t, n in get_troops(uid).items():
        if not TROOPS.get(t, {}).get("owner"):
            total += n
    return total

def farm_levels(uid):
    b = get_buildings(uid)
    return {
        "gold": b["gold_mine"]["level"],
        "stone": b["stone_mine"]["level"],
        "wood": b["lumber"]["level"],
        "food": b["farm"]["level"],
    }

def warehouse_level(uid):
    return get_building(uid, "warehouse")["level"]

def mine_pool(uid):
    """محاسبه منابع آماده در استخر"""
    u = get_user(uid)
    if not u: return {"gold":0,"stone":0,"wood":0,"food":0}
    levels = farm_levels(uid)
    cap = 10000 * warehouse_level(uid)
    elapsed = max(0, int(time.time()) - u["mines_ts"])
    hours = elapsed / 3600
    pool = {}
    for res, lvl in levels.items():
        pool[res] = min(int(1000 * lvl * hours), cap)
    return pool

def compute_power(uid, defense=False):
    """محاسبه قدرت ارتش"""
    troops = get_troops(uid)
    user = get_user(uid)
    res = get_research(uid)
    power = 0
    for t, n in troops.items():
        if n <= 0: continue
        p = TROOPS.get(t, {}).get("power", 0) * n
        # bonus پیاده
        if TROOPS[t]["cat"] == "inf" and user["commander"] == "ros":
            p *= 1.30
        # bonus کمان
        if TROOPS[t]["cat"] == "arc" and user["commander"] == "ara":
            p *= 1.30
        power += p
    # bonus آیتم‌ها
    atk_bonus = 1.0
    def_bonus = 1.0
    if "swd" in res: atk_bonus += res["swd"] * 0.01
    if "gun" in res: atk_bonus += res["gun"] * 0.02
    if "bow" in res: atk_bonus += res["bow"] * 0.015
    if "arm" in res: def_bonus += res["arm"] * 0.01
    if "hlm" in res: def_bonus += res["hlm"] * 0.005
    # bonus فرمانروا
    cm = user["commander"]
    if not defense:
        if cm in ("soh",): atk_bonus *= 1.20
        if cm in ("nad",): atk_bonus *= 1.35
        if cm in ("bab",): atk_bonus *= 1.10
        power = int(power * atk_bonus)
    else:
        if cm == "ari": def_bonus *= 1.25
        if cm == "bab": def_bonus *= 1.20
        power = int(power * def_bonus)
    return power

def battle_rps_bonus(attacker_troops, defender_troops):
    """برتری سنگ-کاغذ-قیچی"""
    def cat_count(troops, cat):
        return sum(n for t, n in troops.items()
                   if TROOPS.get(t, {}).get("cat") == cat)
    a_inf = cat_count(attacker_troops, "inf")
    a_cav = cat_count(attacker_troops, "cav")
    a_arc = cat_count(attacker_troops, "arc")
    d_inf = cat_count(defender_troops, "inf")
    d_cav = cat_count(defender_troops, "cav")
    d_arc = cat_count(defender_troops, "arc")
    bonus = 1.0
    if a_inf > d_cav: bonus *= 1.15
    if a_cav > d_arc: bonus *= 1.15
    if a_arc > d_inf: bonus *= 1.15
    return bonus

def is_protected(uid):
    u = get_user(uid)
    if not u: return False
    return u["peace_until"] > int(time.time())

# ═══════════════ کیبوردها ═══════════════
def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏰 پادشاهی من", callback_data="k"),
         InlineKeyboardButton(text="⚔️ ارتش", callback_data="a")],
        [InlineKeyboardButton(text="🏗 ساختمان‌ها", callback_data="b"),
         InlineKeyboardButton(text="📦 خزانه", callback_data="kh")],
        [InlineKeyboardButton(text="⛏ معدن‌ها", callback_data="mi"),
         InlineKeyboardButton(text="🎓 کالج", callback_data="ko")],
        [InlineKeyboardButton(text="🛒 بازار", callback_data="bm"),
         InlineKeyboardButton(text="👑 فرمانروا", callback_data="cm")],
        [InlineKeyboardButton(text="🗡 حمله", callback_data="at"),
         InlineKeyboardButton(text="👁 جاسوسی", callback_data="sc")],
        [InlineKeyboardButton(text="📜 گزارش‌ها", callback_data="rp"),
         InlineKeyboardButton(text="🏆 برترین‌ها", callback_data="tp")],
        [InlineKeyboardButton(text="🎁 جایزه روزانه", callback_data="dl"),
         InlineKeyboardButton(text="🗺 قلمروها", callback_data="rl")],
        [InlineKeyboardButton(text="💊 بیمارستان", callback_data="hp"),
         InlineKeyboardButton(text="🐉 حیوانات", callback_data="an")],
    ])

def back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 بازگشت به منو", callback_data="m")]
    ])

# ═══════════════ هندلرها ═══════════════
router = Router()
user_state = {}  # {uid: state}

def get_uid(user): return user.id

def get_username(user):
    return user.username or user.first_name or f"user{user.id}"

@router.message(F.text)
async def handle_text(message: Message):
    uid = message.from_user.id
    text = (message.text or "").strip()
    if text.startswith("/"): text = text[1:]
    low = text.lower()
    
    # بررسی state
    if uid in user_state:
        await handle_state(message, user_state[uid])
        return
    
    # بررسی بن
    u = get_user(uid)
    if u and u["banned"]:
        await message.answer("🚫 شما از بازی محروم شده‌اید.")
        return
    
    # دستورات
    CMDS = {
        "start": cmd_start, "شروع": cmd_start,
        "menu": cmd_menu, "منو": cmd_menu,
        "id": cmd_id, "ایدی": cmd_id, "آیدی": cmd_id,
        "me": cmd_kingdom, "من": cmd_kingdom,
        "khazane": cmd_khazane, "
