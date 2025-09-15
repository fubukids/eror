
import time
import random

# Rarity weights (editable via admin command)
RARITY_TABLE = [
    ("legendary", 1),
    ("epic", 4),
    ("rare", 10),
    ("uncommon", 25),
    ("common", 60),
]

# Crafting recipes: output -> {inputs, cost}
RECIPES = {
    "lucky_charm": {"inputs": {"cookie": 2}, "cost": 50},
    "xp_boost": {"inputs": {"potion": 1}, "cost": 100},
    "bait": {"inputs": {"cookie": 1}, "cost": 15},
}

# Item effect durations (seconds)
EFFECTS = {
    "luck_boost": 30 * 60,
    "xp_boost": 30 * 60,
    "bait": 15 * 60,
}

def pick_rarity(weights=None):
    table = weights or RARITY_TABLE
    roll = random.randint(1, 100)
    total = 0
    for r, chance in table:
        total += chance
        if roll <= total:
            return r
    return table[-1][0]

def clamp(v, lo, hi):
    return max(lo, min(hi, v))
