"""
سرویس مدیریت بازیکن
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.player import Player
from models.building import Building, BuildingType
from models.hero import Hero, HeroType


async def get_or_create_player(
    session: AsyncSession,
    telegram_id: int,
    username: Optional[str] = None,
    full_name: str = "شاه ناشناس",
) -> Player:
    """گرفتن یا ساخت بازیکن جدید"""
    result = await session.execute(
        select(Player).where(Player.telegram_id == telegram_id)
    )
    player = result.scalar_one_or_none()

    if player:
        player.last_active = datetime.utcnow()
        if username:
            player.username = username
        await session.commit()
        return player

    # ساخت بازیکن جدید
    player = Player(
        telegram_id=telegram_id,
        username=username,
        full_name=full_name,
        kingdom_name=f"قلمرو {full_name}",
    )
    session.add(player)
    await session.flush()

    # ساختمان‌های اولیه (شبیه کلش)
    starter_buildings = [
        Building(player_id=player.id, building_type=BuildingType.TOWN_HALL.value, level=1),
        Building(player_id=player.id, building_type=BuildingType.GOLD_MINE.value, level=1),
        Building(player_id=player.id, building_type=BuildingType.WHEAT_FARM.value, level=1),
        Building(player_id=player.id, building_type=BuildingType.ARMY_CAMP.value, level=1),
        Building(player_id=player.id, building_type=BuildingType.BARRACKS.value, level=1),
    ]
    session.add_all(starter_buildings)

    # قهرمان اولیه (رستم قفل است، بعداً باز می‌شود)
    # فعلاً هیچ قهرمانی آنلاک نیست

    await session.commit()
    await session.refresh(player)
    return player


async def get_player_by_telegram_id(session: AsyncSession, telegram_id: int) -> Optional[Player]:
    result = await session.execute(
        select(Player).where(Player.telegram_id == telegram_id)
    )
    return result.scalar_one_or_none()


async def update_resources_from_collectors(session: AsyncSession, player: Player) -> dict:
    """
    جمع‌آوری منابع از ساختمان‌های تولیدی
    منطق شبیه کلش: بر اساس زمان گذشته و نرخ تولید
    """
    now = datetime.utcnow()
    collected = {"gold": 0, "wheat": 0, "wood": 0, "stone": 0, "iron": 0}

    result = await session.execute(
        select(Building).where(Building.player_id == player.id)
    )
    buildings = result.scalars().all()

    for b in buildings:
        if b.building_type not in [
            BuildingType.GOLD_MINE.value,
            BuildingType.WHEAT_FARM.value,
            BuildingType.WOOD_CUTTER.value,
            BuildingType.STONE_QUARRY.value,
            BuildingType.IRON_MINE.value,
        ]:
            continue

        hours_passed = (now - b.last_collected).total_seconds() / 3600
        if hours_passed < 0.01:  # کمتر از حدود ۳۶ ثانیه
            continue

        rate = b.production_rate()
        amount = int(rate * hours_passed)

        if amount <= 0:
            continue

        if b.building_type == BuildingType.GOLD_MINE.value:
            space = player.gold_capacity - player.gold
            add = min(amount, space)
            player.gold += add
            collected["gold"] += add
        elif b.building_type == BuildingType.WHEAT_FARM.value:
            space = player.wheat_capacity - player.wheat
            add = min(amount, space)
            player.wheat += add
            collected["wheat"] += add
        elif b.building_type == BuildingType.WOOD_CUTTER.value:
            space = player.wood_capacity - player.wood
            add = min(amount, space)
            player.wood += add
            collected["wood"] += add
        elif b.building_type == BuildingType.STONE_QUARRY.value:
            space = player.stone_capacity - player.stone
            add = min(amount, space)
            player.stone += add
            collected["stone"] += add
        elif b.building_type == BuildingType.IRON_MINE.value:
            space = player.iron_capacity - player.iron
            add = min(amount, space)
            player.iron += add
            collected["iron"] += add

        b.last_collected = now

    player.last_resource_collect = now
    await session.commit()
    return collected
      
