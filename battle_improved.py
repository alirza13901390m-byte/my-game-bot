from telegram import Update
from telegram.ext import ContextTypes
from database import SessionLocal
from models import Player
from utils.game_utils import get_or_create_player, update_resources, UNITS, get_production_bonuses
import random

def calculate_army_power(army: dict, is_attack: bool = True) -> tuple:
    """محاسبه قدرت کل ارتش با در نظر گرفتن نقش واحدها"""
    total_power = 0
    details = []
    for unit_name, count in (army or {}).items():
        if count <= 0:
            continue
        data = UNITS.get(unit_name, {})
        base = data.get("attack" if is_attack else "defense", 10)
        power = count * base
        total_power += power
        details.append(f"{data.get('name', unit_name)}: {count} × {base} = {power}")
    return total_power, details

async def attack_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "⚔️ **نبرد**\n\n"
            "دستور: `حمله آیدی_هدف`\n"
            "مثال: `حمله 123456789`\n\n"
            "نکته: هر چه فناوری و ساختمان دفاعی بیشتر باشه، دفاع قوی‌تر می‌شه.",
            parse_mode="Markdown"
        )
        return

    try:
        target_id = int(args[0])
    except ValueError:
        await update.message.reply_text("آیدی باید عدد باشد.")
        return

    user = update.effective_user
    if target_id == user.id:
        await update.message.reply_text("نمی‌توانی به خودت حمله کنی!")
        return

    db = SessionLocal()
    try:
        attacker = get_or_create_player(db, user.id, user.username)
        defender = db.query(Player).filter(Player.telegram_id == target_id).first()

        if not defender:
            await update.message.reply_text("بازیکن پیدا نشد.")
            return

        update_resources(attacker)
        update_resources(defender)

        atk_power, atk_details = calculate_army_power(attacker.army, is_attack=True)
        def_power, def_details = calculate_army_power(defender.army, is_attack=False)

        # بونوس فناوری و دیوار
        bonuses = get_production_bonuses(defender)
        wall = defender.buildings.get("دیوار دفاعی", 0)
        def_power = int(def_power * (1 + bonuses.get("defense_bonus", 0)) + wall * 20 + 80)

        # شانس کوچک تصادفی برای هیجان
        luck = random.uniform(0.9, 1.1)
        atk_power = int(atk_power * luck)

        report_lines = [
            "⚔️ **گزارش نبرد شاهان پارس**\n",
            f"👑 مهاجم: {attacker.kingdom_name}",
            f"🛡️ مدافع: {defender.kingdom_name}\n",
            f"قدرت حمله: `{atk_power}`",
            f"قدرت دفاع: `{def_power}`\n"
        ]

        if atk_power > def_power * 1.25:
            # پیروزی قاطع
            loot_percent = 0.18
            result_title = "🏆 پیروزی قاطع!"
            exp = 60
        elif atk_power > def_power:
            # پیروزی عادی
            loot_percent = 0.10
            result_title = "✅ پیروزی!"
            exp = 30
        else:
            # شکست
            loot_percent = 0
            result_title = "💔 شکست"
            exp = 5
            report_lines.append(result_title)
            report_lines.append("ارتش قوی‌تری بساز، فناوری تحقیق کن و دیوار رو ارتقا بده.")
            attacker.experience += exp
            db.commit()
            await update.message.reply_text("\n".join(report_lines), parse_mode="Markdown")
            return

        # غنیمت
        loot_gold = min(int(defender.resources.get("طلا", 0) * loot_percent), 3000)
        loot_food = min(int(defender.resources.get("غذا", 0) * loot_percent * 0.7), 1500)
        loot_iron = min(int(defender.resources.get("آهن", 0) * loot_percent * 0.4), 400)

        defender.resources["طلا"] = max(0, defender.resources.get("طلا", 0) - loot_gold)
        defender.resources["غذا"] = max(0, defender.resources.get("غذا", 0) - loot_food)
        defender.resources["آهن"] = max(0, defender.resources.get("آهن", 0) - loot_iron)

        attacker.resources["طلا"] = attacker.resources.get("طلا", 0) + loot_gold
        attacker.resources["غذا"] = attacker.resources.get("غذا", 0) + loot_food
        attacker.resources["آهن"] = attacker.resources.get("آهن", 0) + loot_iron
        attacker.experience += exp

        # تلفات ساده (فقط نمایشی)
        losses = max(1, int(sum(attacker.army.values()) * 0.05)) if attacker.army else 0

        report_lines.append(result_title)
        report_lines.append(f"غنیمت:\n• {loot_gold} طلا\n• {loot_food} غذا\n• {loot_iron} آهن")
        if losses:
            report_lines.append(f"تلفات تقریبی مهاجم: حدود {losses} نیرو")

        db.commit()
        await update.message.reply_text("\n".join(report_lines), parse_mode="Markdown")

    finally:
        db.close()
