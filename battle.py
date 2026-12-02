"""
سیستم حمله ساده
"""

import random
from datetime import datetime, timedelta

def calculate_power(army: dict) -> int:
    power_map = {"پیاده": 10, "کماندار": 15, "سواره": 30}
    return sum(army.get(u, 0) * power_map.get(u, 0) for u in power_map)

def attack(attacker, defender) -> dict:
    """
    حمله ساده. برمی‌گرداند نتیجه و غنیمت.
    """
    att_power = calculate_power(attacker.army)
    def_power = calculate_power(defender.army) + (defender.buildings.get("قلعه", 1) * 50)

    # شانس پیروزی
    total = att_power + def_power
    if total == 0:
        win = False
    else:
        win_chance = att_power / total
        win = random.random() < win_chance

    loot = {}
    losses_att = {}
    losses_def = {}

    if win and att_power > 0:
        # غارت ۳۰٪ منابع قابل دسترس
        for res in ["طلا", "غله", "چوب", "آهن"]:
            available = defender.resources.get(res, 0) * 0.3
            loot[res] = int(available)
            defender.resources[res] -= loot[res]
            attacker.resources[res] = min(
                attacker.resources.get(res, 0) + loot[res],
                attacker.storage.get(res, 999999)
            )
        # تلفات
        loss_rate_att = 0.2
        loss_rate_def = 0.4
    else:
        loss_rate_att = 0.5
        loss_rate_def = 0.15
        loot = {}

    for unit in list(attacker.army.keys()):
        lost = int(attacker.army[unit] * loss_rate_att)
        losses_att[unit] = lost
        attacker.army[unit] = max(0, attacker.army[unit] - lost)

    for unit in list(defender.army.keys()):
        lost = int(defender.army[unit] * loss_rate_def)
        losses_def[unit] = lost
        defender.army[unit] = max(0, defender.army[unit] - lost)

    return {
        "win": win,
        "loot": loot,
        "losses_attacker": losses_att,
        "losses_defender": losses_def,
        "att_power": att_power,
        "def_power": def_power,
    }
