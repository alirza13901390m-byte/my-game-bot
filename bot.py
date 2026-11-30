
import os
import time
import math
import logging

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

# ============================================================
# ⚙️ تنظیمات اصلی بازی
# ============================================================

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

ADMIN_ID = 8461453111

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)

GAME_NAME = "Kingdoms of War"

# ============================================================
# 🏰 تنظیمات ساختمان‌ها
# برای اضافه کردن ساختمان جدید، فقط این قسمت را تغییر بده
# ============================================================

BUILDINGS_DATA = {

    # گروه اول: فرماندهی و نظامی

    "castle": {
        "name": "قلعه سلطنتی 🏰",
        "cat": "main",
        "max": 30,
        "req": None,
        "cost": {"wood": 500, "stone": 500},
        "time": 60
    },

    "barracks": {
        "name": "سربازخانه ⚔️",
        "cat": "military",
        "max": 30,
        "req": 1,
        "cost": {"wood": 300, "stone": 200},
        "time": 90
    },

    "archery": {
        "name": "میدان کمانداران 🏹",
        "cat": "military",
        "max": 30,
        "req": 2,
        "cost": {"wood": 400, "stone": 150},
        "time": 100
    },

    "stable": {
        "name": "اصطبل سواره‌نظام 🐎",
        "cat": "military",
        "max": 30,
        "req": 3,
        "cost": {"wood": 500, "stone": 300},
        "time": 120
    },

    "workshop": {
        "name": "کارگاه محاصره 🛠️",
        "cat": "military",
        "max": 30,
        "req": 5,
        "cost": {"wood": 700, "stone": 500},
        "time": 180
    },

    # گروه دوم: منابع اقتصادی

    "farm": {
        "name": "مزرعه گندم 🌾",
        "cat": "economy",
        "max": 30,
        "req": 1,
        "cost": {"wood": 150},
        "time": 60
    },

    "lumber": {
        "name": "کارگاه چوب‌بری 🪵",
        "cat": "economy",
        "max": 30,
        "req": 1,
        "cost": {"wood": 200},
        "time": 70
    },

    "quarry": {
        "name": "معدن سنگ 🪨",
        "cat": "economy",
        "max": 30,
        "req": 2,
        "cost": {"wood": 250},
        "time": 90
    },

    "iron_mine": {
        "name": "معدن آهن ⛓️",
        "cat": "economy",
        "max": 30,
        "req": 5,
        "cost": {"wood": 400, "stone": 300},
        "time": 120
    },

    # گروه سوم: دفاعی

    "wall": {
        "name": "دیوار دفاعی 🧱",
        "cat": "defense",
        "max": 30,
        "req": 2,
        "cost": {"wood": 300, "stone": 400},
        "time": 120
    },

    "watchtower": {
        "name": "برج مراقبت 🔭",
        "cat": "defense",
        "max": 30,
        "req": 3,
        "cost": {"wood": 350, "stone": 350},
        "time": 130
    },

    # گروه چهارم: پشتیبانی

    "warehouse": {
        "name": "انبار منابع 📦",
        "cat": "support",
        "max": 30,
        "req": 1,
        "cost": {"wood": 250, "stone": 100},
        "time": 75
    },

    "hospital": {
        "name": "بیمارستان 🏥",
        "cat": "support",
        "max": 30,
        "req": 4,
        "cost": {"wood": 500, "stone": 350},
        "time": 150
    },

    "academy": {
        "name": "آکادمی تحقیقاتی 📚",
        "cat": "support",
        "max": 30,
        "req": 5,
        "cost": {"wood": 600, "stone": 400},
        "time": 180
    }
}

# ============================================================
# 💰 تنظیمات منابع بازی
# ============================================================

RESOURCES = {
    "food": "غذا 🌾",
    "wood": "چوب 🪵",
    "stone": "سنگ 🪨",
    "iron": "آهن ⛓️",
    "gold": "طلا 🪙"
}

STARTING_RESOURCES = {
    "food": 5000,
    "wood": 5000,
    "stone": 3000,
    "iron": 1000,
    "gold": 500
}

# ============================================================
# 👤 اطلاعات اولیه بازیکنان
# ============================================================

PLAYERS = {}

def create_player(user):
    """ساخت قلمرو جدید برای بازیکن"""

    player_id = user.id

    if player_id not in PLAYERS:

        PLAYERS[player_id] = {
            "username": user.username or user.first_name,
            "kingdom": f"قلمرو {user.first_name}",
            "level": 1,

            "resources": STARTING_RESOURCES.copy(),

            "buildings": {
                key: {
                    "level": 0,
                    "upgrade_end": 0
                }
                for key in BUILDINGS_DATA
            },

            "troops": {
                "infantry": 0,
                "archers": 0,
                "cavalry": 0,
                "siege": 0
            },

            "created_at": time.time()
        }

        # قلعه اولیه بازیکن
        PLAYERS[player_id]["buildings"]["castle"]["level"] = 1

    return PLAYERS[player_id]


# ============================================================
# 🔧 توابع محاسباتی بازی
# ============================================================

def get_building_cost(building_key, level):

    building = BUILDINGS_DATA[building_key]

    multiplier = 1.5 ** max(0, level - 1)

    return {
        resource: int(amount * multiplier)
        for resource, amount in building["cost"].items()
    }


def get_upgrade_time(building_key, level):

    base_time = BUILDINGS_DATA[building_key]["time"]

    return int(base_time * (1.5 ** max(0, level - 1)))


def format_number(number):

    return f"{int(number):,}"


# ============================================================
# 🏠 صفحه شروع بازی
# ============================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    player = create_player(user)

    keyboard = [
        [
            InlineKeyboardButton(
                "🏰 ورود به قلمرو",
                callback_data="kingdom"
            )
        ],
        [
            InlineKeyboardButton(
                "🏗️ ساختمان‌ها",
                callback_data="buildings"
            )
        ],
        [
            InlineKeyboardButton(
                "💰 منابع",
                callback_data="resources"
            )
        ]
    ]

    await update.message.reply_text(
        f"⚔️ به {GAME_NAME} خوش آمدی!\n\n"
        f"👑 فرمانروا: {player['username']}\n"
        f"🏰 {player['kingdom']}\n"
        f"⭐ سطح قلمرو: {player['level']}\n\n"
        "برای شروع بازی یکی از گزینه‌ها را انتخاب کن:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# 📌 مدیریت دکمه‌های اصلی
# بخش بعدی در ادامه این فایل اضافه می‌شود
# ============================================================

# ==============================
# بخش دوم: منوی ساختمان‌ها و ارتقا
# ==============================

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest


def finish_upgrades(player):
    """تکمیل ارتقاهایی که زمانشان تمام شده است."""
    now = time.time()

    for building_id, building in player["buildings"].items():
        upgrading = building.get("upgrading")

        if upgrading and upgrading["end_time"] <= now:
            building["level"] += 1
            building["upgrading"] = None


def get_building_name(building_id):
    return BUILDINGS_DATA[building_id]["name"]


def get_remaining_time(end_time):
    remaining = max(0, int(end_time - time.time()))

    hours = remaining // 3600
    minutes = (remaining % 3600) // 60
    seconds = remaining % 60

    if hours:
        return f"{hours} ساعت و {minutes} دقیقه"
    if minutes:
        return f"{minutes} دقیقه و {seconds} ثانیه"

    return f"{seconds} ثانیه"


def can_upgrade(player, building_id):
    """بررسی شرایط لازم برای ارتقای ساختمان."""
    building_data = BUILDINGS_DATA[building_id]
    current = player["buildings"][building_id]

    finish_upgrades(player)

    if current["level"] >= building_data["max"]:
        return False, "این ساختمان به حداکثر سطح رسیده است."

    if current.get("upgrading"):
        return False, "این ساختمان در حال ارتقا است."

    castle_level = player["buildings"]["castle"]["level"]

    if building_data["req"] and castle_level < building_data["req"]:
        return False, f"برای این ارتقا، قلعه باید سطح {building_data['req']} باشد."

    cost = get_building_cost(building_id, current["level"])

    for resource, amount in cost.items():
        if player["resources"].get(resource, 0) < amount:
            return False, "منابع کافی برای ارتقا نداری."

    return True, "امکان ارتقا وجود دارد."


def building_keyboard(building_id):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "⬆️ ارتقای ساختمان",
                callback_data=f"up:{building_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "🔙 بازگشت به ساختمان‌ها",
                callback_data="buildings"
            )
        ],
        [
            InlineKeyboardButton(
                "🏠 منوی اصلی",
                callback_data="menu"
            )
        ]
    ])


