"""
سیستم اقتصاد ساده - شاهان پارسی (نسخه کلش‌مانند)
"""

from dataclasses import dataclass, field
from typing import Dict
from datetime import datetime, timedelta

RESOURCES = ["طلا", "غله", "چوب", "آهن"]

@dataclass
class Player:
    user_id: int
    resources: Dict[str, float] = field(default_factory=lambda: {
        "طلا": 10000, "غله": 10000, "چوب": 8000, "آهن": 5000
    })
    storage: Dict[str, int] = field(default_factory=lambda: {
        "طلا": 50000, "غله": 50000, "چوب": 40000, "آهن": 30000
    })
    production: Dict[str, float] = field(default_factory=lambda: {
        "طلا": 200, "غله": 300, "چوب": 250, "آهن": 150
    })
    last_update: datetime = field(default_factory=datetime.now)
    buildings: Dict[str, int] = field(default_factory=lambda: {
        "قلعه": 1, "مزرعه": 1, "معدن_چوب": 1, "معدن_آهن": 1, "انبار": 1, "پادگان": 1
    })
    army: Dict[str, int] = field(default_factory=lambda: {
        "پیاده": 0, "کماندار": 0, "سواره": 0
    })
    training: Dict[str, tuple] = field(default_factory=dict)  # unit: (amount, finish_time)


class GameEconomy:
    def __init__(self):
        self.players: Dict[int, Player] = {}

    def get_player(self, user_id: int) -> Player:
        if user_id not in self.players:
            self.players[user_id] = Player(user_id=user_id)
        self._update(self.players[user_id])
        return self.players[user_id]

    def _update(self, p: Player):
        now = datetime.now()
        hours = (now - p.last_update).total_seconds() / 3600
        if hours <= 0:
            return
        for res in RESOURCES:
            produced = p.production[res] * hours
            p.resources[res] = min(p.resources[res] + produced, p.storage[res])
        p.last_update = now

        # چک آموزش نیرو
        finished = []
        for unit, (amount, finish) in p.training.items():
            if now >= finish:
                p.army[unit] = p.army.get(unit, 0) + amount
                finished.append(unit)
        for unit in finished:
            del p.training[unit]

    def status(self, user_id: int) -> str:
        p = self.get_player(user_id)
        text = "🏰 وضعیت قلمرو:\n\n"
        text += "📦 منابع:\n"
        for r in RESOURCES:
            text += f"• {r}: {p.resources[r]:,.0f} / {p.storage[r]:,}\n"
        text += "\n🏗️ ساختمان‌ها:\n"
        for b, lvl in p.buildings.items():
            text += f"• {b}: سطح {lvl}\n"
        text += "\n⚔️ ارتش:\n"
        for u, c in p.army.items():
            text += f"• {u}: {c}\n"
        if p.training:
            text += "\n⏳ در حال آموزش:\n"
            for u, (amt, fin) in p.training.items():
                left = int((fin - datetime.now()).total_seconds() / 60)
                text += f"• {amt} {u} ({left} دقیقه)\n"
        return text
