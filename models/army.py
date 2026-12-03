"""
سیستم ارتش - کاملاً الهام‌گرفته از کلش آف کلنز
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class TroopType(str, Enum):
    # پیاده‌نظام
    SPEARMAN = "نیزه‌دار"
    SWORDSMAN = "شمشیرزن"
    SHIELD_BEARER = "سپر‌دار"

    # کمانداران
    ARCHER = "کماندار"
    CROSSBOWMAN = "کمان‌صلیب"

    # سواره‌نظام
    LIGHT_CAVALRY = "سواره‌نظام_سبک"
    HEAVY_CAVALRY = "سواره‌نظام_سنگین"
    CATAPHRACT = "سواره‌نظام_زره‌پوش"  # کاتافراکت پارتی

    # ماشین‌های جنگی
    BATTERING_RAM = "دژکوب"
    CATAPULT = "منجنیق"
    SIEGE_TOWER = "برج_محاصره"

    # ویژه
    IMMORTAL = "جاویدان"  # گارد جاویدان هخامنشی
    WAR_ELEPHANT = "فیل_جنگی"


TROOP_INFO = {
    TroopType.SPEARMAN: {
        "name": "نیزه‌دار",
        "emoji": "🛡️",
        "housing_space": 1,
        "base_dps": 8,
        "base_hp": 45,
        "train_time_sec": 20,
        "train_cost": {"wheat": 25},
        "unlock_town_hall": 1,
        "description": "نیروی پایه پیاده‌نظام پارسی.",
    },
    TroopType.SWORDSMAN: {
        "name": "شمشیرزن",
        "emoji": "⚔️",
        "housing_space": 1,
        "base_dps": 12,
        "base_hp": 55,
        "train_time_sec": 30,
        "train_cost": {"wheat": 40, "iron": 5},
        "unlock_town_hall": 2,
        "description": "جنگجوی ماهر با شمشیر.",
    },
    TroopType.ARCHER: {
        "name": "کماندار",
        "emoji": "🏹",
        "housing_space": 1,
        "base_dps": 10,
        "base_hp": 30,
        "train_time_sec": 25,
        "train_cost": {"wheat": 30, "wood": 10},
        "unlock_town_hall": 1,
        "description": "کماندار سریع و دوربرد.",
    },
    TroopType.LIGHT_CAVALRY: {
        "name": "سواره‌نظام سبک",
        "emoji": "🐎",
        "housing_space": 2,
        "base_dps": 18,
        "base_hp": 90,
        "train_time_sec": 60,
        "train_cost": {"wheat": 80, "gold": 20},
        "unlock_town_hall": 3,
        "description": "سواران سریع برای غافلگیری.",
    },
    TroopType.CATAPHRACT: {
        "name": "سواره‌نظام زره‌پوش",
        "emoji": "🏇",
        "housing_space": 5,
        "base_dps": 35,
        "base_hp": 220,
        "train_time_sec": 180,
        "train_cost": {"wheat": 200, "iron": 50, "gold": 100},
        "unlock_town_hall": 6,
        "description": "کاتافراکت‌های معروف پارتی - زره سنگین.",
    },
    TroopType.IMMORTAL: {
        "name": "جاویدان",
        "emoji": "👑",
        "housing_space": 5,
        "base_dps": 40,
        "base_hp": 280,
        "train_time_sec": 240,
        "train_cost": {"wheat": 250, "iron": 80, "silk": 10},
        "unlock_town_hall": 7,
        "description": "گارد جاویدان هخامنشی - نخبه‌ترین نیروها.",
    },
    TroopType.BATTERING_RAM: {
        "name": "دژکوب",
        "emoji": "🪵",
        "housing_space": 8,
        "base_dps": 50,  # به دیوارها
        "base_hp": 400,
        "train_time_sec": 300,
        "train_cost": {"wood": 300, "iron": 100},
        "unlock_town_hall": 5,
        "description": "برای شکستن دیوارها و دروازه‌ها.",
    },
    TroopType.CATAPULT: {
        "name": "منجنیق",
        "emoji": "🏹",
        "housing_space": 10,
        "base_dps": 60,
        "base_hp": 150,
        "train_time_sec": 420,
        "train_cost": {"wood": 400, "stone": 200, "iron": 50},
        "unlock_town_hall": 6,
        "description": "پرتاب سنگ‌های بزرگ از راه دور.",
    },
}


class Troop(Base):
    """نیروهای آموزش‌دیده بازیکن"""
    __tablename__ = "troops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)

    troop_type: Mapped[str] = mapped_column(String(64), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1)
    quantity: Mapped[int] = mapped_column(Integer, default=0)  # تعداد آماده

    # در حال آموزش
    training_quantity: Mapped[int] = mapped_column(Integer, default=0)
    training_finish_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    player = relationship("Player", back_populates="troops")

    def get_info(self) -> dict:
        try:
            return TROOP_INFO.get(TroopType(self.troop_type), {})
        except ValueError:
            return {}

    def dps(self) -> int:
        info = self.get_info()
        base = info.get("base_dps", 0)
        return int(base * (1 + (self.level - 1) * 0.15))

    def hp(self) -> int:
        info = self.get_info()
        base = info.get("base_hp", 0)
        return int(base * (1 + (self.level - 1) * 0.18))


class ArmyCamp(Base):
    """اردوگاه‌ها - ظرفیت نگهداری نیرو"""
    __tablename__ = "army_camps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    level: Mapped[int] = mapped_column(Integer, default=1)
    capacity: Mapped[int] = mapped_column(Integer, default=20)

    @property
    def max_capacity(self) -> int:
        return 20 + (self.level - 1) * 15