async def show_buildings(query, player):
    finish_upgrades(player)

    keyboard = [
        [InlineKeyboardButton("🏰 ساختمان‌های اصلی", callback_data="bcat:main")],
        [InlineKeyboardButton("⚔️ ساختمان‌های نظامی", callback_data="bcat:military")],
        [InlineKeyboardButton("🌾 ساختمان‌های اقتصادی", callback_data="bcat:economy")],
        [InlineKeyboardButton("🛡 ساختمان‌های دفاعی", callback_data="bcat:defense")],
        [InlineKeyboardButton("🔧 ساختمان‌های پشتیبانی", callback_data="bcat:support")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="menu")]
    ]

    await query.edit_message_text(
        "🏗 **مدیریت ساختمان‌ها**\n\n"
        "یک دسته را انتخاب کن:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )


async def show_building_category(query, player, category):
    finish_upgrades(player)

    keyboard = []

    for building_id, data in BUILDINGS_DATA.items():
        if data["cat"] != category:
            continue

        level = player["buildings"][building_id]["level"]
        upgrading = player["buildings"][building_id].get("upgrading")

        status = " 🔨" if upgrading else ""
        button_text = f"{data['name']} | سطح {level}{status}"

        keyboard.append([
            InlineKeyboardButton(
                button_text,
                callback_data=f"bld:{building_id}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton("🔙 بازگشت به دسته‌ها", callback_data="buildings")
    ])

    await query.edit_message_text(
        "🏗 ساختمان‌های این دسته:\n\n"
        "برای مشاهده اطلاعات هر ساختمان روی آن بزن:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_building_details(query, player, building_id):
    if building_id not in BUILDINGS_DATA:
        await query.answer("ساختمان پیدا نشد.", show_alert=True)
        return

    finish_upgrades(player)

    data = BUILDINGS_DATA[building_id]
    current = player["buildings"][building_id]

    level = current["level"]
    upgrading = current.get("upgrading")

    text = (
        f"{data['name']}\n\n"
        f"📊 سطح فعلی: {level}\n"
        f"🏆 حداکثر سطح: {data['max']}\n"
    )

    if upgrading:
        text += (
            "\n🔨 وضعیت: در حال ارتقا\n"
            f"⏳ زمان باقی‌مانده: "
            f"{get_remaining_time(upgrading['end_time'])}\n"
        )
    elif level >= data["max"]:
        text += "\n✅ این ساختمان به حداکثر سطح رسیده است."
    else:
        cost = get_building_cost(building_id, level)
        upgrade_time = get_upgrade_time(building_id, level)

        text += "\n💰 هزینه ارتقای بعدی:\n"

        for resource, amount in cost.items():
            text += f"• {resource}: {format_number(amount)}\n"

        text += f"\n⏱ زمان ارتقا: {upgrade_time} ثانیه\n"

        if data["req"]:
            text += f"🏰 سطح موردنیاز قلعه: {data['req']}\n"

    await query.edit_message_text(
        text,
        reply_markup=building_keyboard(building_id)
    )


async def upgrade_building(query, player, building_id):
    if building_id not in BUILDINGS_DATA:
        await query.answer("ساختمان نامعتبر است.", show_alert=True)
        return

    finish_upgrades(player)

    allowed, message = can_upgrade(player, building_id)

    if not allowed:
        await query.answer(message, show_alert=True)
        return

    current = player["buildings"][building_id]
    cost = get_building_cost(building_id, current["level"])
    upgrade_time = get_upgrade_time(building_id, current["level"])

    # کسر منابع
    for resource, amount in cost.items():
        player["resources"][resource] -= amount

    # ثبت زمان پایان ارتقا
    current["upgrading"] = {
        "end_time": time.time() + upgrade_time
    }

    await query.edit_message_text(
        f"🔨 ارتقای {get_building_name(building_id)} شروع شد!\n\n"
        f"⏳ زمان ارتقا: {upgrade_time} ثانیه\n"
        f"📊 سطح فعلی: {current['level']}\n\n"
        "بعد از پایان زمان، سطح ساختمان افزایش پیدا می‌کند.",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🏗 بازگشت به ساختمان‌ها",
                    callback_data="buildings"
                )
            ],
            [
                InlineKeyboardButton(
                    "🏠 منوی اصلی",
                    callback_data="menu"
                )
            ]
        ])
    )


async def show_resources(query, player):
    finish_upgrades(player)

    resources = player["resources"]

    text = (
        "📦 **انبار منابع**\n\n"
        f"🪵 چوب: {format_number(resources.get('wood', 0))}\n"
        f"🪨 سنگ: {format_number(resources.get('stone', 0))}\n"
        f"⚙️ آهن: {format_number(resources.get('iron', 0))}\n"
        f"🌾 غذا: {format_number(resources.get('food', 0))}\n"
        f"🥇 طلا: {format_number(resources.get('gold', 0))}\n"
    )

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 بازگشت", callback_data="menu")]
        ]),
        parse_mode="Markdown"
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user = query.from_user
    player = create_player(user)

    finish_upgrades(player)

    data = query.data

    if data == "menu":
        await show_main_menu(query, player)

    elif data == "buildings":
        await show_buildings(query, player)

    elif data == "resources":
        await show_resources(query, player)

    elif data.startswith("bcat:"):
        category = data.split(":", 1)[1]
        await show_building_category(query, player, category)

    elif data.startswith("bld:"):
        building_id = data.split(":", 1)[1]
        await show_building_details(query, player, building_id)

    elif data.startswith("up:"):
        building_id = data.split(":", 1)[1]
        await upgrade_building(query, player, building_id)
    
# ==============================
# بخش سوم: منوی اصلی و وضعیت قلمرو
# ==============================

def get_player_name(user):
    return user.first_name or "فرمانروا"


def get_kingdom_level(player):
    return player["buildings"]["castle"]["level"]


def get_building_count(player):
    return len(player["buildings"])


def get_upgrading_count(player):
    finish_upgrades(player)

    count = 0

    for building in player["buildings"].values():
        if building.get("upgrading"):
            count += 1

    return count


def create_main_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                "🏗 ساختمان‌ها",
                callback_data="buildings"
            ),
            InlineKeyboardButton(
                "📦 منابع",
                callback_data="resources"
            )
        ],
        [
            InlineKeyboardButton(
                "🏰 قلمرو من",
                callback_data="kingdom"
            ),
            InlineKeyboardButton(
                "👤 پروفایل",
                callback_data="profile"
            )
        ],
        [
            InlineKeyboardButton(
                "⚔️ ارتش",
                callback_data="army"
            ),
            InlineKeyboardButton(
                "🛡 دفاع",
                callback_data="defense"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


async def show_main_menu(query, player):
    finish_upgrades(player)

    castle_level = get_kingdom_level(player)
    resources = player["resources"]

    text = (
        "👑 **به پادشاهی خودت خوش آمدی!**\n\n"
        f"🏰 سطح قلعه: {castle_level}\n"
        f"🪵 چوب: {format_number(resources.get('wood', 0))}\n"
        f"🪨 سنگ: {format_number(resources.get('stone', 0))}\n"
        f"⚙️ آهن: {format_number(resources.get('iron', 0))}\n"
        f"🌾 غذا: {format_number(resources.get('food', 0))}\n"
        f"🥇 طلا: {format_number(resources.get('gold', 0))}\n\n"
        "از منوی زیر یک بخش را انتخاب کن:"
    )

    await query.edit_message_text(
        text,
        reply_markup=create_main_keyboard(),
        parse_mode="Markdown"
    )


async def show_kingdom(query, player):
    finish_upgrades(player)

    castle_level = get_kingdom_level(player)
    building_count = get_building_count(player)
    upgrading_count = get_upgrading_count(player)

    text = (
        "🏰 **اطلاعات قلمرو**\n\n"
        f"👑 سطح قلعه: {castle_level}\n"
        f"🏗 تعداد ساختمان‌ها: {building_count}\n"
        f"🔨 ساختمان‌های در حال ارتقا: {upgrading_count}\n\n"
        "قلمرو خودت را گسترش بده و ساختمان‌ها را ارتقا بده!"
    )

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🏗 مدیریت ساختمان‌ها",
                    callback_data="buildings"
                )
            ],
            [
                InlineKeyboardButton(
                    "🔙 منوی اصلی",
                    callback_data="menu"
                )
            ]
        ]),
        parse_mode="Markdown"
    )


async def show_profile(query, player):
    finish_upgrades(player)

    user = query.from_user

    text = (
        "👤 **پروفایل فرمانروا**\n\n"
        f"🧑 نام: {get_player_name(user)}\n"
        f"🆔 شناسه تلگرام: `{user.id}`\n"
        f"🏰 سطح قلعه: {get_kingdom_level(player)}\n"
        f"🏗 تعداد ساختمان‌ها: {get_building_count(player)}\n"
    )

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🔙 منوی اصلی",
                    callback_data="menu"
                )
            ]
        ]),
        parse_mode="Markdown"
    )


async def show_coming_soon(query, title):
    await query.edit_message_text(
        f"{title}\n\n"
        "🚧 این بخش در نسخه بعدی فعال می‌شود.",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🔙 منوی اصلی",
                    callback_data="menu"
                )
            ]
        ])
    )


# اتصال دکمه‌های جدید به callback_handler
# این قسمت را جایگزین button_handler قبلی در بخش دوم کن.

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user = query.from_user
    player = create_player(user)

    finish_upgrades(player)

    data = query.data

    if data == "menu":
        await show_main_menu(query, player)

    elif data == "buildings":
        await show_buildings(query, player)

    elif data == "resources":
        await show_resources(query, player)

    elif data == "kingdom":
        await show_kingdom(query, player)

    elif data == "profile":
        await show_profile(query, player)

    elif data == "army":
        await show_coming_soon(query, "⚔️ ارتش")

    elif data == "defense":
        await show_coming_soon(query, "🛡 دفاع")

    elif data.startswith("bcat:"):
        category = data.split(":", 1)[1]
        await show_building_category(query, player, category)

    elif data.startswith("bld:"):
        building_id = data.split(":", 1)[1]
        await show_building_details(query, player, building_id)

    elif data.startswith("up:"):
        building_id = data.split(":", 1)[1]
        await upgrade_building(query, player, building_id)
    
