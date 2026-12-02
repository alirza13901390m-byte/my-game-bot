from telegram import Update
from telegram.ext import ContextTypes
from database import SessionLocal
from models import Player
from config import ADMIN_IDS
from keyboards import admin_inline

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("شما دسترسی مالک ندارید.")
        return
    await update.message.reply_text("👑 پنل مالک شاهان پارس", reply_markup=admin_inline())

async def admin_give_resources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        return
    args = context.args
    if len(args) < 3:
        await update.message.reply_text("فرمت: /give آیدی_تلگرام منبع مقدار\nمثال: /give 123456 طلا 5000")
        return
    try:
        target_id = int(args[0])
        res = args[1]
        amount = int(args[2])
    except:
        await update.message.reply_text("فرمت نادرست است.")
        return

    db = SessionLocal()
    try:
        player = db.query(Player).filter(Player.telegram_id == target_id).first()
        if not player:
            await update.message.reply_text("بازیکن پیدا نشد.")
            return
        player.resources[res] = player.resources.get(res, 0) + amount
        db.commit()
        await update.message.reply_text(f"✅ {amount} {res} به بازیکن {target_id} داده شد.")
    finally:
        db.close()
