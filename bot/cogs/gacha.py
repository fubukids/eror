
import random
import discord
from discord.ext import commands
from ..utils import db, game
from .helpers import rarity_emoji

COST_SINGLE = 10  # gems per pull
COST_MULTI = 90   # 10x discount

def _pick_from_rates(rates: dict):
    # rates: rarity->weight (sum to ~100)
    roll = random.randint(1, 100)
    total = 0
    for r in ["legendary","epic","rare","uncommon","common"]:
        w = int(rates.get(r, 0))
        total += w
        if roll <= total:
            return r
    return "common"

class Gacha(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Show current banner rates and pool.")
    async def banner(self, ctx: commands.Context):
        b = db.banners_all().get("default")
        rates = b["rates"]
        lines = ["**Current Banner**"]
        for r in ["legendary","epic","rare","uncommon","common"]:
            lines.append(f"- {r}: {rates.get(r,0)}%")
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Pull the gacha (1 or 10). Uses gems.")
    async def pull(self, ctx: commands.Context, times: int = 1):
        times = 10 if times >= 10 else 1
        b = db.banners_all().get("default")
        rates = b["rates"]
        pool = b["pool"]
        you = db.get_user(ctx.author.id)
        cost = COST_MULTI if times == 10 else COST_SINGLE
        if you.get("gems", 0) < cost:
            return await ctx.reply("Not enough gems.", mention_author=False)
        # pay
        you["gems"] = you.get("gems",0) - cost
        db.set_user(ctx.author.id, you)
        pulls = []
        for _ in range(times):
            r = _pick_from_rates(rates)
            species = random.choice(pool[r])
            db.add_animal(ctx.author.id, species, 1)
            pulls.append((r, species))
        lines = [f"**Pull x{times}** (cost {cost} gems)"]
        for r, s in pulls:
            lines.append(f"- {rarity_emoji(r)} {s} ({r})")
        await ctx.reply("\n".join(lines), mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Gacha(bot))
