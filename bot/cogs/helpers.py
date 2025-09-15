
def money_fmt(n: int) -> str:
    return f"{n:,} coins"

def rarity_emoji(rarity: str) -> str:
    return {
        "common": "🟩",
        "uncommon": "🟦",
        "rare": "🟪",
        "epic": "🟥",
        "legendary": "🟨"
    }.get(rarity, "⬜")
