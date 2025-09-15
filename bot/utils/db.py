
import json
import os
import time
from typing import Dict, Any, List

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
USERS_PATH = os.path.join(DATA_DIR, "users.json")
MARKET_PATH = os.path.join(DATA_DIR, "market.json")
TRADES_PATH = os.path.join(DATA_DIR, "trades.json")
AUCTIONS_PATH = os.path.join(DATA_DIR, "auctions.json")
DUNGEONS_PATH = os.path.join(DATA_DIR, "dungeons.json")
GUILDS_PATH = os.path.join(DATA_DIR, "guilds.json")
BANNERS_PATH = os.path.join(DATA_DIR, "banners.json")
PETS_PATH = os.path.join(DATA_DIR, "pets.json")

os.makedirs(DATA_DIR, exist_ok=True)
for path, default in [
    (USERS_PATH, {}),
    (MARKET_PATH, {"listings": []}),
    (TRADES_PATH, {"trades": {}}),
    (AUCTIONS_PATH, {"auctions": {}}),
    (DUNGEONS_PATH, {"channels": {}}),
    (GUILDS_PATH, {"guilds": {}}),
    (BANNERS_PATH, {"default": {"rates": {"legendary": 1, "epic": 5, "rare": 15, "uncommon": 29, "common": 50}, "pool": {"legendary": ["dragon","unicorn"], "epic": ["phoenix","griffin"], "rare": ["tiger","bear","panda","dolphin"], "uncommon": ["wolf","eagle","deer","otter"], "common": ["mouse","rabbit","cat","dog","fox","boar"]}}}),
    (PETS_PATH, {}),
]:
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(default, f)

def _load_json(path: str):
    with open(path, "r") as f:
        return json.load(f)

def _save_json(path: str, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

# ---- Users ----
def _load() -> Dict[str, Any]:
    return _load_json(USERS_PATH)

def _save(data: Dict[str, Any]) -> None:
    _save_json(USERS_PATH, data)

def ensure_user(user_id: int) -> Dict[str, Any]:
    data = _load()
    uid = str(user_id)
    if uid not in data:
        data[uid] = {
            "coins": 0,
            "gems": 0,
            "inventory": {},
            "animals": {},
            "last_daily": 0,
            "luck": 0,
            "wins": 0,
            "losses": 0,
            "effects": {},           # name -> expires_at (unix)
            "quest": {},             # quest progress
        }
        _save(data)
    return data[str(user_id)]

def get_user(user_id: int) -> Dict[str, Any]:
    data = _load()
    return data.get(str(user_id)) or ensure_user(user_id)

def set_user(user_id: int, payload: Dict[str, Any]) -> None:
    data = _load()
    data[str(user_id)] = payload
    _save(data)

def update_user(user_id: int, **fields):
    user = get_user(user_id)
    user.update(fields)
    set_user(user_id, user)

def add_coins(user_id: int, amount: int) -> int:
    user = get_user(user_id)
    user["coins"] = max(0, user.get("coins", 0) + int(amount))
    set_user(user_id, user)
    return user["coins"]

def add_item(user_id: int, item: str, qty: int = 1) -> None:
    user = get_user(user_id)
    inv = user.get("inventory", {})
    inv[item] = inv.get(item, 0) + qty
    user["inventory"] = inv
    set_user(user_id, user)

def remove_item(user_id: int, item: str, qty: int = 1) -> bool:
    user = get_user(user_id)
    inv = user.get("inventory", {})
    have = inv.get(item, 0)
    if have < qty:
        return False
    inv[item] = have - qty
    if inv[item] <= 0:
        del inv[item]
    user["inventory"] = inv
    set_user(user_id, user)
    return True

def add_animal(user_id: int, species: str, qty: int = 1) -> None:
    user = get_user(user_id)
    animals = user.get("animals", {})
    animals[species] = animals.get(species, 0) + qty
    user["animals"] = animals
    set_user(user_id, user)

def remove_animal(user_id: int, species: str, qty: int = 1) -> bool:
    user = get_user(user_id)
    animals = user.get("animals", {})
    have = animals.get(species, 0)
    if have < qty:
        return False
    animals[species] = have - qty
    if animals[species] <= 0:
        del animals[species]
    user["animals"] = animals
    set_user(user_id, user)
    return True

def active_effects(user_id: int) -> Dict[str, int]:
    user = get_user(user_id)
    eff = user.get("effects", {})
    now = int(time.time())
    changed = False
    for k, exp in list(eff.items()):
        if exp and exp < now:
            del eff[k]
            changed = True
    if changed:
        user["effects"] = eff
        set_user(user_id, user)
    return eff

def apply_effect(user_id: int, name: str, seconds: int):
    user = get_user(user_id)
    now = int(time.time())
    eff = user.get("effects", {})
    expires = now + max(0, seconds)
    prev = eff.get(name, 0)
    eff[name] = max(prev, expires)  # extend if higher
    user["effects"] = eff
    set_user(user_id, user)

# ---- Market ----
def market_listings() -> List[Dict[str, Any]]:
    return _load_json(MARKET_PATH)["listings"]

def market_save(listings: List[Dict[str, Any]]):
    _save_json(MARKET_PATH, {"listings": listings})

# ---- Trades ----
def trades_all():
    return _load_json(TRADES_PATH)["trades"]

def trades_save(trades):
    _save_json(TRADES_PATH, {"trades": trades})


# ---- Auctions ----
def auctions_all():
    return _load_json(AUCTIONS_PATH)["auctions"]

def auctions_save(a):
    _save_json(AUCTIONS_PATH, {"auctions": a})

# ---- Dungeons (per-channel bosses) ----
def dungeons_all():
    return _load_json(DUNGEONS_PATH)["channels"]

def dungeons_save(ch):
    _save_json(DUNGEONS_PATH, {"channels": ch})

# ---- Guilds ----
def guilds_all():
    return _load_json(GUILDS_PATH)["guilds"]

def guilds_save(g):
    _save_json(GUILDS_PATH, {"guilds": g})

# ---- Banners ----
def banners_all():
    return _load_json(BANNERS_PATH)

def banners_save(b):
    _save_json(BANNERS_PATH, b)

# ---- Pets (per user -> pet dict) ----
def pets_all():
    return _load_json(PETS_PATH)

def pets_save(p):
    _save_json(PETS_PATH, p)