# ==============================
# بخش چهارم: تولید منابع
# ==============================

RESOURCE_PRODUCTION = {
    "wood": {
        "building": "lumber_mill",
        "base": 10
    },
    "stone": {
        "building": "quarry",
        "base": 8
    },
    "iron": {
        "building": "iron_mine",
        "base": 5
    },
    "food": {
        "building": "farm",
        "base": 15
    }
}


def calculate_resource_production(player):
    """محاسبه تولید منابع در هر ساعت."""

    production = {}

    finish_upgrades(player)

    for resource, info in RESOURCE_PRODUCTION.items():
        building_id = info["building"]

        if building_id in player["buildings"]:
            level = player["buildings"][building_id]["level"]
        else:
            level = 0

        production[resource] = level * info["base"]

    return production


def collect_resources(player):
    """محاسبه منابع تولیدشده از آخرین مراجعه بازیکن."""

    now = time.time()

    if "last_resource_update" not in player:
        player["last_resource_update"] = now
        return {}

    last_update = player["last_resource_update"]

    elapsed_hours = max(0, now - last_update) / 3600

    production = calculate_resource_production(player)

    collected = {}

    for resource, hourly_amount in production.items():
        amount = int(hourly_amount * elapsed_hours)

        if amount > 0:
            player["resources"][resource] = (
                player["resources"].get(resource, 0) + amount
            )

        collected[resource] = amount

    player["last_resource_update"] = now

    return collected


async def collect_resources_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user
    player = create_player(user)

    collected = collect_resources(player)

    text = "🌾 **منابع تولیدشده قلمرو تو**\n\n"

    if not collected or not any(collected.values()):
        text += "فعلاً منابع جدیدی تولید نشده است."
    else:
        text += (
            f"🪵 چوب: +{collected.get('wood', 0)}\n"
            f"🪨 سنگ: +{collected.get('stone', 0)}\n"
            f"⚙️ آهن: +{collected.get('iron', 0)}\n"
            f"🌾 غذا: +{collected.get('food', 0)}\n"
        )

    text += "\n📦 منابع فعلی:\n"

    for resource, amount in player["resources"].items():
        text += f"• {resource}: {format_number(amount)}\n"

    await update.message.reply_text(
        text,
        parse_mode="Markdown"
    )


async def production_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    player = create_player(update.effective_user)

    collect_resources(player)

    production = calculate_resource_production(player)

    text = "🏭 **تولید منابع در هر ساعت**\n\n"

    text += f"🪵 چوب: {production.get('wood', 0)}\n"
    text += f"🪨 سنگ: {production.get('stone', 0)}\n"
    text += f"⚙️ آهن: {production.get('iron', 0)}\n"
    text += f"🌾 غذا: {production.get('food', 0)}\n"

    await update.message.reply_text(
        text,
        parse_mode="Markdown"
    )


# پایان بخش چهارم

# ==============================
# بخش پنجم: ذخیره دائمی اطلاعات
# ==============================

import json
import threading

DATABASE_FILE = "players_database.json"

database_lock = threading.Lock()


def load_database():
    """خواندن اطلاعات بازیکنان از فایل."""

    try:
        with open(DATABASE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

            if isinstance(data, dict):
                return data

    except FileNotFoundError:
        pass

    except json.JSONDecodeError:
        logging.error("Database file is damaged.")

    return {}


def save_database():
    """ذخیره اطلاعات تمام بازیکنان."""

    with database_lock:
        try:
            data = {}

            for player_id, player in PLAYERS.items():
                data[str(player_id)] = player

            temporary_file = DATABASE_FILE + ".tmp"

            with open(
                temporary_file,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    data,
                    file,
                    ensure_ascii=False,
                    indent=4
                )

            os.replace(temporary_file, DATABASE_FILE)

        except Exception:
            logging.exception("Could not save database.")


def restore_database():
    """بازیابی بازیکنان هنگام شروع ربات."""

    global PLAYERS

    saved_players = load_database()

    for player_id, player_data in saved_players.items():
        try:
            PLAYERS[int(player_id)] = player_data
        except (ValueError, TypeError):
            logging.warning(
                "Invalid player data: %s",
                player_id
            )

    logging.info(
        "Loaded %s players.",
        len(PLAYERS)
    )


def save_player(player_id):
    """ذخیره یک بازیکن."""

    if player_id in PLAYERS:
        save_database()


def database_status():
    return {
        "players": len(PLAYERS),
        "file": DATABASE_FILE
    }


# بازیابی اطلاعات هنگام بارگذاری برنامه
restore_database()


# پایان بخش پنجم

# ==============================
# بخش ششم: سربازخانه و آموزش سرباز
# ==============================

TROOPS_DATA = {
    "infantry": {
        "name": "پیاده‌نظام ⚔️",
        "building": "barracks",
        "attack": 10,
        "defense": 15,
        "food": 20,
        "wood": 10,
        "time": 5
    },
    "archer": {
        "name": "کماندار 🏹",
        "building": "archery",
        "attack": 15,
        "defense": 8,
        "food": 25,
        "wood": 15,
        "time": 7
    },
    "cavalry": {
        "name": "سواره‌نظام 🐎",
        "building": "stable",
        "attack": 25,
        "defense": 20,
        "food": 40,
        "wood": 20,
        "time": 10
    }
}


def initialize_army(player):
    if "army" not in player:
        player["army"] = {
            "infantry": 0,
            "archer": 0,
            "cavalry": 0
        }

    if "training" not in player:
        player["training"] = []


def finish_training(player):
    initialize_army(player)

    now = time.time()
    remaining = []

    for order in player["training"]:
        if order["end_time"] <= now:
            troop_type = order["type"]
            player["army"][troop_type] = (
                player["army"].get(troop_type, 0)
                + order["amount"]
            )
        else:
            remaining.append(order)

    player["training"] = remaining


def troop_training_cost(troop_type, amount):
    troop = TROOPS_DATA[troop_type]

    return {
        "food": troop["food"] * amount,
        "wood": troop["wood"] * amount
    }


def can_train_troops(player, troop_type, amount):
    initialize_army(player)

    if troop_type not in TROOPS_DATA:
        return False, "نوع سرباز نامعتبر است."

    if amount < 1 or amount > 1000:
        return False, "تعداد سرباز باید بین ۱ تا ۱۰۰۰ باشد."

    troop = TROOPS_DATA[troop_type]
    required_building = troop["building"]

    if required_building not in player["buildings"]:
        return False, "ساختمان موردنیاز هنوز ساخته نشده است."

    if player["buildings"][required_building]["level"] < 1:
        return False, "سطح ساختمان موردنیاز کافی نیست."

    cost = troop_training_cost(troop_type, amount)

    for resource, value in cost.items():
        if player["resources"].get(resource, 0) < value:
            return False, "منابع کافی برای آموزش سرباز نداری."

    return True, "امکان آموزش وجود دارد."


def train_troops(player, troop_type, amount):
    initialize_army(player)
    finish_training(player)

    allowed, message = can_train_troops(
        player,
        troop_type,
        amount
    )

    if not allowed:
        return False, message

    troop = TROOPS_DATA[troop_type]
    cost = troop_training_cost(troop_type, amount)

    for resource, value in cost.items():
        player["resources"][resource] -= value

    duration = troop["time"] * amount

    player["training"].append({
        "type": troop_type,
        "amount": amount,
        "end_time": time.time() + duration
    })

    return True, f"آموزش {amount} سرباز شروع شد."


def calculate_army_power(player):
    initialize_army(player)
    finish_training(player)

    total_power = 0

    for troop_type, amount in player["army"].items():
        troop = TROOPS_DATA[troop_type]

        power = troop["attack"] + troop["defense"]

        total_power += power * amount

    return total_power


async def army_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    player = create_player(update.effective_user)

    initialize_army(player)
    finish_training(player)

    text = (
        "⚔️ **ارتش پادشاهی تو**\n\n"
        f"⚔️ پیاده‌نظام: {player['army']['infantry']}\n"
        f"🏹 کماندار: {player['army']['archer']}\n"
        f"🐎 سواره‌نظام: {player['army']['cavalry']}\n\n"
        f"💪 قدرت کل ارتش: {calculate_army_power(player)}\n"
        f"🔨 سفارش‌های در حال آموزش: {len(player['training'])}"
    )

    keyboard = [
        [
            InlineKeyboardButton(
                "⚔️ آموزش پیاده‌نظام",
                callback_data="train:infantry"
            )
        ],
        [
            InlineKeyboardButton(
                "🏹 آموزش کماندار",
                callback_data="train:archer"
            )
        ],
        [
            InlineKeyboardButton(
                "🐎 آموزش سواره‌نظام",
                callback_data="train:cavalry"
            )
        ]
    ]

    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )


async def training_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    player = create_player(query.from_user)

    troop_type = query.data.split(":", 1)[1]

    success, message = train_troops(
        player,
        troop_type,
        10
    )

    if success:
        save_database()

    await query.edit_message_text(
        f"{'✅' if success else '❌'} {message}\n\n"
        "تعداد آموزش: ۱۰ سرباز",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "⚔️ مشاهده ارتش",
                    callback_data="army"
                )
            ],
            [
                InlineKeyboardButton(
                    "🏠 منوی اصلی",
                    callback_data="menu"
                )
            ]
        ])
    )


