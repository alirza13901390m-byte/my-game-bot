import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///shahan_pars.db")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]

STARTING_RESOURCES = {
    "طلا": 1500,
    "غذا": 1200,
    "چوب": 1000,
    "سنگ": 800,
    "آهن": 400
}

MAP_REGIONS = ["فارس", "خراسان", "آذربایجان", "اصفهان", "کرمان", "سیستان", "گیلان", "مازندران", "خوزستان"]
