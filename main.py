"""
نقطه ورود ساده برای Render
این فایل را به عنوان Start Command استفاده کنید:
python main.py
"""

import os
import sys

# اضافه کردن مسیر فعلی به sys.path تا importها کار کنند
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.main import main

if __name__ == "__main__":
    main()
  