# پایان بخش ششم

# ==============================
# بخش هفتم: قدرت و ظرفیت ارتش
# ==============================

ARMY_CAPACITY_PER_BARRACK_LEVEL = 100

TROOP_BONUSES = {
    "infantry": {
        "attack": 1.0,
        "defense": 1.2
    },
    "archer": {
        "attack": 1.3,
        "defense": 0.8
    },
    "cavalry": {
        "attack": 1.5,
        "defense": 1.1
    }
}


def get_army_capacity(player):
    """محاسبه ظرفیت ارتش بر اساس سطح سربازخانه."""

    barracks = player["buildings"].get("barracks")

    if not barracks:
        return 0

    return (
        barracks["level"]
        * ARMY_CAPACITY_PER_BARRACK_LEVEL
    )


def get_total_troops(player):
    """تعداد کل سربازان."""

    initialize_army(player)
    finish_training(player)

    return sum(player["army"].values())


def get_army_statistics(player):
    """محاسبه قدرت حمله و دفاع ارتش."""

    initialize_army(player)
    finish_training(player)

    attack = 0
    defense = 0

    for troop_type, amount in player["army"].items():
        troop = TROOPS_DATA[troop_type]
        bonus = TROOP_BONUSES[troop_type]

        attack += int(
            troop["attack"] * bonus["attack"] * amount
        )

        defense += int(
            troop["defense"] * bonus["defense"] * amount
        )

    return {
        "attack": attack,
        "defense": defense,
        "total": attack + defense
    }


def can_train_more(player, amount):
    """بررسی ظرفیت باقی‌مانده ارتش."""

    current = get_total_troops(player)
    capacity = get_army_capacity(player)

    return current + amount <= capacity


def get_training_summary(player):
    """گزارش سفارش‌های آموزش."""

    initialize_army(player)

    finish_training(player)

    summary = []

    for order in player["training"]:
        remaining = get_remaining_time(
            order["end_time"]
        )

        summary.append({
            "type": order["type"],
            "amount": order["amount"],
            "remaining": remaining
        })

    return summary


async def army_report_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    player = create_player(update.effective_user)

    initialize_army(player)
    finish_training(player)

    stats = get_army_statistics(player)

    total = get_total_troops(player)
    capacity = get_army_capacity(player)

    text = (
        "🛡 **گزارش نظامی پادشاهی**\n\n"
        "⚔️ تعداد نیروها:\n"
        f"پیاده‌نظام: {player['army']['infantry']}\n"
        f"کماندار: {player['army']['archer']}\n"
        f"سواره‌نظام: {player['army']['cavalry']}\n\n"
        "📊 قدرت نظامی:\n"
        f"قدرت حمله: {stats['attack']}\n"
        f"قدرت دفاع: {stats['defense']}\n"
        f"قدرت کل: {stats['total']}\n\n"
        "🏰 ظرفیت ارتش:\n"
        f"نیروهای فعلی: {total}\n"
        f"ظرفیت کل: {capacity}\n"
        f"ظرفیت خالی: {max(0, capacity - total)}"
    )

    await update.message.reply_text(
        text,
        parse_mode="Markdown"
    )


async def training_status_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    player = create_player(update.effective_user)

    summary = get_training_summary(player)

    if not summary:
        text = "🔨 در حال حاضر هیچ سربازی در حال آموزش نیست."
    else:
        text = "🔨 **وضعیت آموزش سربازها**\n\n"

        for order in summary:
            troop_name = TROOPS_DATA[
                order["type"]
            ]["name"]

            text += (
                f"{troop_name}\n"
                f"تعداد: {order['amount']}\n"
                f"زمان باقی‌مانده: {order['remaining']}\n\n"
            )

    await update.message.reply_text(
        text,
        parse_mode="Markdown"
    )


# پایان بخش هفتم

# ==============================
# بخش هشتم: سیستم حمله و نبرد
# ==============================

import random

BATTLE_CONFIG = {
    "minimum_troops": 10,
    "hospital_recovery_rate": 0.30,
    "resource_steal_rate": 0.10
}


def get_player_army_power(player):
    stats = get_army_statistics(player)
    return stats["attack"]


def get_defender_power(player):
    stats = get_army_statistics(player)

    wall = player["buildings"].get("wall", {})
    wall_level = wall.get("level", 0)

    return stats["defense"] + (wall_level * 100)


def calculate_battle(attacker, defender):
    """محاسبه نتیجه نبرد."""

    attacker_power = get_player_army_power(attacker)
    defender_power = get_defender_power(defender)

    attacker_score = attacker_power * random.uniform(0.85, 1.15)
    defender_score = defender_power * random.uniform(0.85, 1.15)

    attacker_wins = attacker_score > defender_score

    if attacker_wins:
        result = "victory"
    else:
        result = "defeat"

    return {
        "result": result,
        "attacker_power": int(attacker_score),
        "defender_power": int(defender_score)
    }


def calculate_battle_losses(player, won):
    """محاسبه تلفات نیروها."""

    initialize_army(player)

    loss_rate = 0.10 if won else 0.30

    losses = {}

    for troop_type, amount in player["army"].items():
        lost = int(amount * loss_rate)

        player["army"][troop_type] -= lost

        losses[troop_type] = lost

    return losses


def transfer_battle_resources(attacker, defender):
    """انتقال بخشی از منابع مدافع به مهاجم."""

    stolen = {}

    for resource in ["wood", "stone", "iron", "food"]:
        defender_amount = defender["resources"].get(resource, 0)

        amount = int(
            defender_amount
            * BATTLE_CONFIG["resource_steal_rate"]
        )

        defender["resources"][resource] -= amount

        attacker["resources"][resource] = (
            attacker["resources"].get(resource, 0) + amount
        )

        stolen[resource] = amount

    return stolen


def create_battle_report(result, losses, stolen=None):
    """ساخت گزارش نبرد."""

    won = result["result"] == "victory"

    text = (
        "🏆 **پیروزی در نبرد!**\n\n"
        if won
        else "💀 **شکست در نبرد!**\n\n"
    )

    text += (
        f"⚔️ قدرت مهاجم: {result['attacker_power']}\n"
        f"🛡 قدرت مدافع: {result['defender_power']}\n\n"
        "📉 تلفات نیروهای مهاجم:\n"
    )

    for troop_type, amount in losses.items():
        text += (
            f"{TROOPS_DATA[troop_type]['name']}: "
            f"{amount}\n"
        )

    if stolen:
        text += "\n💰 منابع غنیمت‌گرفته‌شده:\n"

        for resource, amount in stolen.items():
            text += f"{resource}: {amount}\n"

    return text


async def attack_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user
    attacker = create_player(user)

    initialize_army(attacker)
    finish_training(attacker)

    total = get_total_troops(attacker)

    if total < BATTLE_CONFIG["minimum_troops"]:
        await update.message.reply_text(
            "❌ برای حمله حداقل ۱۰ سرباز لازم داری."
        )
        return

    if not context.args:
        await update.message.reply_text(
            "برای حمله باید شناسه تلگرام بازیکن هدف را وارد کنی.\n\n"
            "مثال:\n"
            "/attack 123456789"
        )
        return

    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text(
            "شناسه بازیکن معتبر نیست."
        )
        return

    if target_id == user.id:
        await update.message.reply_text(
            "❌ نمی‌توانی به قلمرو خودت حمله کنی."
        )
        return

    defender = PLAYERS.get(target_id)

    if defender is None:
        await update.message.reply_text(
            "❌ بازیکن هدف پیدا نشد."
        )
        return

    if not defender.get("army"):
        defender["army"] = {
            "infantry": 0,
            "archer": 0,
            "cavalry": 0
        }

    initialize_army(defender)

    result = calculate_battle(attacker, defender)

    won = result["result"] == "victory"

    losses = calculate_battle_losses(attacker, won)

    stolen = {}

    if won:
        stolen = transfer_battle_resources(
            attacker,
            defender
        )

    save_database()

    report = create_battle_report(
        result,
        losses,
        stolen
    )

    await update.message.reply_text(
        report,
        parse_mode="Markdown"
    )


# پایان بخش هشتم

# ==============================
# بخش نهم: سیستم دفاعی قلعه
# ==============================

DEFENSE_BUILDINGS = {
    "wall": {
        "name": "دیوار قلعه 🧱",
        "defense_per_level": 100,
        "max_level": 30
    },
    "watchtower": {
        "name": "برج مراقبت 🔭",
        "defense_per_level": 50,
        "max_level": 30
    },
    "traps": {
        "name": "تله‌های دفاعی 🪤",
        "defense_per_level": 75,
        "max_level": 30
    }
}


def initialize_defense(player):
    if "defense" not in player:
        player["defense"] = {
            "wall": 0,
            "watchtower": 0,
            "traps": 0
        }

    for defense_id in DEFENSE_BUILDINGS:
        player["defense"].setdefault(defense_id, 0)


def calculate_defense_strength(player):
    """محاسبه قدرت دفاعی سازه‌های دفاعی."""

    initialize_defense(player)

    total = 0

    for defense_id, data in DEFENSE_BUILDINGS.items():
        level = player["defense"].get(defense_id, 0)

        total += level * data["defense_per_level"]

    return total


