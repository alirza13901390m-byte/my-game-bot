from telegram import Update
from telegram.ext import ContextTypes
from keyboards import main_menu

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    responses = {
        "main": ("منوی اصلی:", main_menu()),
        "build_help": ("برای ساخت یا ارتقا بنویس:\n`ساختن نام_ساختمان`\n\nمثال: `ساختن مزرعه`", None),
        "train_help": ("برای آموزش نیرو بنویس:\n`آموزش نام_واحد تعداد`\n\nمثال: `آموزش پیاده‌نظام 50`", None),
        "attack_help": ("برای حمله بنویس:\n`حمله آیدی_تلگرام`", None),
        "tech_list": ("برای دیدن و تحقیق فناوری بنویس: `فناوری` یا `تحقیق نام`", None),
        "resources": ("منابع در قسمت «شهر من» نمایش داده می‌شود.", None),
        "admin_give": ("برای دادن منابع از دستور زیر استفاده کن:\n`/give آیدی منبع مقدار`", None),
    }

    if data in responses:
        text, markup = responses[data]
        if markup:
            await query.message.reply_text(text, reply_markup=markup)
        else:
            await query.message.reply_text(text)
    else:
        await query.message.reply_text("این بخش فعال است. از دستورات متنی استفاده کن.")
