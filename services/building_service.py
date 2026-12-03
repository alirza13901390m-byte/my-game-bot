‌"""
سرویس ساخت و ارتقای ساختمان‌ها
منطق شبیه کلش آف کلنز
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.player import Player
from models.building import Building, BuildingType, BUILDING_INFO


async def get_player_buildings(session: AsyncSession, player_id: int) -> list[Building]:
    result = await session.execute(
        select(Building).where(Building.player_id == player_id)
    )
    return list(result.scalars().all())


def calculate_upgrade_cost(building_type: str, current_level: int) -> dict:
    """محاسبه هزینه ارتقا (هر سطح گران‌تر)"""
    info = BUILDING_INFO.get(BuildingType(building_type), {})
    base_cost = info.get("base_cost", {"gold": 100})
    multiplier = 1.5 ** current_level
    return {k: int(v * multiplier) for k, v in base_cost.items()}


def calculate_upgrade_time_hours(building_type: str, current_level: int) -> float:
    """زمان ارتقا به ساعت"""
    return 0.1 + (current_level * 0.5)  # پایه ۱۰ دقیقه + نیم ساعت به ازای هر سطح


async def start_upgrade(
    session: AsyncSession,
    player: Player,
    building: Building,
) -> tuple[bool, str]:
    """شروع ارتقای ساختمان"""
    if building.is_upgrading:
        return False, "این ساختمان در حال ارتقا است."

    info = building.get_info()
    max_level = info.get("max_level", 15)
    if building.level >= max_level:
        return False, "این ساختمان به حداکثر سطح رسیده است."

    # محدودیت سطح قلعه
    if building.building_type != BuildingType.TOWN_HALL.value:
        if building.level >= player.town_hall_level:
            return False, f"ابتدا قلعه سلطنتی را به سطح {building.level + 1} برسانید."

    cost = calculate_upgrade_cost(building.building_type, building.level)
    if not player.can_afford(**{k: v for k, v in cost.items() if k in ["gold", "wheat", "wood", "stone", "iron"]}):
        return False, "منابع کافی ندارید."

    # کم کردن منابع
    player.spend(**{k: v for k, v in cost.items() if k in ["gold", "wheat", "wood", "stone", "iron"]})

    # شروع تایمر
    hours = calculate_upgrade_time_hours(building.building_type, building.level)
    building.is_upgrading = True
    building.upgrade_finish_at = datetime.utcnow() + timedelta(hours=hours)

    await session.commit()
    return True, f"ارتقای {info.get('name', building.building_type)} شروع شد. زمان تقریبی: {hours:.1f} ساعت."


async def finish_upgrades(session: AsyncSession, player: Player) -> list[str]:
    """اتمام ارتقاهایی که زمانشان رسیده"""
    now = datetime.utcnow()
    result = await session.execute(
        select(Building).where(
            Building.player_id == player.id,
            Building.is_upgrading == True,
        )
    )
    buildings = result.scalars().all()
    finished = []

    for b in buildings:
        if b.upgrade_finish_at and b.upgrade_finish_at <= now:
            b.level += 1
            b.is_upgrading = False
            b.upgrade_finish_at = None

            # اگر قلعه بود
            if b.building_type == BuildingType.TOWN_HALL.value:
                player.town_hall_level = b.level

            info = b.get_info()
            finished.append(f"{info.get('emoji', '🏠')} {info.get('name')} به سطح {b.level} ارتقا یافت!")

    if finished:
        await session.commit()
    return finished
      
