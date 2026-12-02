from telegram import Update
from telegram.ext import ContextTypes
from database import SessionLocal
from utils.game_utils import get_or_create_player, update_resources, TECHNOLOGIES, can_afford, spend_resources
from keyboards import tech_inline

async def tech_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        researched = "\n".join([f"✅ {t}" for t in (player.technologies or [])]) or "هنوز هیچ فناوری تحقیق نشده"
        text = f"🔬 **فناوری‌های شما:**\n{researched}\n\nبرای تحقیق بنویس:\n`تحقیق نام_فناوری`"
        await update.message.reply_text(text, reply_markup=tech_inline(), parse_mode="Markdown")
    finally:
        db.close()

async def research_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        text = "**فناوری‌های قابل تحقیق:**\n\n"
        for name, data in TECHNOLOGIES.items():
            text += f"• {name}\n  {data['description']}\n  هزینه: {data.get('cost', {})}\n\n"
        await update.message.reply_text(text, parse_mode="Markdown")
        return

    tech_name = " ".join(args)
    if tech_name not in TECHNOLOGIES:
        await update.message.reply_text("فناوری پیدا نشد. نام را دقیق بنویس.")
        return

    user = update.effective_user
    db = SessionLocal()
    try:
        player = get_or_create_player(db, user.id)
        update_resources(player)
        if tech_name in (player.technologies or []):
            await update.message.reply_text("این فناوری قبلاً تحقیق شده است.")
            return

        tech = TECHNOLOGIES[tech_name]
        cost = tech.get("cost", {})
        if not can_afford(player.resources, cost):
            await update.message.reply_text(f"منابع کافی نداری.\nنیاز: {cost}")
            return

        spend_resources(player, cost)
        if not player.technologies:
            player.technologies = []
        player.technologies.append(tech_name)
        player.experience += 30
        db.commit()
        await update.message.reply_text(f"✅ فناوری **{tech_name}** تحقیق شد!\nاثر: {tech['description']}", parse_mode="Markdown")
    finally:
        db.close()
