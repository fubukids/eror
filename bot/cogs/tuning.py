
import discord
from discord.ext import commands
from typing import List, Tuple
from ..utils import game

class Tuning(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Show current rarity weights (admin).")
    @commands.is_owner()
    async def rarity(self, ctx: commands.Context):
        lines = ["**Rarity Weights (sum ~100)**"]
        for r, w in game.RARITY_TABLE:
            lines.append(f"- {r}: {w}")
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Set rarity weight, e.g., /setrarity rare 12")
    @commands.is_owner()
    async def setrarity(self, ctx: commands.Context, rarity: str, weight: int):
        rarity = rarity.lower()
        updated = False
        for i, (r, w) in enumerate(game.RARITY_TABLE):
            if r == rarity:
                game.RARITY_TABLE[i] = (rarity, max(0, weight))
                updated = True
                break
        if not updated:
            return await ctx.reply("Unknown rarity.", mention_author=False)
        await ctx.reply("Rarity weights updated.", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Tuning(bot))
