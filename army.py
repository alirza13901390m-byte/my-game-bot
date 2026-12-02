from telegram import Update
from telegram.ext import ContextTypes
from database import SessionLocal
from utils.game_utils import get_or_create_player, update_resources, UNITS, TECHNOLOGIES, can_afford, spend_resources
from keyboards import army_inline, tech_inline

async def army_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        update_resources(player)
        db.commit()
        army_text = "\n".join([f"• {name}: {count}" for name, count in (player.army or {}).items()]) or "ارتش خالی است"
        text = f"⚔️ **ارتش پادشاهی**\n\n{army_text}"
        await update.message.reply_text(text, reply_markup=army_inline(), parse_mode="Markdown")
    finally:
        db.close()

async def train_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) < 2:
        text = "برای آموزش بنویس:\n`آموزش نام_واحد تعداد`\n\nواحدهای موجود:\n"
        for name, data in UNITS.items():
            text += f"• {name} (نیاز به فناوری: {data.get('unlock_tech') or 'ندارد'})\n"
        await update.message.reply_text(text)
        return

    unit_name = args[0]
    try:
        count = int(args[1])
    except:
        await update.message.reply_text("تعداد باید عدد باشد.")
        return

    if unit_name not in UNITS or count <= 0:
        await update.message.reply_text("واحد نامعتبر است.")
        return

    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        update_resources(player)
        unit = UNITS[unit_name]
        required_tech = unit.get("unlock_tech")
        if required_tech and required_tech not in (player.technologies or []):
            await update.message.reply_text(f"برای آموزش {unit_name} باید فناوری «{required_tech}» را تحقیق کنی.")
            return

        total_cost = {res: amount * count for res, amount in unit["cost"].items()}
        if not can_afford(player.resources, total_cost):
            await update.message.reply_text(f"منابع کافی نداری.\nهزینه کل: {total_cost}")
            return

        spend_resources(player, total_cost)
        player.army[unit_name] = player.army.get(unit_name, 0) + count
        db.commit()
        await update.message.reply_text(f"✅ {count} عدد {unit_name} آموزش داده شد!")
    finally:
        db.close()

async def tech_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        researched = ", ".join(player.technologies or []) or "هیچ"
        text = f"🔬 **فناوری‌های تحقیق‌شده:**\n{researched}\n\nبرای تحقیق بنویس:\n`تحقیق نام_فناوری`"
        await update.message.reply_text(text, reply_markup=tech_inline(), parse_mode="Markdown")
    finally:
        db.close()

async def research_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        text = "فناوری‌های موجود:\n\n"
        for name, data in TECHNOLOGIES.items():
            text += f"• {name}: {data['description']}\n"
        await update.message.reply_text(text)
        return

    tech_name = " ".join(args)
    if tech_name not in TECHNOLOGIES:
        await update.message.reply_text("فناوری پیدا نشد.")
        return

    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        update_resources(player)
        if tech_name in (player.technologies or []):
            await update.message.reply_text("این فناوری قبلاً تحقیق شده.")
            return

        tech = TECHNOLOGIES[tech_name]
        cost = tech.get("cost", {})
        if not can_afford(player.resources, cost):
            await update.message.reply_text(f"منابع کافی نداری.\nهزینه: {cost}")
            return

        spend_resources(player, cost)
        if player.technologies is None:
            player.technologies = []
        player.technologies.append(tech_name)
        db.commit()
        await update.message.reply_text(f"✅ فناوری «{tech_name}» با موفقیت تحقیق شد!\nاثر: {tech['description']}")
    finally:
        db.close()
