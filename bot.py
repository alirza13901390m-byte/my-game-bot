"""
بات تلگرام ساده شاهان پارسی
برای اجرا: python bot.py
نیاز به توکن از @BotFather
"""

import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from game_core import GameEconomy
from buildings import get_upgrade_cost, get_upgrade_time, PRODUCTION_BONUS
from army import start_training, TROOPS
from battle import attack
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = "YOUR_BOT_TOKEN_HERE"  # توکن رو اینجا بذار

game = GameEconomy()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    game.get_player(user_id)
    await update.message.reply_text(
        "👑 به شاهان پارسی خوش آمدی!\n\n"
        "دستورات:\n"
        "/status - وضعیت قلمرو\n"
        "/upgrade [ساختمان] - ارتقای ساختمان\n"
        "/train [نیرو] [تعداد] - آموزش نیرو\n"
        "/attack [آیدی] - حمله به بازیکن دیگر\n"
        "/help - راهنما"
    )

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = game.status(user_id)
    await update.message.reply_text(text)

async def upgrade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not context.args:
        await update.message.reply_text("مثال: /upgrade مزرعه")
        return
    building = context.args[0]
    p = game.get_player(user_id)
    if building not in p.buildings:
        await update.message.reply_text("ساختمان نامعتبر است.")
        return
    lvl = p.buildings[building]
    cost = get_upgrade_cost(building, lvl)
    # چک منابع
    for res, amount in cost.items():
        if p.resources.get(res, 0) < amount:
            await update.message.reply_text(f"منابع کافی نیست. نیاز: {cost}")
            return
    # کسر منابع
    for res, amount in cost.items():
        p.resources[res] -= amount
    p.buildings[building] += 1
    # افزایش تولید
    if building in PRODUCTION_BONUS and PRODUCTION_BONUS[building]:
        res, bonus = PRODUCTION_BONUS[building]
        p.production[res] += bonus
    if building == "انبار":
        for r in p.storage:
            p.storage[r] = int(p.storage[r] * 1.2)
    time_min = get_upgrade_time(building, lvl)
    await update.message.reply_text(
        f"✅ {building} به سطح {p.buildings[building]} ارتقا یافت!\n"
        f"زمان ساخت: {time_min} دقیقه (در این نسخه ساده فوری اعمال شد)"
    )

async def train(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if len(context.args) < 2:
        await update.message.reply_text("مثال: /train پیاده 10")
        return
    troop = context.args[0]
    try:
        amount = int(context.args[1])
    except:
        await update.message.reply_text("تعداد باید عدد باشد.")
        return
    p = game.get_player(user_id)
    if start_training(p, troop, amount):
        await update.message.reply_text(f"⏳ آموزش {amount} {troop} شروع شد.")
    else:
        await update.message.reply_text("منابع کافی نیست یا نیرو نامعتبر است.")

async def attack_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not context.args:
        await update.message.reply_text("مثال: /attack 123456789")
        return
    try:
        target_id = int(context.args[0])
    except:
        await update.message.reply_text("آیدی باید عدد باشد.")
        return
    if target_id == user_id:
        await update.message.reply_text("نمی‌تونی به خودت حمله کنی!")
        return
    attacker = game.get_player(user_id)
    defender = game.get_player(target_id)
    if sum(attacker.army.values()) == 0:
        await update.message.reply_text("ارتش نداری!")
        return
    result = attack(attacker, defender)
    text = "⚔️ نتیجه نبرد:\n"
    text += f"قدرت شما: {result['att_power']}\nقدرت دشمن: {result['def_power']}\n"
    if result["win"]:
        text += "✅ پیروز شدی!\nغنیمت:\n"
        for r, a in result["loot"].items():
            if a > 0:
                text += f"• {r}: {a}\n"
    else:
        text += "❌ شکست خوردی.\n"
    text += f"تلفات شما: {result['losses_attacker']}\n"
    text += f"تلفات دشمن: {result['losses_defender']}"
    await update.message.reply_text(text)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 راهنما:\n"
        "/status - دیدن وضعیت\n"
        "/upgrade قلعه|مزرعه|معدن_چوب|معدن_آهن|انبار|پادگان\n"
        "/train پیاده|کماندار|سواره [تعداد]\n"
        "/attack [آیدی عددی بازیکن]\n\n"
        "برای گرفتن آیدی خودت یا دیگران از بات @userinfobot استفاده کن."
    )

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("upgrade", upgrade))
    app.add_handler(CommandHandler("train", train))
    app.add_handler(CommandHandler("attack", attack_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    print("بات در حال اجرا...")
    app.run_polling()

if __name__ == "__main__":
    main()
