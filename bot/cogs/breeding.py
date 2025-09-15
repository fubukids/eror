
import random
import discord
from discord.ext import commands
from ..utils import db, game
from .helpers import rarity_emoji

UPGRADE_CHANCE = {
    "common": 0.20,
    "uncommon": 0.15,
    "rare": 0.10,
    "epic": 0.05,
}

ORDER = ["common","uncommon","rare","epic","legendary"]

def upgrade(r):
    if r not in ORDER: 
        return r
    i = ORDER.index(r)
    return ORDER[min(i+1, len(ORDER)-1)]

class Breeding(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Breed two animals to attempt an upgrade.")
    async def breed(self, ctx: commands.Context, species: str, rarity: str = "common"):
        species = species.lower()
        rarity = rarity.lower()
        you = db.get_user(ctx.author.id)
        if you.get("animals",{}).get(species,0) < 2:
            return await ctx.reply("You need at least 2 of that species.", mention_author=False)
        # consume two parents
        db.remove_animal(ctx.author.id, species, 2)
        # determine result: same rarity, maybe upgraded
        if random.random() < UPGRADE_CHANCE.get(rarity, 0.0):
            new_r = upgrade(rarity)
        else:
            new_r = rarity
        # give 1 offspring (same species)
        db.add_animal(ctx.author.id, species, 1)
        await ctx.reply(f"Breeding result: {rarity_emoji(new_r)} **{species}** ({new_r}).", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Breeding(bot))
