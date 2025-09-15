
import random
import json
import os
from typing import Optional
import discord
from discord.ext import commands
from ..utils import db, game
from . import quests as qmod
from .helpers import rarity_emoji

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
ANIMALS_PATH = os.path.join(DATA_DIR, "animals.json")

with open(ANIMALS_PATH, "r") as f:
    ANIMALS = json.load(f)

RARITY_TABLE = [
    ("legendary", 1),
    ("epic", 4),
    ("rare", 10),
    ("uncommon", 25),
    ("common", 60),
]

class Animals(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Go hunting for animals to add to your zoo.")
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def hunt(self, ctx: commands.Context):
        eff = db.active_effects(ctx.author.id)
        weights = game.RARITY_TABLE.copy()
        # simple luck bias: if luck_boost active, reduce common weight
        if 'luck_boost' in eff:
            weights = [(r, max(1, w - (5 if r=='common' else 0))) for r, w in weights]
        rarity = game.pick_rarity(weights)
        species = random.choice(ANIMALS[rarity])
        db.add_animal(ctx.author.id, species, 1)
        try:
            qmod.progress(ctx.author.id, 'hunt', 1)
        except Exception:
            pass
        await ctx.reply(f"You found a {rarity_emoji(rarity)} **{species}**!", mention_author=False)

    @commands.hybrid_command(description="Show your zoo collection.")
    async def zoo(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        user = db.get_user(target.id)
        animals = user.get("animals", {})
        if not animals:
            return await ctx.reply(f"{target.mention} has no animals yet.", mention_author=False)
        lines = [f"**{target.display_name}'s Zoo**"]
        for species, qty in sorted(animals.items(), key=lambda x: (-x[1], x[0])):
            lines.append(f"- {species} x{qty}")
        await ctx.reply("\n".join(lines), mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Animals(bot))
