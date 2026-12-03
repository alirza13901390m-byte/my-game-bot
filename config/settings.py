"""
تنظیمات اصلی بازی شاهان پارس
از متغیرهای محیطی (Environment Variables) خوانده می‌شود.
روی Render فقط کافی است متغیرها را تنظیم کنید.
"""

from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ==================== تلگرام ====================
    BOT_TOKEN: str = "YOUR_BOT_TOKEN_HERE"  # روی Render از Environment Variable بخوانید
    ADMIN_IDS: str = ""  # لیست آیدی ادمین‌ها با کاما جدا شده، مثلا: 123456,789012

    # ==================== دیتابیس ====================
    # برای توسعه محلی (SQLite)
    DATABASE_URL: str = "sqlite+aiosqlite:///./shahan_pars.db"

    # برای Render (PostgreSQL) این را جایگزین کنید:
    # DATABASE_URL=postgresql+asyncpg://user:password@host:port/dbname
    # یا از متغیرهای Render استفاده کنید:
    # DATABASE_URL = f"postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

    # ==================== بازی ====================
    GAME_NAME: str = "شاهان پارس"
    GAME_VERSION: str = "1.0.0"
    MAX_PLAYERS_PER_ALLIANCE: int = 50
    ATTACK_COOLDOWN_SECONDS: int = 300  # ۵ دقیقه
    RESOURCE_TICK_SECONDS: int = 60     # هر ۶۰ ثانیه منابع تولید می‌شود (در جاب)

    # ==================== محدودیت‌ها (شبیه کلش) ====================
    MAX_BUILDING_LEVEL: int = 15
    MAX_TROOP_LEVEL: int = 10
    MAX_HERO_LEVEL: int = 100

    @property
    def admin_id_list(self) -> list[int]:
        if not self.ADMIN_IDS:
            return []
        return [int(x.strip()) for x in self.ADMIN_IDS.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
