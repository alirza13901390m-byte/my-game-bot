"""
لاگ تراکنش‌های منابع برای شفافیت و دیباگ
"""

from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class ResourceTransaction(Base):
    __tablename__ = "resource_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)

    resource_type: Mapped[str] = mapped_column(String(32))  # gold, wheat, ...
    amount: Mapped[int] = mapped_column(Integer)  # مثبت = اضافه، منفی = کم
    reason: Mapped[str] = mapped_column(String(128))  # collect, attack, build, train, ...
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
  
