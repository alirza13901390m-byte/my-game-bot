from telegram import Update
from telegram.ext import ContextTypes
from database import SessionLocal
from utils.game_utils import get_or_create_player
import json
import os

MISSIONS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "missions.json"), encoding="utf-8"))

async def mission_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "📜 **مأموریت‌های روزانه**\n\n"
    for m in MISSIONS:
        text += f"• {m['name']}: {m['description']}\n  جایزه: {m['reward']}\n\n"
    text += "مأموریت‌ها به صورت خودکار پیشرفت می‌کنند (در نسخه‌های بعدی کامل‌تر می‌شود)."
    await update.message.reply_text(text, parse_mode="Markdown")
