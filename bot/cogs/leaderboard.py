
import discord
from discord.ext import commands
from ..utils import db

def _sorted_users(key_fn, top=10):
    data = db._load()
    arr = []
    for uid, u in data.items():
        arr.append((int(uid), key_fn(u)))
    arr.sort(key=lambda x: x[1], reverse=True)
    return arr[:top]

class Leaderboard(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Global leaderboard: coins/animals/wins.")
    async def lb(self, ctx: commands.Context, category: str = "coins"):
        category = category.lower()
        if category == "coins":
            top = _sorted_users(lambda u: u.get("coins",0))
        elif category == "animals":
            top = _sorted_users(lambda u: sum(u.get("animals",{}).values()))
        elif category == "wins":
            top = _sorted_users(lambda u: u.get("wins",0))
        else:
            return await ctx.reply("Choose: coins, animals, wins.", mention_author=False)
        lines = [f"**Leaderboard: {category}**"]
        for i, (uid, val) in enumerate(top, start=1):
            lines.append(f"{i}. <@{uid}> — {val}")
        await ctx.reply("\n".join(lines) if len(lines)>1 else "No data.", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Leaderboard(bot))