def get_total_defense(player):
    """محاسبه قدرت کل دفاع قلعه."""

    army_defense = get_army_statistics(player)["defense"]
    building_defense = calculate_defense_strength(player)

    return army_defense + building_defense


def upgrade_defense(player, defense_id):
    """ارتقای یک سازه دفاعی."""

    initialize_defense(player)

    if defense_id not in DEFENSE_BUILDINGS:
        return False, "سازه دفاعی نامعتبر است."

    current_level = player["defense"][defense_id]
    data = DEFENSE_BUILDINGS[defense_id]

    if current_level >= data["max_level"]:
        return False, "این سازه به حداکثر سطح رسیده است."

    castle_level = get_kingdom_level(player)

    if castle_level < current_level + 1:
        return False, "سطح قلعه برای این ارتقا کافی نیست."

    cost = {
        "wood": 100 * (current_level + 1),
        "stone": 150 * (current_level + 1),
        "iron": 50 * (current_level + 1)
    }

    for resource, amount in cost.items():
        if player["resources"].get(resource, 0) < amount:
            return False, "منابع کافی برای ارتقا نداری."

    for resource, amount in cost.items():
        player["resources"][resource] -= amount

    player["defense"][defense_id] += 1

    return True, "سازه دفاعی با موفقیت ارتقا یافت."


async def defense_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    player = create_player(update.effective_user)

    initialize_defense(player)

    text = (
        "🛡 **سیستم دفاعی قلعه**\n\n"
        f"🧱 سطح دیوار: {player['defense']['wall']}\n"
        f"🔭 سطح برج مراقبت: {player['defense']['watchtower']}\n"
        f"🪤 سطح تله‌ها: {player['defense']['traps']}\n\n"
        f"💪 قدرت دفاع سازه‌ها: "
        f"{calculate_defense_strength(player)}\n"
        f"⚔️ قدرت کل دفاع: {get_total_defense(player)}"
    )

    keyboard = [
        [
            InlineKeyboardButton(
                "🧱 ارتقای دیوار",
                callback_data="defup:wall"
            )
        ],
        [
            InlineKeyboardButton(
                "🔭 ارتقای برج مراقبت",
                callback_data="defup:watchtower"
            )
        ],
        [
            InlineKeyboardButton(
                "🪤 ارتقای تله‌ها",
                callback_data="defup:traps"
            )
        ]
    ]

    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )


async def defense_upgrade_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    player = create_player(query.from_user)

    defense_id = query.data.split(":", 1)[1]

    success, message = upgrade_defense(
        player,
        defense_id
    )

    if success:
        save_database()

    await query.edit_message_text(
        f"{'✅' if success else '❌'} {message}",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🛡 مشاهده دفاع",
                    callback_data="defense"
                )
            ],
            [
                InlineKeyboardButton(
                    "🏠 منوی اصلی",
                    callback_data="menu"
                )
            ]
        ])
    )


# پایان بخش نهم

# ==============================
# بخش دهم: سیستم اتحاد بازیکنان
# ==============================

ALLIANCES = {}


def initialize_alliances():
    global ALLIANCES

    if "alliances" not in globals():
        ALLIANCES = {}


def get_player_alliance(player_id):
    for alliance_id, alliance in ALLIANCES.items():
        if player_id in alliance["members"]:
            return alliance_id, alliance

    return None, None


def create_alliance(player_id, name, tag):
    initialize_alliances()

    if get_player_alliance(player_id)[0]:
        return False, "تو قبلاً عضو یک اتحاد هستی."

    if len(name) < 3 or len(name) > 30:
        return False, "نام اتحاد باید بین ۳ تا ۳۰ حرف باشد."

    if len(tag) < 2 or len(tag) > 5:
        return False, "تگ اتحاد باید بین ۲ تا ۵ حرف باشد."

    for alliance in ALLIANCES.values():
        if alliance["tag"].lower() == tag.lower():
            return False, "این تگ قبلاً استفاده شده است."

    alliance_id = str(int(time.time() * 1000))

    ALLIANCES[alliance_id] = {
        "name": name,
        "tag": tag.upper(),
        "leader": player_id,
        "members": [player_id],
        "created_at": time.time()
    }

    save_database()

    return True, f"اتحاد {name} ساخته شد!"


def join_alliance(player_id, alliance_id):
    initialize_alliances()

    if get_player_alliance(player_id)[0]:
        return False, "ابتدا باید از اتحاد فعلی خارج شوی."

    alliance = ALLIANCES.get(alliance_id)

    if not alliance:
        return False, "اتحاد پیدا نشد."

    if len(alliance["members"]) >= 30:
        return False, "ظرفیت این اتحاد تکمیل شده است."

    alliance["members"].append(player_id)

    save_database()

    return True, f"به اتحاد {alliance['name']} پیوستی!"


def leave_alliance(player_id):
    alliance_id, alliance = get_player_alliance(player_id)

    if not alliance:
        return False, "تو عضو هیچ اتحادی نیستی."

    if alliance["leader"] == player_id:
        if len(alliance["members"]) > 1:
            return False, "رهبر باید ابتدا رهبری را به عضو دیگری منتقل کند."

        del ALLIANCES[alliance_id]
        save_database()
        return True, "اتحاد منحل شد."

    alliance["members"].remove(player_id)

    save_database()

    return True, "از اتحاد خارج شدی."


def alliance_information(player_id):
    alliance_id, alliance = get_player_alliance(player_id)

    if not alliance:
        return "تو عضو هیچ اتحادی نیستی."

    return (
        f"🤝 اتحاد: {alliance['name']}\n"
        f"🏷 تگ: [{alliance['tag']}]\n"
        f"👑 شناسه رهبر: {alliance['leader']}\n"
        f"👥 تعداد اعضا: {len(alliance['members'])}/30\n"
        f"🆔 شناسه اتحاد: {alliance_id}"
    )


async def alliance_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    player_id = update.effective_user.id

    initialize_alliances()

    if not context.args:
        await update.message.reply_text(
            "🤝 **سیستم اتحادها**\n\n"
            "/alliance create نام تگ - ساخت اتحاد\n"
            "/alliance join شناسه - عضویت در اتحاد\n"
            "/alliance leave - خروج از اتحاد\n"
            "/alliance info - اطلاعات اتحاد\n"
            "/alliances - فهرست اتحادها",
            parse_mode="Markdown"
        )
        return

    action = context.args[0].lower()

    if action == "create":
        if len(context.args) < 3:
            await update.message.reply_text(
                "مثال:\n/alliance create PersianLions PL"
            )
            return

        name = context.args[1]
        tag = context.args[2]

        success, message = create_alliance(
            player_id,
            name,
            tag
        )

    elif action == "join":
        if len(context.args) < 2:
            await update.message.reply_text(
                "شناسه اتحاد را وارد کن."
            )
            return

        success, message = join_alliance(
            player_id,
            context.args[1]
        )

    elif action == "leave":
        success, message = leave_alliance(player_id)

    elif action == "info":
        await update.message.reply_text(
            alliance_information(player_id)
        )
        return

    else:
        await update.message.reply_text(
            "دستور نامعتبر است. /alliance را بزن."
        )
        return

    await update.message.reply_text(
        ("✅ " if success else "❌ ") + message
    )


async def alliances_list_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    initialize_alliances()

    if not ALLIANCES:
        await update.message.reply_text(
            "هنوز هیچ اتحادی ساخته نشده است."
        )
        return

    text = "🤝 **فهرست اتحادها**\n\n"

    for alliance_id, alliance in list(ALLIANCES.items())[:30]:
        text += (
            f"🏰 {alliance['name']}\n"
            f"🏷 تگ: [{alliance['tag']}]\n"
            f"👥 اعضا: {len(alliance['members'])}/30\n"
            f"🆔 شناسه: `{alliance_id}`\n\n"
        )

    await update.message.reply_text(
        text,
        parse_mode="Markdown"
    )


# پایان بخش دهم

# ==============================
# بخش یازدهم: مدیریت گروه تلگرام
# ==============================

from telegram.constants import ChatType

GAME_GROUPS = {}


async def register_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat

    if chat.type not in [ChatType.GROUP, ChatType.SUPERGROUP]:
        await update.message.reply_text(
            "این دستور فقط داخل گروه قابل استفاده است."
        )
        return

    GAME_GROUPS[str(chat.id)] = {
        "title": chat.title,
        "registered_at": time.time()
    }

    await update.message.reply_text(
        "✅ این گروه به‌عنوان گروه بازی ثبت شد!\n\n"
        "اعضا می‌توانند از فرمان‌های بازی استفاده کنند."
    )


async def group_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for member in update.message.new_chat_members:
        if member.is_bot:
            continue

        await update.message.reply_text(
            f"🎉 به گروه پادشاهی خوش آمدی {member.first_name}!\n\n"
            "برای شروع بازی به ربات خصوصی پیام بده و /start را بزن.\n"
            "برای راهنمای بازی هم دستور /help را استفاده کن."
        )


async def group_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat

    if chat.type not in [ChatType.GROUP, ChatType.SUPERGROUP]:
        await update.message.reply_text(
            "این دستور مخصوص گروه‌هاست."
        )
        return

    registered = str(chat.id) in GAME_GROUPS

    await update.message.reply_text(
        "👥 **اطلاعات گروه بازی**\n\n"
        f"🏷 نام گروه: {chat.title}\n"
        f"🆔 شناسه گروه: `{chat.id}`\n"
        f"🎮 وضعیت ثبت: {'فعال' if registered else 'ثبت نشده'}",
        parse_mode="Markdown"
    )


