"""
سیستم قهرمانان ایرانی - مشابه Heroes در کلش
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class HeroType(str, Enum):
    CYRUS = "کوروش_بزرگ"
    DARIUS = "داریوش_بزرگ"
    XERXES = "خشایارشا"
    ARDASHIR = "اردشیر_بابکان"
    SHAPUR = "شاپور_اول"
    ANUSHIRVAN = "انوشیروان_دادگر"
    ROSTAM = "رستم"
    SOHRAB = "سهراب"
    GORD_AFARID = "گردآفرید"


HERO_INFO = {
    HeroType.CYRUS: {
        "name": "کوروش بزرگ",
        "emoji": "👑",
        "title": "بنیان‌گذار شاهنشاهی هخامنشی",
        "base_dps": 50,
        "base_hp": 800,
        "ability": "فرمان عدالت",
        "ability_desc": "افزایش ۲۰٪ قدرت تمام نیروها برای ۳۰ ثانیه",
        "unlock_level": 5,
        "description": "پادشاهی عادل و جهان‌گشا.",
    },
    HeroType.DARIUS: {
        "name": "داریوش بزرگ",
        "emoji": "🏛️",
        "title": "سازمان‌دهنده امپراتوری",
        "base_dps": 45,
        "base_hp": 900,
        "ability": "نظم شاهی",
        "ability_desc": "افزایش سرعت تولید منابع برای ۱ ساعت",
        "unlock_level": 7,
        "description": "پادشاهی که امپراتوری را منظم کرد.",
    },
    HeroType.ROSTAM: {
        "name": "رستم",
        "emoji": "🦸",
        "title": "پهلوان بزرگ ایران",
        "base_dps": 70,
        "base_hp": 1200,
        "ability": "ضربه هفت‌خوان",
        "ability_desc": "حمله قدرتمند به یک هدف با آسیب بسیار بالا",
        "unlock_level": 4,
        "description": "قهرمان افسانه‌ای شاهنامه.",
    },
    HeroType.GORD_AFARID: {
        "name": "گردآفرید",
        "emoji": "👩‍⚔️",
        "title": "بانوی جنگجوی ایران",
        "base_dps": 55,
        "base_hp": 700,
        "ability": "شجاعت زنانه",
        "ability_desc": "افزایش سرعت حرکت و حمله نیروها",
        "unlock_level": 6,
        "description": "از قهرمانان زن شاهنامه.",
    },
    HeroType.ANUSHIRVAN: {
        "name": "انوشیروان دادگر",
        "emoji": "⚖️",
        "title": "پادشاه دادگر ساسانی",
        "base_dps": 40,
        "base_hp": 850,
        "ability": "عدالت انوشیروان",
        "ability_desc": "کاهش هزینه ارتقا ساختمان‌ها به مدت ۲۴ ساعت",
        "unlock_level": 8,
        "description": "نمونه عدالت و حکمرانی خوب.",
    },
}


class Hero(Base):
    __tablename__ = "heroes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)

    hero_type: Mapped[str] = mapped_column(String(64), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1)
    xp: Mapped[int] = mapped_column(Integer, default=0)

    # تجهیزات
    weapon_level: Mapped[int] = mapped_column(Integer, default=1)
    armor_level: Mapped[int] = mapped_column(Integer, default=1)
    accessory_level: Mapped[int] = mapped_column(Integer, default=0)

    # وضعیت
    is_unlocked: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sleeping: Mapped[bool] = mapped_column(Boolean, default=False)  # بعد از استفاده از توانایی
    sleep_until: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    player = relationship("Player", back_populates="heroes")

    def get_info(self) -> dict:
        try:
            return HERO_INFO.get(HeroType(self.hero_type), {})
        except ValueError:
            return {}

    def current_dps(self) -> int:
        info = self.get_info()
        base = info.get("base_dps", 0)
        return int(base * (1 + (self.level - 1) * 0.12) * (1 + self.weapon_level * 0.05))

    def current_hp(self) -> int:
        info = self.get_info()
        base = info.get("base_hp", 0)
        return int(base * (1 + (self.level - 1) * 0.15) * (1 + self.armor_level * 0.06))
      
