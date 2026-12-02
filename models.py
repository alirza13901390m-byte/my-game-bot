from sqlalchemy import Column, Integer, String, BigInteger, JSON, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, index=True, nullable=False)
    username = Column(String, nullable=True)
    kingdom_name = Column(String, default="پادشاهی من")
    region = Column(String, default="فارس")
    level = Column(Integer, default=1)
    experience = Column(Integer, default=0)
    resources = Column(JSON, default=dict)
    buildings = Column(JSON, default=dict)
    army = Column(JSON, default=dict)
    technologies = Column(JSON, default=list)          # لیست فناوری‌های تحقیق‌شده
    heroes = Column(JSON, default=list)
    last_resource_update = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    alliance_id = Column(Integer, ForeignKey("alliances.id"), nullable=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    alliance = relationship("Alliance", back_populates="members")

class Alliance(Base):
    __tablename__ = "alliances"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    tag = Column(String, unique=True)
    leader_id = Column(BigInteger)
    description = Column(String, default="")
    level = Column(Integer, default=1)
    members = relationship("Player", back_populates="alliance")