async def group_rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📜 **قوانین گروه بازی**\n\n"
        "1️⃣ احترام به تمام بازیکنان الزامی است.\n"
        "2️⃣ ارسال پیام تبلیغاتی ممنوع است.\n"
        "3️⃣ توهین و تهدید ممنوع است.\n"
        "4️⃣ استفاده از ربات برای تقلب ممنوع است.\n"
        "5️⃣ تصمیم مدیران گروه در مدیریت چت لازم‌الاجراست.",
        parse_mode="Markdown"
    )


# پایان بخش یازدهم

# ==============================
# بخش دوازدهم: راهنمای بازی
# ==============================

GAME_GUIDE = {
    "start": (
        "🚀 شروع بازی\n\n"
        "برای شروع، وارد گفت‌وگوی خصوصی ربات شو و /start را بزن.\n"
        "هر بازیکن یک قلعه و تعدادی منابع اولیه دریافت می‌کند."
    ),

    "buildings": (
        "🏗 ساختمان‌ها\n\n"
        "از بخش ساختمان‌ها می‌توانی قلعه، سربازخانه، "
        "معدن‌ها و ساختمان‌های اقتصادی را ارتقا بدهی.\n"
        "برای ارتقا به منابع و سطح مناسب قلعه نیاز داری."
    ),

    "resources": (
        "📦 منابع\n\n"
        "🪵 چوب برای ساخت‌وساز\n"
        "🪨 سنگ برای ساختمان‌ها و دفاع\n"
        "⚙️ آهن برای تجهیزات و ارتقا\n"
        "🌾 غذا برای نگهداری و آموزش نیروها\n"
        "🥇 طلا برای امکانات اقتصادی آینده"
    ),

    "army": (
        "⚔️ ارتش\n\n"
        "با ساخت و ارتقای سربازخانه می‌توانی سرباز آموزش بدهی.\n"
        "هر نوع نیرو قدرت حمله و دفاع متفاوتی دارد."
    ),

    "battle": (
        "🏆 نبرد\n\n"
        "برای حمله به بازیکن دیگر باید ارتش کافی داشته باشی.\n"
        "نتیجه نبرد به قدرت نیروهای مهاجم و مدافع بستگی دارد.\n"
        "قبل از حمله، قدرت ارتش خودت را بررسی کن."
    ),

    "alliance": (
        "🤝 اتحاد\n\n"
        "با دستور /alliance create می‌توانی اتحاد بسازی.\n"
        "با دستور /alliances اتحادهای موجود را ببین.\n"
        "برای عضویت از /alliance join استفاده کن."
    ),

    "group": (
        "👥 بازی گروهی\n\n"
        "ربات را به گروه اضافه کن.\n"
        "برای دریافت پیام خوشامدگویی، اعضای جدید باید وارد گروه شوند.\n"
        "برای ثبت گروه، مدیر گروه دستور /registergroup را اجرا کند."
    )
}


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    keyboard = [
        [
            InlineKeyboardButton(
                "🚀 شروع بازی",
                callback_data="guide:start"
            )
        ],
        [
            InlineKeyboardButton(
                "🏗 ساختمان‌ها",
                callback_data="guide:buildings"
            )
        ],
        [
            InlineKeyboardButton(
                "📦 منابع",
                callback_data="guide:resources"
            )
        ],
        [
            InlineKeyboardButton(
                "⚔️ ارتش",
                callback_data="guide:army"
            )
        ],
        [
            InlineKeyboardButton(
                "🏆 نبرد",
                callback_data="guide:battle"
            )
        ],
        [
            InlineKeyboardButton(
                "🤝 اتحاد",
                callback_data="guide:alliance"
            )
        ],
        [
            InlineKeyboardButton(
                "👥 بازی گروهی",
                callback_data="guide:group"
            )
        ]
    ]

    await update.message.reply_text(
        "📖 **راهنمای بازی پادشاهی‌ها**\n\n"
        "موضوع موردنظرت را انتخاب کن:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )


async def guide_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    topic = query.data.split(":", 1)[1]

    content = GAME_GUIDE.get(topic)

    if not content:
        await query.answer(
            "راهنما پیدا نشد.",
            show_alert=True
        )
        return

    await query.edit_message_text(
        content,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "📖 بازگشت به راهنما",
                    callback_data="guide:home"
                )
            ],
            [
                InlineKeyboardButton(
                    "🏠 منوی اصلی",
                    callback_data="menu"
                )
            ]
        ])
    )


# پایان بخش دوازدهم

# ==============================
# SECTION 13 - ADMIN PANEL
# ==============================

def is_admin(user_id):
    return str(user_id) == str(ADMIN_ID)


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_admin(user_id):
        await update.message.reply_text("⛔ شما اجازه دسترسی به پنل مدیریت را ندارید.")
        return

    message = (
        "👑 پنل مدیریت پادشاهی‌ها\n\n"
        "دستورات مدیریتی:\n\n"
        "/adminstats - مشاهده آمار بازی\n"
        "/admingroups - مشاهده گروه‌های ثبت‌شده\n"
        "/adminalliances - مشاهده اتحادها\n"
        "/broadcast متن پیام - ارسال پیام همگانی\n\n"
        "⚠️ این دستورات فقط برای مدیر اصلی فعال هستند."
    )

    await update.message.reply_text(message)


async def admin_stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ دسترسی غیرمجاز")
        return

    total_players = len(PLAYERS)
    total_groups = len(GAME_GROUPS)
    total_alliances = len(ALLIANCES)

    total_power = 0

    for player in PLAYERS.values():
        try:
            total_power += calculate_army_power(player)
        except Exception:
            pass

    message = (
        "📊 آمار کلی بازی\n\n"
        f"👤 تعداد بازیکنان: {total_players}\n"
        f"👥 گروه‌های ثبت‌شده: {total_groups}\n"
        f"🛡 تعداد اتحادها: {total_alliances}\n"
        f"⚔️ مجموع قدرت ارتش‌ها: {format_number(total_power)}"
    )

    await update.message.reply_text(message)


async def admin_groups_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ دسترسی غیرمجاز")
        return

    if not GAME_GROUPS:
        await update.message.reply_text("هنوز گروهی ثبت نشده است.")
        return

    message = "👥 فهرست گروه‌های بازی:\n\n"

    for group_id, group in GAME_GROUPS.items():
        title = group.get("title", "گروه بدون نام")
        message += f"• {title}\nشناسه: {group_id}\n\n"

    await update.message.reply_text(message)


async def admin_alliances_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ دسترسی غیرمجاز")
        return

    if not ALLIANCES:
        await update.message.reply_text("هنوز اتحادی ساخته نشده است.")
        return

    message = "🛡 فهرست اتحادها:\n\n"

    for alliance_id, alliance in ALLIANCES.items():
        name = alliance.get("name", "بدون نام")
        leader = alliance.get("leader", "نامشخص")
        members = alliance.get("members", [])

        message += (
            f"🏰 {name}\n"
            f"👑 رهبر: {leader}\n"
            f"👥 اعضا: {len(members)}\n\n"
        )

    await update.message.reply_text(message)


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ دسترسی غیرمجاز")
        return

    if not context.args:
        await update.message.reply_text(
            "روش استفاده:\n/broadcast متن پیام"
        )
        return

    broadcast_text = " ".join(context.args)

    await update.message.reply_text("📨 ارسال پیام همگانی شروع شد...")

    success = 0
    failed = 0
    destinations = set()

    # ارسال برای بازیکنان
    for player_id in PLAYERS.keys():
        destinations.add(str(player_id))

    # ارسال برای گروه‌های ثبت‌شده
    for group_id in GAME_GROUPS.keys():
        destinations.add(str(group_id))

    for destination in destinations:
        try:
            await context.bot.send_message(
                chat_id=int(destination),
                text="📢 پیام مدیریت بازی:\n\n" + broadcast_text
            )
            success += 1

        except Exception:
            failed += 1

    await update.message.reply_text(
        "✅ ارسال پیام همگانی تمام شد.\n\n"
        f"📨 ارسال موفق: {success}\n"
        f"❌ ارسال ناموفق: {failed}"
    )
    
# ==============================
# SECTION 14 - MISSIONS & DAILY REWARDS
# ==============================

from datetime import datetime, date


DAILY_REWARD = {
    "wood": 500,
    "stone": 400,
    "iron": 200,
    "food": 700
}


MISSIONS_DATA = {
    "upgrade_building": {
        "name": "ارتقای یک ساختمان",
        "target": 1,
        "reward": {
            "wood": 300,
            "stone": 200,
            "food": 300
        }
    },

    "train_troops": {
        "name": "آموزش ۲۰ سرباز",
        "target": 20,
        "reward": {
            "wood": 200,
            "iron": 300,
            "food": 400
        }
    },

    "collect_resources": {
        "name": "جمع‌آوری منابع",
        "target": 1,
        "reward": {
            "wood": 400,
            "stone": 300,
            "iron": 200
        }
    },

    "attack_player": {
        "name": "انجام یک حمله",
        "target": 1,
        "reward": {
            "wood": 500,
            "food": 500,
            "iron": 300
        }
    }
}


