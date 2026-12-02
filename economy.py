"""
سیستم اقتصاد بازی شاهان پارسی
منابع، تولید، انبار، بازار و مالیات
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import random

# ====================== منابع بازی ======================
RESOURCES = {
    "طلا": {"name": "طلا", "emoji": "🪙", "base_production": 100, "storage_base": 10000},
    "غله": {"name": "غله", "emoji": "🌾", "base_production": 150, "storage_base": 12000},
    "چوب": {"name": "چوب", "emoji": "🪵", "base_production": 120, "storage_base": 8000},
    "آهن": {"name": "آهن", "emoji": "⚙️", "base_production": 80, "storage_base": 6000},
    "اسب": {"name": "اسب پارسی", "emoji": "🐎", "base_production": 20, "storage_base": 500},
    "زعفران": {"name": "زعفران", "emoji": "🌸", "base_production": 10, "storage_base": 300},  # منبع ویژه ایرانی
    "ابریشم": {"name": "ابریشم", "emoji": "🧵", "base_production": 8, "storage_base": 250},
}

SPECIAL_RESOURCES = ["زعفران", "ابریشم", "اسب"]


@dataclass
class PlayerEconomy:
    user_id: int
    resources: Dict[str, float] = field(default_factory=lambda: {
        "طلا": 5000, "غله": 6000, "چوب": 4000, "آهن": 2000,
        "اسب": 50, "زعفران": 10, "ابریشم": 5
    })
    storage: Dict[str, int] = field(default_factory=lambda: {
        res: data["storage_base"] for res, data in RESOURCES.items()
    })
    production_rates: Dict[str, float] = field(default_factory=lambda: {
        res: data["base_production"] for res, data in RESOURCES.items()
    })
    last_update: datetime = field(default_factory=datetime.now)
    tax_rate: float = 0.05  # ۵٪ مالیات به خزانه
    buildings_level: Dict[str, int] = field(default_factory=dict)  # مثلاً "مزرعه": 5


class EconomyManager:
    def __init__(self):
        self.players: Dict[int, PlayerEconomy] = {}
        self.royal_treasury: Dict[str, float] = {res: 0.0 for res in RESOURCES}

    def get_or_create_player(self, user_id: int) -> PlayerEconomy:
        if user_id not in self.players:
            self.players[user_id] = PlayerEconomy(user_id=user_id)
        return self.players[user_id]

    def update_resources(self, user_id: int) -> Dict[str, float]:
        """محاسبه و اعمال تولید منابع از آخرین به‌روزرسانی"""
        player = self.get_or_create_player(user_id)
        now = datetime.now()
        elapsed_hours = (now - player.last_update).total_seconds() / 3600

        produced = {}
        for res, rate in player.production_rates.items():
            amount = rate * elapsed_hours
            # اعمال مالیات
            tax = amount * player.tax_rate
            net = amount - tax

            # اضافه کردن به انبار (با محدودیت ظرفیت)
            current = player.resources.get(res, 0)
            max_storage = player.storage.get(res, 10000)
            addable = min(net, max_storage - current)
            player.resources[res] = current + max(0, addable)

            # مالیات به خزانه سلطنتی
            self.royal_treasury[res] = self.royal_treasury.get(res, 0) + tax

            produced[res] = addable

        player.last_update = now
        return produced

    def can_afford(self, user_id: int, cost: Dict[str, float]) -> bool:
        player = self.get_or_create_player(user_id)
        self.update_resources(user_id)
        return all(player.resources.get(res, 0) >= amount for res, amount in cost.items())

    def spend(self, user_id: int, cost: Dict[str, float]) -> bool:
        if not self.can_afford(user_id, cost):
            return False
        player = self.players[user_id]
        for res, amount in cost.items():
            player.resources[res] -= amount
        return True

    def add_resources(self, user_id: int, resources: Dict[str, float]):
        player = self.get_or_create_player(user_id)
        self.update_resources(user_id)
        for res, amount in resources.items():
            current = player.resources.get(res, 0)
            max_s = player.storage.get(res, 999999)
            player.resources[res] = min(current + amount, max_s)

    def upgrade_production(self, user_id: int, resource: str, bonus_percent: float):
        """افزایش نرخ تولید (مثلاً با ارتقای ساختمان)"""
        player = self.get_or_create_player(user_id)
        if resource in player.production_rates:
            player.production_rates[resource] *= (1 + bonus_percent / 100)

    def get_status(self, user_id: int) -> str:
        player = self.get_or_create_player(user_id)
        self.update_resources(user_id)

        lines = ["📊 وضعیت اقتصادی قلمرو شما:\n"]
        for res, data in RESOURCES.items():
            amount = player.resources.get(res, 0)
            storage = player.storage.get(res, 0)
            prod = player.production_rates.get(res, 0)
            emoji = data["emoji"]
            lines.append(f"{emoji} {data['name']}: {amount:,.0f} / {storage:,}  (تولید: +{prod:.0f}/ساعت)")

        lines.append(f"\n💰 نرخ مالیات: {player.tax_rate*100:.0f}%")
        return "\n".join(lines)


# نمونه استفاده
if __name__ == "__main__":
    economy = EconomyManager()
    user = 123456
    print(economy.get_status(user))
    print("\nپس از ۱ ساعت تولید:")
    # شبیه‌سازی
    economy.players[user].last_update -= timedelta(hours=1)
    print(economy.get_status(user))
