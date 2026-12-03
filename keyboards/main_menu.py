"""
کیبوردهای اصلی بازی - برخی در منو، برخی با دستور فارسی
"""

from telegram import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """منوی اصلی پایین صفحه (شبیه منوی کلش)"""
    keyboard = [
        [
            KeyboardButton("🏰 قلعه من"),
            KeyboardButton("💰 منابع"),
        ],
        [
            KeyboardButton("⚔️ ارتش"),
            KeyboardButton("🛡️ دفاع"),
        ],
        [
            KeyboardButton("🗡️ حمله"),
            KeyboardButton("👥 اتحاد"),
        ],
        [
            KeyboardButton("🦸 قهرمانان"),
            KeyboardButton("🔬 فناوری"),
        ],
        [
            KeyboardButton("📜 مأموریت‌ها"),
            KeyboardButton("🏆 رتبه‌بندی"),
        ],
        [
            KeyboardButton("🛒 فروشگاه"),
            KeyboardButton("⚙️ تنظیمات"),
        ],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def castle_menu_keyboard() -> InlineKeyboardMarkup:
    """منوی داخل قلعه"""
    keyboard = [
        [
            InlineKeyboardButton("🏗️ ساختمان‌ها", callback_data="buildings_list"),
            InlineKeyboardButton("📈 ارتقا قلعه", callback_data="upgrade_townhall"),
        ],
        [
            InlineKeyboardButton("🗺️ نقشه جهان", callback_data="world_map"),
            InlineKeyboardButton("👑 هویت شاه", callback_data="player_profile"),
        ],
        [
            InlineKeyboardButton("🔙 بازگشت", callback_data="back_main"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def resources_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("⛏️ جمع‌آوری منابع", callback_data="collect_resources"),
        ],
        [
            InlineKeyboardButton("🏪 بازار", callback_data="market"),
            InlineKeyboardButton("📦 انبارها", callback_data="storages"),
        ],
        [
            InlineKeyboardButton("🔙 بازگشت", callback_data="back_main"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def army_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("🏛️ آموزش نیرو", callback_data="train_troops"),
            InlineKeyboardButton("⛺ اردوگاه‌ها", callback_data="army_camps"),
        ],
        [
            InlineKeyboardButton("📋 لیست نیروها", callback_data="troops_list"),
            InlineKeyboardButton("🔬 ارتقای نیرو", callback_data="upgrade_troops"),
        ],
        [
            InlineKeyboardButton("🔙 بازگشت", callback_data="back_main"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def attack_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("🔍 جستجوی حریف", callback_data="find_opponent"),
        ],
        [
            InlineKeyboardButton("📜 گزارش نبردها", callback_data="battle_logs"),
            InlineKeyboardButton("🛡️ دفاع من", callback_data="my_defense"),
        ],
        [
            InlineKeyboardButton("🔙 بازگشت", callback_data="back_main"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def alliance_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("➕ ساخت اتحاد", callback_data="create_alliance"),
            InlineKeyboardButton("🔍 پیدا کردن اتحاد", callback_data="find_alliance"),
        ],
        [
            InlineKeyboardButton("👥 اعضای اتحاد", callback_data="alliance_members"),
            InlineKeyboardButton("💬 چت اتحاد", callback_data="alliance_chat"),
        ],
        [
            InlineKeyboardButton("🎁 کمک متقابل", callback_data="alliance_donate"),
            InlineKeyboardButton("⚔️ جنگ اتحادها", callback_data="alliance_war"),
        ],
        [
            InlineKeyboardButton("🔙 بازگشت", callback_data="back_main"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("✅ تأیید", callback_data=f"confirm_{action}"),
            InlineKeyboardButton("❌ انصراف", callback_data="cancel"),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)
  
