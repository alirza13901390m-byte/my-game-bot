"""
فصل هفتم: اتحادها (اسکلت اولیه)
برای توسعه کامل از مدل‌های alliance.py استفاده کنید.
"""

from telegram import Update
from telegram.ext import ContextTypes

from keyboards.main_menu import alliance_keyboard
from utils.messages import glass_box


async def alliance_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = glass_box(
        "👥 اتحاد شاهان",
        """
سیستم اتحادها آماده توسعه است.

قابلیت‌های طراحی‌شده:
• ساخت و مدیریت اتحاد
• نقش‌ها (رهبر، معاون، عضو)
• کمک متقابل نیرو
• جنگ اتحادها
• چت اتحاد

مدل‌های دیتابیس آماده هستند (Alliance + AllianceMember).
"""
    )
    await update.message.reply_text(
        text,
        reply_markup=alliance_keyboard(),
        parse_mode="HTML",
    )
  
