
import random, time
import discord
from discord.ext import commands
from ..utils import db

BASE_STATS = {"str": 1, "agi": 1, "vit": 1}
STAT_ORDER = ["str","agi","vit"]

def _ensure_pet(uid: int, species: str):
    species = species.lower()
    pets = db.pets_all()
    user = str(uid)
    u = pets.get(user, {})
    if species not in u:
        u[species] = {"lvl": 1, "xp": 0, "stats": BASE_STATS.copy()}
        pets[user] = u
        db.pets_save(pets)
    return db.pets_all()[user][species]

def _add_xp(uid: int, species: str, amount: int):
    pets = db.pets_all()
    user = str(uid)
    pet = pets.get(user, {}).get(species)
    if not pet:
        pet = _ensure_pet(uid, species)
        pets = db.pets_all()
        pet = pets[str(uid)][species]
    pet["xp"] += amount
    while pet["xp"] >= 100:
        pet["xp"] -= 100
        pet["lvl"] += 1
        # stat up rotate
        key = STAT_ORDER[(pet["lvl"]-1) % len(STAT_ORDER)]
        pet["stats"][key] = pet["stats"].get(key,1) + 1
    pets[user][species] = pet
    db.pets_save(pets)

class Pets(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Adopt a pet species (uses one of your animals).")
    async def adopt(self, ctx: commands.Context, species: str):
        species = species.lower()
        if not db.remove_animal(ctx.author.id, species, 1):
            return await ctx.reply("You don't own that species in your zoo.", mention_author=False)
        _ensure_pet(ctx.author.id, species)
        await ctx.reply(f"You adopted a **{species}** as a pet!", mention_author=False)

    @commands.hybrid_command(description="Train your pet to gain XP.")
    async def train(self, ctx: commands.Context, species: str):
        species = species.lower()
        _ensure_pet(ctx.author.id, species)
        gain = random.randint(15, 30)
        _add_xp(ctx.author.id, species, gain)
        await ctx.reply(f"Your **{species}** trained and gained {gain} XP!", mention_author=False)

    @commands.hybrid_command(description="Show your pet's stats.")
    async def pet(self, ctx: commands.Context, species: str):
        species = species.lower()
        pets = db.pets_all()
        u = pets.get(str(ctx.author.id), {})
        p = u.get(species)
        if not p:
            return await ctx.reply("You don't have that pet.", mention_author=False)
        s = p["stats"]
        await ctx.reply(f"**{species}** — Lvl {p['lvl']} | XP {p['xp']}/100 | STR {s['str']} AGI {s['agi']} VIT {s['vit']}", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Pets(bot))