def initialize_missions(player):
    if "missions" not in player:
        player["missions"] = {}

    if "mission_date" not in player:
        player["mission_date"] = str(date.today())

    if player["mission_date"] != str(date.today()):
        player["missions"] = {}
        player["mission_date"] = str(date.today())


def update_mission(player, mission_id, amount=1):
    initialize_missions(player)

    if mission_id not in MISSIONS_DATA:
        return

    mission = MISSIONS_DATA[mission_id]

    if mission_id not in player["missions"]:
        player["missions"][mission_id] = 0

    current = player["missions"][mission_id]
    player["missions"][mission_id] = min(
        current + amount,
        mission["target"]
    )


def claim_daily_reward(player):
    today = str(date.today())

    if player.get("last_daily_reward") == today:
        return False

    for resource, amount in DAILY_REWARD.items():
        player["resources"][resource] = (
            player["resources"].get(resource, 0) + amount
        )

    player["last_daily_reward"] = today
    save_database()

    return True


def claim_mission_reward(player, mission_id):
    initialize_missions(player)

    if mission_id not in MISSIONS_DATA:
        return False, "این مأموریت وجود ندارد."

    mission = MISSIONS_DATA[mission_id]

    if mission_id in player.get("claimed_missions", []):
        return False, "پاداش این مأموریت قبلاً دریافت شده است."

    progress = player["missions"].get(mission_id, 0)

    if progress < mission["target"]:
        return False, "هنوز مأموریت کامل نشده است."

    for resource, amount in mission["reward"].items():
        player["resources"][resource] = (
            player["resources"].get(resource, 0) + amount
        )

    if "claimed_missions" not in player:
        player["claimed_missions"] = []

    player["claimed_missions"].append(mission_id)

    save_database()

    return True, "پاداش مأموریت با موفقیت دریافت شد."


async def daily_reward_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_id = str(update.effective_user.id)

    if user_id not in PLAYERS:
        await update.message.reply_text(
            "ابتدا با دستور /start وارد بازی شو."
        )
        return

    player = PLAYERS[user_id]

    if claim_daily_reward(player):
        message = (
            "🎁 جایزه روزانه دریافت شد!\n\n"
            f"🪵 چوب: {DAILY_REWARD['wood']}\n"
            f"🪨 سنگ: {DAILY_REWARD['stone']}\n"
            f"⚙️ آهن: {DAILY_REWARD['iron']}\n"
            f"🌾 غذا: {DAILY_REWARD['food']}"
        )
    else:
        message = "⏳ امروز جایزه روزانه‌ات را دریافت کرده‌ای!"

    await update.message.reply_text(message)


async def missions_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_id = str(update.effective_user.id)

    if user_id not in PLAYERS:
        await update.message.reply_text(
            "ابتدا با دستور /start وارد بازی شو."
        )
        return

    player = PLAYERS[user_id]
    initialize_missions(player)

    message = "📜 مأموریت‌های روزانه\n\n"

    for mission_id, mission in MISSIONS_DATA.items():
        progress = player["missions"].get(mission_id, 0)
        claimed = mission_id in player.get("claimed_missions", [])

        status = "✅ پاداش دریافت شده" if claimed else (
            "🎉 آماده دریافت پاداش" if progress >= mission["target"]
            else "⏳ در حال انجام"
        )

        message += (
            f"🎯 {mission['name']}\n"
            f"پیشرفت: {progress}/{mission['target']}\n"
            f"وضعیت: {status}\n"
            f"برای دریافت پاداش:\n"
            f"/claimmission {mission_id}\n\n"
        )

    await update.message.reply_text(message)


async def claim_mission_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_id = str(update.effective_user.id)

    if user_id not in PLAYERS:
        await update.message.reply_text(
            "ابتدا با دستور /start وارد بازی شو."
        )
        return

    if not context.args:
        await update.message.reply_text(
            "روش استفاده:\n/claimmission mission_id"
        )
        return

    mission_id = context.args[0]
    player = PLAYERS[user_id]

    success, result = claim_mission_reward(player, mission_id)

    await update.message.reply_text(
        ("🎉 " if success else "⚠️ ") + result
    )


# پایان بخش ۱۴

# ==============================
# SECTION 15 - PLAYER MARKET
# ==============================

MARKET = {}
MARKET_COUNTER = 1

MARKET_TAX_PERCENT = 5

MARKET_RESOURCES = [
    "wood",
    "stone",
    "iron",
    "food"
]


def create_market_listing(player_id, resource, amount, price):
    global MARKET_COUNTER

    player_id = str(player_id)

    if player_id not in PLAYERS:
        return False, "بازیکن پیدا نشد."

    if resource not in MARKET_RESOURCES:
        return False, "نوع منبع معتبر نیست."

    if amount <= 0 or price <= 0:
        return False, "مقدار و قیمت باید بیشتر از صفر باشند."

    player = PLAYERS[player_id]
    resources = player["resources"]

    if resources.get(resource, 0) < amount:
        return False, "منابع کافی برای فروش نداری."

    resources[resource] -= amount

    listing_id = MARKET_COUNTER
    MARKET_COUNTER += 1

    MARKET[listing_id] = {
        "seller": player_id,
        "resource": resource,
        "amount": amount,
        "price": price,
        "created_at": time.time()
    }

    save_database()

    return True, f"آگهی فروش شماره {listing_id} ثبت شد."


def cancel_market_listing(player_id, listing_id):
    player_id = str(player_id)
    listing = MARKET.get(listing_id)

    if not listing:
        return False, "آگهی پیدا نشد."

    if listing["seller"] != player_id:
        return False, "این آگهی متعلق به تو نیست."

    seller = PLAYERS.get(player_id)

    if not seller:
        return False, "اطلاعات فروشنده پیدا نشد."

    resource = listing["resource"]

    seller["resources"][resource] = (
        seller["resources"].get(resource, 0) + listing["amount"]
    )

    del MARKET[listing_id]

    save_database()

    return True, "آگهی لغو شد و منابع به انبارت برگشت."


def buy_market_listing(buyer_id, listing_id):
    buyer_id = str(buyer_id)
    listing = MARKET.get(listing_id)

    if not listing:
        return False, "این آگهی دیگر موجود نیست."

    seller_id = listing["seller"]

    if buyer_id == seller_id:
        return False, "نمی‌توانی از خودت خرید کنی."

    buyer = PLAYERS.get(buyer_id)
    seller = PLAYERS.get(seller_id)

    if not buyer or not seller:
        return False, "اطلاعات خریدار یا فروشنده پیدا نشد."

    price = listing["price"]
    resource = listing["resource"]
    amount = listing["amount"]

    if buyer["resources"].get("food", 0) < price:
        return False, "غذای کافی برای پرداخت قیمت نداری."

    tax = price * MARKET_TAX_PERCENT // 100
    seller_payment = price - tax

    buyer["resources"]["food"] -= price
    seller["resources"]["food"] = (
        seller["resources"].get("food", 0) + seller_payment
    )

    buyer["resources"][resource] = (
        buyer["resources"].get(resource, 0) + amount
    )

    del MARKET[listing_id]

    save_database()

    return True, (
        f"خرید موفق!\n"
        f"منبع: {resource}\n"
        f"مقدار: {amount}\n"
        f"قیمت پرداختی: {price} غذا\n"
        f"مالیات بازار: {tax} غذا"
    )


async def market_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not MARKET:
        await update.message.reply_text(
            "🏪 بازار خالی است.\n"
            "برای فروش منابع از دستور /sell استفاده کن."
        )
        return

    message = "🏪 بازار منابع پادشاهی‌ها\n\n"

    for listing_id, listing in MARKET.items():
        message += (
            f"🆔 آگهی: {listing_id}\n"
            f"👤 فروشنده: {listing['seller']}\n"
            f"📦 منبع: {listing['resource']}\n"
            f"🔢 مقدار: {listing['amount']}\n"
            f"💰 قیمت: {listing['price']} غذا\n"
            f"برای خرید: /buy {listing_id}\n\n"
        )

    await update.message.reply_text(message)


async def sell_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_id = str(update.effective_user.id)

    if user_id not in PLAYERS:
        await update.message.reply_text(
            "ابتدا با دستور /start وارد بازی شو."
        )
        return

    if len(context.args) != 3:
        await update.message.reply_text(
            "روش استفاده:\n"
            "/sell wood 100 500\n\n"
            "یعنی فروش ۱۰۰ چوب به قیمت ۵۰۰ غذا."
        )
        return

    resource = context.args[0].lower()

    try:
        amount = int(context.args[1])
        price = int(context.args[2])
    except ValueError:
        await update.message.reply_text(
            "مقدار و قیمت باید عدد باشند."
        )
        return

    success, result = create_market_listing(
        user_id,
        resource,
        amount,
        price
    )

    await update.message.reply_text(
        ("✅ " if success else "⚠️ ") + result
    )


async def buy_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_id = str(update.effective_user.id)

    if user_id not in PLAYERS:
        await update.message.reply_text(
            "ابتدا با دستور /start وارد بازی شو."
        )
        return

    if len(context.args) != 1:
        await update.message.reply_text(
            "روش استفاده:\n/buy 1"
        )
        return

    try:
        listing_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text(
            "شماره آگهی معتبر نیست."
        )
        return

    success, result = buy_market_listing(
        user_id,
        listing_id
    )

    await update.message.reply_text(
        ("✅ " if success else "⚠️ ") + result
    )


