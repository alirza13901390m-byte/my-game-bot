"""
قالب‌های پیام زیبا با استایل شیشه‌ای (HTML)
"""

from models.player import Player


def format_welcome(player: Player) -> str:
    return f"""
╔══════════════════════════╗
║   🏰 <b>شاهان پارس</b> 🏰   ║
╚══════════════════════════╝

سلام <b>{player.full_name}</b> عزیز!
به دنیای شاهنشاهی ایران خوش آمدید.

🏛 <b>قلمرو شما:</b> {player.kingdom_name}
👑 <b>عنوان:</b> {player.title}
📍 <b>منطقه:</b> {player.region}
⭐ <b>سطح:</b> {player.level}
🏆 <b>جام:</b> {player.trophies}

از منوی پایین برای مدیریت قلعه، ارتش و حملات استفاده کنید.

💡 دستورات سریع:
• <code>قلعه من</code>
• <code>منابع</code>
• <code>ارتش</code>
• <code>حمله</code>
"""


def format_profile(player: Player) -> str:
    return f"""
┌─────────────────────────┐
│  👑 <b>پروفایل شاه</b> 👑  │
└─────────────────────────┘

🏛 <b>نام قلمرو:</b> {player.kingdom_name}
👤 <b>نام:</b> {player.full_name}
🎖 <b>عنوان:</b> {player.title}
🗺 <b>منطقه:</b> {player.region}

⭐ <b>سطح:</b> {player.level}
✨ <b>تجربه:</b> {player.xp} / {player.xp_needed_for_next_level()}
🏰 <b>سطح قلعه:</b> {player.town_hall_level}
🏆 <b>جام:</b> {player.trophies}

💰 <b>منابع:</b>
   🪙 طلا: <code>{player.gold:,}</code> / {player.gold_capacity:,}
   🌾 گندم: <code>{player.wheat:,}</code> / {player.wheat_capacity:,}
   🪵 چوب: <code>{player.wood:,}</code> / {player.wood_capacity:,}
   🪨 سنگ: <code>{player.stone:,}</code> / {player.stone_capacity:,}
   ⚙️ آهن: <code>{player.iron:,}</code> / {player.iron_capacity:,}
   🧵 ابریشم: <code>{player.silk:,}</code>

⚔️ <b>آمار جنگی:</b>
   پیروزی حمله: {player.attack_wins}
   پیروزی دفاع: {player.defense_wins}
"""


def format_resources(player: Player, collected: dict | None = None) -> str:
    extra = ""
    if collected:
        parts = []
        if collected.get("gold"):
            parts.append(f"🪙 +{collected['gold']:,} طلا")
        if collected.get("wheat"):
            parts.append(f"🌾 +{collected['wheat']:,} گندم")
        if collected.get("wood"):
            parts.append(f"🪵 +{collected['wood']:,} چوب")
        if collected.get("stone"):
            parts.append(f"🪨 +{collected['stone']:,} سنگ")
        if collected.get("iron"):
            parts.append(f"⚙️ +{collected['iron']:,} آهن")
        if parts:
            extra = "\n\n✅ <b>منابع جمع‌آوری شد:</b>\n" + "\n".join(parts)

    return f"""
┌─────────────────────────┐
│  💰 <b>خزانه سلطنتی</b> 💰  │
└─────────────────────────┘

🪙 <b>طلا:</b> <code>{player.gold:,}</code> / {player.gold_capacity:,}
🌾 <b>گندم:</b> <code>{player.wheat:,}</code> / {player.wheat_capacity:,}
🪵 <b>چوب:</b> <code>{player.wood:,}</code> / {player.wood_capacity:,}
🪨 <b>سنگ:</b> <code>{player.stone:,}</code> / {player.stone_capacity:,}
⚙️ <b>آهن:</b> <code>{player.iron:,}</code> / {player.iron_capacity:,}
🧵 <b>ابریشم:</b> <code>{player.silk:,}</code>
{extra}
"""


def format_buildings_list(buildings: list) -> str:
    if not buildings:
        return "هنوز ساختمانی ندارید."

    lines = ["┌─────────────────────────┐", "│  🏗️ <b>ساختمان‌های قلمرو</b>  │", "└─────────────────────────┘\n"]
    for b in buildings:
        info = b.get_info()
        emoji = info.get("emoji", "🏠")
        name = info.get("name", b.building_type)
        status = "🔧 در حال ارتقا" if b.is_upgrading else f"سطح {b.level}"
        lines.append(f"{emoji} <b>{name}</b> — {status}")
    return "\n".join(lines)


def glass_box(title: str, content: str) -> str:
    """قالب شیشه‌ای عمومی"""
    return f"""
╔══════════════════════════╗
║  {title}
╚══════════════════════════╝

{content}
"""
