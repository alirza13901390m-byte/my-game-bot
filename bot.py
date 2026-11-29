import os
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

# --- لینک عکس‌ها ---
# در صورت تمایل می‌توانید این لینک‌ها را با عکس‌های دلخواه خود جایگزین کنید
IMAGES = {
    "rock": "https://raw.githubusercontent.com/Tehos/rock-paper-scissors-game/main/images/rock.png",
    "paper": "https://raw.githubusercontent.com/Tehos/rock-paper-scissors-game/main/images/paper.png",
    "scissors": "https://raw.githubusercontent.com/Tehos/rock-paper-scissors-game/main/images/scissors.png"
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام! 👋\n"
        "برای بازی سنگ، کاغذ، قیچی بزن: /game"
    )

async def game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("🪨 سنگ", callback_data="rock"),
            InlineKeyboardButton("📄 کاغذ", callback_data="paper"),
            InlineKeyboardButton("✂️ قیچی", callback_data="scissors"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("یک گزینه انتخاب کن:", reply_markup=reply_markup)

async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_choice = query.data
    bot_choice = random.choice(["rock", "paper", "scissors"])

    names = {"rock": "سنگ 🪨", "paper": "کاغذ 📄", "scissors": "قیچی ✂️"}
    
    if user_choice == bot_choice:
        result = "مساوی شد! 🤝"
    elif (user_choice == "rock" and bot_choice == "scissors") or \
         (user_choice == "paper" and bot_choice == "rock") or \
         (user_choice == "scissors" and bot_choice == "paper"):
        result = "تو بردی! 🎉"
    else:
        result = "من بردم! 🤖"

    # ۱. فرستادن عکس انتخاب کاربر
    try:
        await context.bot.send_photo(
            chat_id=query.message.chat_id,
            photo=IMAGES[user_choice],
            caption=f"انتخاب تو: {names[user_choice]}"
        )
    except Exception:
        # اگر لینک عکس مشکل داشت، به جای آن پیام متنی می‌فرستیم
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=f"انتخاب تو: {names[user_choice]}"
        )

    # ۲. فرستادن عکس انتخاب بات
    try:
        await context.bot.send_photo(
            chat_id=query.message.chat_id,
            photo=IMAGES[bot_choice],
            caption=f"انتخاب من: {names[bot_choice]}"
        )
    except Exception:
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=f"انتخاب من: {names[bot_choice]}"
        )

    # ۳. فرستادن نتیجه نهایی
    await context.bot.send_message(
        chat_id=query.message.chat_id,
        text=f"نتیجه: {result}\n\n"
             "برای بازی دوباره /game رو بزن."
    )

def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("game", game))
    app.add_handler(CallbackQueryHandler(button_click))
    
    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="webhook",
        webhook_url=f"{RENDER_URL}/webhook"
    )

if __name__ == "__main__":
    main()
