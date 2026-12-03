"""
پایه دیتابیس - آماده برای اتصال به PostgreSQL روی Render
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from config.settings import get_settings

settings = get_settings()

# ساخت Engine
# اگر DATABASE_URL با sqlite شروع شود، از aiosqlite استفاده می‌شود
# اگر postgresql باشد، از asyncpg استفاده می‌شود
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,          # در پروداکشن False باشد
    future=True,
    pool_pre_ping=True,  # برای Render مهم است
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """پایه تمام مدل‌ها"""
    pass


async def get_db() -> AsyncSession:
    """Dependency برای گرفتن سشن دیتابیس"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """ساخت تمام جداول (در استارت‌آپ)"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
      
