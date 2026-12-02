# utils/game_utils.py content is already good from previous, but ensure it exists
import json
import os
from datetime import datetime
from sqlalchemy.orm import Session
from models import Player
from config import STARTING_RESOURCES

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

def load_json(name):
    with open(os.path.join(DATA_DIR, name), "r", encoding="utf-8") as f:
        return json.load(f)

BUILDINGS = load_json("buildings.json")
UNITS = load_json("units.json")
TECHNOLOGIES = load_json("technologies.json")
HEROES = load_json("heroes.json")

def calculate_building_cost(name, level):
    d = BUILDINGS.get(name, {})
    base = d.get("cost_base", {})
    m = d.get("cost_multiplier", 1.5)
    return {k: int(v * (m ** level)) for k, v in base.items()}

def get_production_bonuses(player):
    b = {"food_production_bonus": 0, "gold_production_bonus": 0, "iron_production_bonus": 0,
         "defense_bonus": 0, "archer_attack_bonus": 0, "army_attack_bonus": 0}
    for t in player.technologies or []:
        for k, v in TECHNOLOGIES.get(t, {}).get("effects", {}).items():
            if k in b:
                b[k] += v
    return b

def update_resources(player):
    now = datetime.utcnow()
    hours = max((now - (player.last_resource_update or now)).total_seconds() / 3600, 0)
    if hours < 0.05:
        return
    bonuses = get_production_bonuses(player)
    prod = {"طلا": 0, "غذا": 0, "چوب": 0, "سنگ": 0, "آهن": 0}
    for bn, lv in (player.buildings or {}).items():
        for res, amt in BUILDINGS.get(bn, {}).get("production_per_hour", {}).items():
            bonus = bonuses.get({"غذا": "food_production_bonus", "طلا": "gold_production_bonus", "آهن": "iron_production_bonus"}.get(res, ""), 0)
            prod[res] += amt * lv * hours * (1 + bonus)
    for r, a in prod.items():
        player.resources[r] = player.resources.get(r, 0) + int(a)
    player.last_resource_update = now

def get_or_create_player(db: Session, tid: int, username=None):
    p = db.query(Player).filter(Player.telegram_id == tid).first()
    if not p:
        p = Player(telegram_id=tid, username=username, resources=STARTING_RESOURCES.copy(),
                   buildings={"قلعه سلطنتی": 1, "مزرعه": 1, "چوپ‌بری": 1}, army={"پیاده‌نظام": 40}, technologies=[])
        db.add(p)
        db.commit()
        db.refresh(p)
    return p

def can_afford(res, cost):
    return all(res.get(k, 0) >= v for k, v in cost.items())

def spend_resources(player, cost):
    for k, v in cost.items():
        player.resources[k] = player.resources.get(k, 0) - v
