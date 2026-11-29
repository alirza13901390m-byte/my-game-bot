import os
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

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
    names = {"rock": "🪨 سنگ", "paper": "📄 کاغذ", "scissors": "✂️ قیچی"}
    user_fa = names[user_choice]
    bot_fa = names[bot_choice]

    if user_choice == bot_choice:
        result = "مساوی شد! 🤝"
    elif (user_choice == "rock" and bot_choice == "scissors") or \
         (user_choice == "paper" and bot_choice == "rock") or \
         (user_choice == "scissors" and bot_choice == "paper"):
        result = "تو بردی! 🎉"
    else:
        result = "من بردم! 🤖"

    await query.edit_message_text(
        text=f"تو: {user_fa}\n"
             f"من: {bot_fa}\n\n"
             f"نتیجه: {result}\n\n"
             "برای بازی دوباره /game رو بزن."
    )

def main():
    # این خط برای جلوگیری از خطای رندر تنظیم شده است
    app = Application.builder().token(TOKEN).updater(None).build()
    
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
