"""
سیستم ساختمان‌ها - کاملاً شبیه کلش آف کلنز
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class BuildingType(str, Enum):
    # قلعه اصلی
    TOWN_HALL = "قلعه_سلطنتی"

    # اقتصادی
    GOLD_MINE = "معدن_طلا"
    WHEAT_FARM = "مزرعه_گندم"
    WOOD_CUTTER = "چوب‌بری"
    STONE_QUARRY = "معدن_سنگ"
    IRON_MINE = "معدن_آهن"
    GOLD_STORAGE = "انبار_طلا"
    WHEAT_STORAGE = "انبار_گندم"
    WOOD_STORAGE = "انبار_چوب"
    STONE_STORAGE = "انبار_سنگ"
    MARKET = "بازار"

    # نظامی
    BARRACKS = "سربازخانه"
    ARCHERY_RANGE = "کمان‌خانه"
    STABLE = "اصطبل"
    WORKSHOP = "کارگاه_جنگی"
    ARMY_CAMP = "اردوگاه"
    LABORATORY = "آزمایشگاه"

    # دفاعی
    WALL = "دیوار"
    ARCHER_TOWER = "برج_کماندار"
    CANNON = "منجنیق"
    WIZARD_TOWER = "برج_جادوگر"  # یا برج آتش
    AIR_DEFENSE = "پدافند_هوایی"
    MORTAR = "منجنیق_سنگین"
    HIDDEN_TESLA = "تله_پنهان"

    # مدیریتی
    CLAN_CASTLE = "قلعه_اتحاد"
    BUILDER_HUT = "کلبه_معمار"
    LABORATORY = "آزمایشگاه_تحقیق"
    SPELL_FACTORY = "کارخانه_طلسم"

    # ویژه ایرانی
    ROYAL_GARDEN = "باغ_سلطنتی"
    FIRE_TEMPLE = "آتشکده"
    LIBRARY = "کتابخانه_شاهی"


# اطلاعات پایه هر ساختمان (قابل گسترش)
BUILDING_INFO = {
    BuildingType.TOWN_HALL: {
        "name": "قلعه سلطنتی",
        "emoji": "🏰",
        "max_level": 15,
        "base_cost": {"gold": 0},
        "description": "قلب قلمرو شما. سطح این ساختمان محدودیت سایر ساختمان‌ها را تعیین می‌کند.",
    },
    BuildingType.GOLD_MINE: {
        "name": "معدن طلا",
        "emoji": "⛏️",
        "max_level": 15,
        "base_cost": {"gold": 150, "wood": 50},
        "production_per_hour": 100,  # پایه
        "description": "تولید طلا از معادن پارس.",
    },
    BuildingType.WHEAT_FARM: {
        "name": "مزرعه گندم",
        "emoji": "🌾",
        "max_level": 15,
        "base_cost": {"gold": 100, "wood": 80},
        "production_per_hour": 120,
        "description": "تولید گندم برای تغذیه ارتش و مردم.",
    },
    BuildingType.WOOD_CUTTER: {
        "name": "چوب‌بری",
        "emoji": "🪓",
        "max_level": 15,
        "base_cost": {"gold": 80, "stone": 40},
        "production_per_hour": 90,
        "description": "استخراج چوب از جنگل‌های زاگرس.",
    },
    BuildingType.STONE_QUARRY: {
        "name": "معدن سنگ",
        "emoji": "🪨",
        "max_level": 15,
        "base_cost": {"gold": 120, "wood": 60},
        "production_per_hour": 70,
        "description": "استخراج سنگ برای ساخت دیوار و ساختمان‌ها.",
    },
    BuildingType.IRON_MINE: {
        "name": "معدن آهن",
        "emoji": "⚙️",
        "max_level": 12,
        "base_cost": {"gold": 300, "stone": 150},
        "production_per_hour": 40,
        "description": "آهن برای ساخت سلاح و ماشین‌های جنگی.",
    },
    BuildingType.BARRACKS: {
        "name": "سربازخانه",
        "emoji": "🏛️",
        "max_level": 15,
        "base_cost": {"gold": 200, "wood": 150, "stone": 100},
        "description": "آموزش پیاده‌نظام پارسی.",
    },
    BuildingType.ARCHERY_RANGE: {
        "name": "کمان‌خانه",
        "emoji": "🏹",
        "max_level": 12,
        "base_cost": {"gold": 250, "wood": 200},
        "description": "آموزش کمانداران ماهر ایرانی.",
    },
    BuildingType.STABLE: {
        "name": "اصطبل",
        "emoji": "🐎",
        "max_level": 12,
        "base_cost": {"gold": 400, "wheat": 200, "wood": 150},
        "description": "آموزش سواره‌نظام و اسب‌های جنگی.",
    },
    BuildingType.ARMY_CAMP: {
        "name": "اردوگاه",
        "emoji": "⛺",
        "max_level": 11,
        "base_cost": {"gold": 150, "wood": 100},
        "capacity_base": 20,
        "description": "محل نگهداری نیروهای آماده برای حمله.",
    },
    BuildingType.WALL: {
        "name": "دیوار",
        "emoji": "🧱",
        "max_level": 15,
        "base_cost": {"gold": 50, "stone": 100},
        "description": "دفاع از قلعه در برابر مهاجمان.",
    },
    BuildingType.ARCHER_TOWER: {
        "name": "برج کماندار",
        "emoji": "🗼",
        "max_level": 15,
        "base_cost": {"gold": 300, "wood": 200, "stone": 150},
        "description": "برج دفاعی با کمانداران.",
    },
    BuildingType.MARKET: {
        "name": "بازار",
        "emoji": "🏪",
        "max_level": 10,
        "base_cost": {"gold": 500, "wood": 300},
        "description": "تجارت با کاروان‌ها و بازیکنان دیگر.",
    },
    BuildingType.LABORATORY: {
        "name": "آزمایشگاه تحقیق",
        "emoji": "🔬",
        "max_level": 12,
        "base_cost": {"gold": 800, "iron": 200},
        "description": "ارتقای سطح نیروها و فناوری‌ها.",
    },
    BuildingType.CLAN_CASTLE: {
        "name": "قلعه اتحاد",
        "emoji": "🏯",
        "max_level": 10,
        "base_cost": {"gold": 1000, "stone": 500},
        "description": "محل دریافت کمک از اعضای اتحاد.",
    },
    BuildingType.FIRE_TEMPLE: {
        "name": "آتشکده",
        "emoji": "🔥",
        "max_level": 8,
        "base_cost": {"gold": 600, "stone": 400, "silk": 50},
        "description": "ساختمان ویژه ایرانی - افزایش روحیه و تولید.",
    },
}


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)

    building_type: Mapped[str] = mapped_column(String(64), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1)
    position_x: Mapped[int] = mapped_column(Integer, default=0)  # برای نقشه بعدی
    position_y: Mapped[int] = mapped_column(Integer, default=0)

    # برای ساختمان‌های تولیدی
    last_collected: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # وضعیت ساخت/ارتقاء
    is_upgrading: Mapped[bool] = mapped_column(Boolean, default=False)
    upgrade_finish_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    player = relationship("Player", back_populates="buildings")

    def get_info(self) -> dict:
        try:
            return BUILDING_INFO.get(BuildingType(self.building_type), {})
        except ValueError:
            return {}

    def production_rate(self) -> int:
        """نرخ تولید ساعتی بر اساس سطح"""
        info = self.get_info()
        base = info.get("production_per_hour", 0)
        return int(base * (1 + (self.level - 1) * 0.25))  # هر سطح ۲۵٪ بیشتر

    def storage_capacity(self) -> int:
        """ظرفیت انبار"""
        base = 1000
        return int(base * (1.5 ** (self.level - 1)))
