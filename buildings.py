"""
ساختمان‌ها و ارتقا - ساده
"""

BUILDING_COSTS = {
    "قلعه": {"طلا": 500, "چوب": 300, "آهن": 200},
    "مزرعه": {"طلا": 200, "غله": 100, "چوب": 150},
    "معدن_چوب": {"طلا": 250, "چوب": 100, "آهن": 50},
    "معدن_آهن": {"طلا": 300, "چوب": 150, "آهن": 100},
    "انبار": {"طلا": 400, "چوب": 300, "آهن": 150},
    "پادگان": {"طلا": 600, "چوب": 400, "آهن": 300},
}

BUILDING_TIME = {  # دقیقه به ازای هر سطح
    "قلعه": 10,
    "مزرعه": 5,
    "معدن_چوب": 6,
    "معدن_آهن": 7,
    "انبار": 8,
    "پادگان": 12,
}

PRODUCTION_BONUS = {
    "مزرعه": ("غله", 50),
    "معدن_چوب": ("چوب", 40),
    "معدن_آهن": ("آهن", 30),
    "انبار": None,  # فقط ظرفیت
}

def get_upgrade_cost(building: str, current_level: int) -> dict:
    base = BUILDING_COSTS.get(building, {})
    multiplier = 1.5 ** (current_level - 1)
    return {res: int(amount * multiplier) for res, amount in base.items()}

def get_upgrade_time(building: str, current_level: int) -> int:
    """زمان ارتقا به دقیقه"""
    base = BUILDING_TIME.get(building, 10)
    return int(base * (1.3 ** (current_level - 1)))
