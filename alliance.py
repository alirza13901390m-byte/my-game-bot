from telegram import Update
from telegram.ext import ContextTypes

async def alliance_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤝 **سیستم اتحاد**\n\n"
        "در این نسخه پایه است.\n"
        "به زودی می‌توانی اتحاد بسازی، عضو شوی و جنگ اتحادها داشته باشی.\n\n"
        "فعلاً از منو استفاده کن."
    )
