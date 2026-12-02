"""
ارتش و آموزش نیرو
"""

from datetime import datetime, timedelta

TROOPS = {
    "پیاده": {"cost": {"غله": 50, "آهن": 20}, "power": 10, "time": 1},      # دقیقه برای هر نفر
    "کماندار": {"cost": {"غله": 60, "چوب": 30}, "power": 15, "time": 1.5},
    "سواره": {"cost": {"غله": 100, "آهن": 50, "طلا": 30}, "power": 30, "time": 3},
}

def can_train(player, troop: str, amount: int) -> bool:
    info = TROOPS.get(troop)
    if not info:
        return False
    for res, cost in info["cost"].items():
        if player.resources.get(res, 0) < cost * amount:
            return False
    return True

def start_training(player, troop: str, amount: int) -> bool:
    if not can_train(player, troop, amount):
        return False
    info = TROOPS[troop]
    for res, cost in info["cost"].items():
        player.resources[res] -= cost * amount
    minutes = info["time"] * amount
    finish = datetime.now() + timedelta(minutes=minutes)
    player.training[troop] = (amount, finish)
    return True
