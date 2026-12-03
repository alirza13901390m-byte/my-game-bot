"""
مدل بازیکن - قلب سیستم شاهان پارس
شبیه سیستم بازیکن در کلش آف کلنز
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str] = mapped_column(String(128), default="شاه ناشناس")

    # ========== هویت و قلمرو ==========
    kingdom_name: Mapped[str] = mapped_column(String(64), default="قلمرو من")
    title: Mapped[str] = mapped_column(String(64), default="شاهزاده")  # شاه، سلطان، امپراتور...
    region: Mapped[str] = mapped_column(String(64), default="پارس")  # پارس، ماد، پارت، ...

    # ========== سطح و پیشرفت ==========
    level: Mapped[int] = mapped_column(Integer, default=1)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    town_hall_level: Mapped[int] = mapped_column(Integer, default=1)  # سطح قلعه سلطنتی

    # ========== منابع اصلی (شبیه کلش) ==========
    gold: Mapped[int] = mapped_column(Integer, default=500)          # طلا
    wheat: Mapped[int] = mapped_column(Integer, default=500)         # گندم (جایگزین Elixir)
    wood: Mapped[int] = mapped_column(Integer, default=300)          # چوب
    stone: Mapped[int] = mapped_column(Integer, default=200)         # سنگ
    iron: Mapped[int] = mapped_column(Integer, default=100)          # آهن (منابع ویژه)
    silk: Mapped[int] = mapped_column(Integer, default=0)            # ابریشم (منابع ویژه ایرانی)

    # ظرفیت انبارها (با ارتقای ساختمان‌ها افزایش می‌یابد)
    gold_capacity: Mapped[int] = mapped_column(Integer, default=1000)
    wheat_capacity: Mapped[int] = mapped_column(Integer, default=1000)
    wood_capacity: Mapped[int] = mapped_column(Integer, default=800)
    stone_capacity: Mapped[int] = mapped_column(Integer, default=600)
    iron_capacity: Mapped[int] = mapped_column(Integer, default=400)

    # ========== آمار جنگی ==========
    trophies: Mapped[int] = mapped_column(Integer, default=0)        # جام (رتبه‌بندی)
    attack_wins: Mapped[int] = mapped_column(Integer, default=0)
    defense_wins: Mapped[int] = mapped_column(Integer, default=0)
    total_destroyed: Mapped[int] = mapped_column(Integer, default=0)

    # ========== اتحاد ==========
    alliance_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    alliance_role: Mapped[str] = mapped_column(String(32), default="عضو")  # رهبر، معاون، عضو

    # ========== وضعیت ==========
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    last_active: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_resource_collect: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # ========== روابط ==========
    buildings = relationship("Building", back_populates="player", cascade="all, delete-orphan")
    troops = relationship("Troop", back_populates="player", cascade="all, delete-orphan")
    heroes = relationship("Hero", back_populates="player", cascade="all, delete-orphan")
    technologies = relationship("PlayerTechnology", back_populates="player", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Player {self.telegram_id} | {self.kingdom_name} | Lvl {self.level}>"

    # ---------- متدهای کمکی ----------
    def add_xp(self, amount: int) -> bool:
        """افزودن تجربه و چک کردن ارتقای سطح"""
        self.xp += amount
        leveled_up = False
        # فرمول ساده سطح (شبیه کلش)
        while self.xp >= self.xp_needed_for_next_level():
            self.xp -= self.xp_needed_for_next_level()
            self.level += 1
            leveled_up = True
        return leveled_up

    def xp_needed_for_next_level(self) -> int:
        return 100 + (self.level * 50)

    def can_afford(self, gold: int = 0, wheat: int = 0, wood: int = 0, stone: int = 0, iron: int = 0) -> bool:
        return (
            self.gold >= gold
            and self.wheat >= wheat
            and self.wood >= wood
            and self.stone >= stone
            and self.iron >= iron
        )

    def spend(self, gold: int = 0, wheat: int = 0, wood: int = 0, stone: int = 0, iron: int = 0) -> bool:
        if not self.can_afford(gold, wheat, wood, stone, iron):
            return False
        self.gold -= gold
        self.wheat -= wheat
        self.wood -= wood
        self.stone -= stone
        self.iron -= iron
        return True

    def add_resources(self, gold: int = 0, wheat: int = 0, wood: int = 0, stone: int = 0, iron: int = 0, silk: int = 0):
        self.gold = min(self.gold + gold, self.gold_capacity)
        self.wheat = min(self.wheat + wheat, self.wheat_capacity)
        self.wood = min(self.wood + wood, self.wood_capacity)
        self.stone = min(self.stone + stone, self.stone_capacity)
        self.iron = min(self.iron + iron, self.iron_capacity)
        self.silk += silk
  