async def cancel_sell_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_id = str(update.effective_user.id)

    if user_id not in PLAYERS:
        await update.message.reply_text(
            "ابتدا با دستور /start وارد بازی شو."
        )
        return

    if len(context.args) != 1:
        await update.message.reply_text(
            "روش استفاده:\n/cancelsell 1"
        )
        return

    try:
        listing_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text(
            "شماره آگهی معتبر نیست."
        )
        return

    success, result = cancel_market_listing(
        user_id,
        listing_id
    )

    await update.message.reply_text(
        ("✅ " if success else "⚠️ ") + result
    )


# پایان بخش ۱۵
    
# ==============================
# SECTION 16 - SPY SYSTEM
# ==============================

SPY_COST = {
    "food": 500,
    "wood": 300,
    "iron": 100
}

SPY_SUCCESS_CHANCE = 75


def perform_spy(attacker_id, defender_id):
    attacker_id = str(attacker_id)
    defender_id = str(defender_id)

    if attacker_id not in PLAYERS:
        return False, "بازیکن جاسوس پیدا نشد."

    if defender_id not in PLAYERS:
        return False, "بازیکن هدف در بازی ثبت نشده است."

    if attacker_id == defender_id:
        return False, "نمی‌توانی از قلمرو خودت جاسوسی کنی."

    attacker = PLAYERS[attacker_id]
    defender = PLAYERS[defender_id]

    # بررسی هزینه جاسوسی
    for resource, amount in SPY_COST.items():
        if attacker["resources"].get(resource, 0) < amount:
            return False, "منابع کافی برای جاسوسی نداری."

    # پرداخت هزینه
    for resource, amount in SPY_COST.items():
        attacker["resources"][resource] -= amount

    save_database()

    # شانس موفقیت
    import random

    if random.randint(1, 100) > SPY_SUCCESS_CHANCE:
        return False, (
            "🕵️ جاسوسی شکست خورد!\n"
            "نیروهای دشمن مأمور تو را شناسایی کردند."
        )

    # دریافت اطلاعات دشمن
    resources = defender.get("resources", {})

    army = defender.get("army", {})
    troops = army.get("troops", {})

    army_text = ""

    for troop_id, amount in troops.items():
        army_text += f"• {troop_id}: {amount}\n"

    if not army_text:
        army_text = "ارتش خالی است.\n"

    buildings_text = ""

    for building_id, building in defender.get("buildings", {}).items():
        level = building.get("level", 1)
        buildings_text += f"• {building_id}: سطح {level}\n"

    if not buildings_text:
        buildings_text = "ساختمانی ثبت نشده است.\n"

    report = (
        "🕵️ گزارش جاسوسی موفق\n\n"
        "🏰 اطلاعات قلمرو دشمن\n"
        f"👤 شناسه بازیکن: {defender_id}\n\n"
        "📦 منابع دشمن:\n"
        f"🪵 چوب: {resources.get('wood', 0)}\n"
        f"🪨 سنگ: {resources.get('stone', 0)}\n"
        f"⚙️ آهن: {resources.get('iron', 0)}\n"
        f"🌾 غذا: {resources.get('food', 0)}\n\n"
        "⚔️ ارتش دشمن:\n"
        f"{army_text}\n"
        "🏗 ساختمان‌های دشمن:\n"
        f"{buildings_text}"
    )

    return True, report


async def spy_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_id = str(update.effective_user.id)

    if user_id not in PLAYERS:
        await update.message.reply_text(
            "ابتدا با دستور /start وارد بازی شو."
        )
        return

    if len(context.args) != 1:
        await update.message.reply_text(
            "روش استفاده:\n"
            "/spy 123456789\n\n"
            "به جای عدد، شناسه تلگرامی دشمن را وارد کن."
        )
        return

    try:
        defender_id = str(int(context.args[0]))
    except ValueError:
        await update.message.reply_text(
            "شناسه بازیکن معتبر نیست."
        )
        return

    success, result = perform_spy(
        user_id,
        defender_id
    )

    await update.message.reply_text(
        result
    )


# پایان بخش ۱۶

# ==============================
# SECTION 17 - HANDLER REGISTRATION
# ==============================

from telegram.ext import MessageHandler, filters


def register_all_handlers(application):

    # دستورات اصلی
    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("help", help_command)
    )

    # ساختمان‌ها و منابع
    application.add_handler(
        CommandHandler("collect", collect_resources_command)
    )

    application.add_handler(
        CommandHandler("production", production_command)
    )

    # ارتش و نبرد
    application.add_handler(
        CommandHandler("army", army_command)
    )

    application.add_handler(
        CommandHandler("army_report", army_report_command)
    )

    application.add_handler(
        CommandHandler("training_status", training_status_command)
    )

    application.add_handler(
        CommandHandler("attack", attack_command)
    )

    # دفاع
    application.add_handler(
        CommandHandler("defense", defense_command)
    )

    # اتحادها
    application.add_handler(
        CommandHandler("alliance", alliance_command)
    )

    application.add_handler(
        CommandHandler("alliances", alliances_list_command)
    )

    # گروه‌ها
    application.add_handler(
        CommandHandler("registergroup", register_group)
    )

    application.add_handler(
        CommandHandler("groupinfo", group_info)
    )

    application.add_handler(
        CommandHandler("rules", group_rules)
    )

    application.add_handler(
        MessageHandler(
            filters.StatusUpdate.NEW_CHAT_MEMBERS,
            group_welcome
        )
    )

    # مأموریت‌ها و جایزه روزانه
    application.add_handler(
        CommandHandler("daily", daily_reward_command)
    )

    application.add_handler(
        CommandHandler("missions", missions_command)
    )

    application.add_handler(
        CommandHandler("claimmission", claim_mission_command)
    )

    # بازار
    application.add_handler(
        CommandHandler("market", market_command)
    )

    application.add_handler(
        CommandHandler("sell", sell_command)
    )

    application.add_handler(
        CommandHandler("buy", buy_command)
    )

    application.add_handler(
        CommandHandler("cancelsell", cancel_sell_command)
    )

    # جاسوسی
    application.add_handler(
        CommandHandler("spy", spy_command)
    )

    # مدیریت
    application.add_handler(
        CommandHandler("admin", admin_command)
    )

    application.add_handler(
        CommandHandler("adminstats", admin_stats_command)
    )

    application.add_handler(
        CommandHandler("admingroups", admin_groups_command)
    )

    application.add_handler(
        CommandHandler("adminalliances", admin_alliances_command)
    )

    application.add_handler(
        CommandHandler("broadcast", broadcast_command)
    )

    # دکمه‌های راهنما
    application.add_handler(
        CallbackQueryHandler(
            guide_callback,
            pattern=r"^guide:"
        )
    )

    # سایر دکمه‌های بازی
    application.add_handler(
        CallbackQueryHandler(button_handler)
    )


def run_bot():

    if not TOKEN:
        raise RuntimeError(
            "توکن بات پیدا نشد. متغیر BOT_TOKEN را تنظیم کن."
        )

    application = (
        Application.builder()
        .token(TOKEN)
        .build()
    )

    register_all_handlers(application)

    print("Kingdoms of War Bot is starting...")

    application.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    run_bot()


# پایان بخش ۱۷
if __name__ == "__main__":
    run_bot()
    
# ==============================
# SECTION 18 - FINAL CHECK & STARTUP
# ==============================

import logging
import traceback

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger("KingdomsOfWar")


def check_game_setup():
    required_items = [
        "PLAYERS",
        "BUILDINGS_DATA",
        "RESOURCES",
        "ALLIANCES",
        "GAME_GROUPS",
        "MARKET",
        "MISSIONS_DATA",
        "TROOPS_DATA",
        "register_all_handlers",
        "start",
        "button_handler",
        "guide_callback"
    ]

    missing = []

    for item in required_items:
        if item not in globals():
            missing.append(item)

    if missing:
        print("❌ موارد زیر در برنامه پیدا نشدند:")
        for item in missing:
            print(" -", item)

        return False

    print("✅ بررسی اولیه ساختار بازی موفق بود.")
    print(f"👤 بازیکنان ثبت‌شده: {len(PLAYERS)}")
    print(f"🛡 اتحادها: {len(ALLIANCES)}")
    print(f"👥 گروه‌ها: {len(GAME_GROUPS)}")
    print(f"🏪 آگهی‌های بازار: {len(MARKET)}")

    return True


async def global_error_handler(update, context):
    logger.error(
        "خطای پیش‌بینی‌نشده در بات:",
        exc_info=context.error
    )

    if update and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ مشکلی در اجرای این عملیات پیش آمد. "
                "لطفاً دوباره تلاش کن."
            )
        except Exception:
            pass


def run_bot():

    if not TOKEN:
        raise RuntimeError(
            "توکن بات تنظیم نشده است. متغیر BOT_TOKEN را وارد کن."
        )

    if not check_game_setup():
        raise RuntimeError(
            "بررسی اولیه ناموفق بود. موارد ناقص را اصلاح کن."
        )

    application = (
        Application.builder()
        .token(TOKEN)
        .build()
    )

    register_all_handlers(application)

    application.add_error_handler(
        global_error_handler
    )

    print("👑 Kingdoms of War")
    print("🚀 بات در حال راه‌اندازی است...")

    application.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


# اجرای نهایی بات
if __name__ == "__main__":
    run_bot()


# پایان بخش ۱۸
