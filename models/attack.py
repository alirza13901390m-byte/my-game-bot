"""
سیستم گزارش نبرد و حملات
"""

from datetime models/attack.py datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class AttackLog(Base):
    __tablename__ = "attack_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    attacker_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    defender_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)

    # نتیجه
    stars: Mapped[int] = mapped_column(Integer, default=0)  # ۰ تا ۳ ستاره
    percentage: Mapped[int] = mapped_column(Integer, default=0)  # درصد تخریب
    is_win: Mapped[bool] = mapped_column(Boolean, default=False)

    # غنیمت
    gold_looted: Mapped[int] = mapped_column(Integer, default=0)
    wheat_looted: Mapped[int] = mapped_column(Integer, default=0)
    wood_looted: Mapped[int] = mapped_column(Integer, default=0)
    stone_looted: Mapped[int] = mapped_column(Integer, default=0)
    iron_looted: Mapped[int] = mapped_column(Integer, default=0)

    # جام
    trophies_taken: Mapped[int] = mapped_column(Integer, default=0)
    trophies_lost: Mapped[int] = mapped_column(Integer, default=0)

    # جزئیات نیروها (JSON)
    troops_used: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    troops_lost: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    battle_report: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
  
