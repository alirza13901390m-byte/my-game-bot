import os
import sys
from flask import Flask
from threading import Thread

# ==================== کدهای ساخت وب‌سایت برای زنده موندن در رندر ====================
app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 8080)))

def keep_alive():
    t = Thread(target=run)
    t.start()

# روشن کردن وب‌سرور در پس‌زمینه
keep_alive()
# =================================================================================

# ==================== کدهای اصلی اجرای ربات ====================
# اضافه کردن مسیر فعلی به sys.path تا importها کار کنند
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.main import main

if __name__ == "__main__":
    main()
