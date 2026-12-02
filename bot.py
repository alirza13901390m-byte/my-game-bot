import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from config import BOT_TOKEN
from database import init_db

from handlers.start import start, profile
from handlers.city import city_info, build_command
from handlers.army import army_info, train_command
from handlers.tech import tech_info, research_command
from handlers.battle import attack_command
from handlers.mission import mission_info
from handlers.alliance import alliance_info
from handlers.admin import admin_panel, admin_give_resources
from handlers.general import button_handler

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN در Environment Variables تنظیم نشده!")
    init_db()
    application = Application.builder().token(BOT_TOKEN).build()

    # دستورات
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("give", admin_give_resources))

    # دستورات فارسی
    application.add_handler(MessageHandler(filters.Regex(r"^(شهر من|شهر|قلعه|شهرم)$"), city_info))
    application.add_handler(MessageHandler(filters.Regex(r"^(ارتش|نیروها|ارتش من|سرباز)$"), army_info))
    application.add_handler(MessageHandler(filters.Regex(r"^(فناوری|تحقیقات|فناوری‌ها|علم)$"), tech_info))
    application.add_handler(MessageHandler(filters.Regex(r"^(مأموریت|مأموریت‌ها|ماموریت|ماموریت‌ها)$"), mission_info))
    application.add_handler(MessageHandler(filters.Regex(r"^(اتحاد|اتحادیه|گروه)$"), alliance_info))
    application.add_handler(MessageHandler(filters.Regex(r"^(پروفایل|اطلاعات|وضعیت|من)$"), profile))

    application.add_handler(MessageHandler(filters.Regex(r"^ساختن"), build_command))
    application.add_handler(MessageHandler(filters.Regex(r"^آموزش"), train_command))
    application.add_handler(MessageHandler(filters.Regex(r"^تحقیق"), research_command))
    application.add_handler(MessageHandler(filters.Regex(r"^حمله"), attack_command))

    # دکمه‌های شناور
    application.add_handler(CallbackQueryHandler(button_handler))

    logger.info("ربات شاهان پارس راه‌اندازی شد ✅")
    application.run_polling(allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    main()
