# ============================================================
# ثبت دستورات (فقط انگلیسی مجاز است)
# ============================================================
def set_bot_commands():
    commands = [
        types.BotCommand("start", "شروع بازی و انتخاب قلمرو"),
        types.BotCommand("castle", "قلعه سلطنتی"),
        types.BotCommand("army", "ارتش و نیروها"),
        types.BotCommand("economy", "اقتصاد و منابع"),
        types.BotCommand("build", "ساخت‌وساز و ارتقا"),
        types.BotCommand("hero", "قهرمانان ایرانی"),
        types.BotCommand("quest", "مأموریت‌ها"),
        types.BotCommand("alliance", "اتحادها"),
        types.BotCommand("tech", "فناوری"),
        types.BotCommand("shop", "فروشگاه سلطنتی"),
        types.BotCommand("status", "وضعیت کامل بازیکن"),
        types.BotCommand("help", "راهنمای دستورات"),
    ]
    bot.set_my_commands(commands)