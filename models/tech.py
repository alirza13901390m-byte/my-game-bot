"""
درخت فناوری - مشابه Laboratory + Research در کلش
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class TechCategory(str, Enum):
    ECONOMIC = "اقتصادی"
    MILITARY = "نظامی"
    DEFENSE = "دفاعی"
    ROYAL = "سلطنتی"
    AGRICULTURE = "کشاورزی"


TECH_TREE = {
    "agriculture_1": {
        "name": "آبیاری پیشرفته",
        "category": TechCategory.AGRICULTURE,
        "max_level": 5,
        "effect": "افزایش تولید مزارع گندم ۱۰٪ در هر سطح",
        "cost": {"gold": 200, "wood": 100},
        "time_hours": 1,
        "requires": [],
    },
    "mining_1": {
        "name": "استخراج عمیق",
        "category": TechCategory.ECONOMIC,
        "max_level": 5,
        "effect": "افزایش تولید معادن طلا و آهن",
        "cost": {"gold": 300, "iron": 50},
        "time_hours": 2,
        "requires": [],
    },
    "troop_speed": {
        "name": "آموزش سریع",
        "category": TechCategory.MILITARY,
        "max_level": 5,
        "effect": "کاهش زمان آموزش نیروها",
        "cost": {"gold": 400, "wheat": 200},
        "time_hours": 3,
        "requires": [],
    },
    "wall_reinforce": {
        "name": "تقویت دیوار",
        "category": TechCategory.DEFENSE,
        "max_level": 5,
        "effect": "افزایش مقاومت دیوارها",
        "cost": {"stone": 500, "iron": 100},
        "time_hours": 4,
        "requires": [],
    },
    "royal_decree": {
        "name": "فرمان شاهی",
        "category": TechCategory.ROYAL,
        "max_level": 3,
        "effect": "افزایش ظرفیت انبارها و سرعت ساخت",
        "cost": {"gold": 1000, "silk": 20},
        "time_hours": 8,
        "requires": ["agriculture_1", "mining_1"],
    },
}


class Technology(Base):
    """تعریف فناوری‌ها (ثابت)"""
    __tablename__ = "technologies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tech_key: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    category: Mapped[str] = mapped_column(String(32))
    max_level: Mapped[int] = mapped_column(Integer, default=5)
    description: Mapped[str] = mapped_column(String(256), default="")


class PlayerTechnology(Base):
    """فناوری‌های تحقیق‌شده توسط بازیکن"""
    __tablename__ = "player_technologies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    tech_key: Mapped[str] = mapped_column(String(64), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=0)

    is_researching: Mapped[bool] = mapped_column(Boolean, default=False)
    research_finish_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    player = relationship("Player", back_populates="technologies")
