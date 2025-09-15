
import discord
from discord.ext import commands
from ..utils import db, game
from .helpers import money_fmt

class Crafting(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Show available crafting recipes.")
    async def recipes(self, ctx: commands.Context):
        lines = ["**Crafting Recipes**"]
        for out, spec in game.RECIPES.items():
            need = ", ".join(f"{k} x{v}" for k,v in spec["inputs"].items())
            lines.append(f"- **{out}** <= {need} + {money_fmt(spec['cost'])}")
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Craft an item using recipes.")
    async def craft(self, ctx: commands.Context, item: str, qty: int = 1):
        item = item.lower()
        if item not in game.RECIPES:
            return await ctx.reply("Unknown recipe.", mention_author=False)
        spec = game.RECIPES[item]
        total_cost = spec["cost"] * qty
        you = db.get_user(ctx.author.id)
        if you.get("coins",0) < total_cost:
            return await ctx.reply("Not enough coins.", mention_author=False)
        # check inputs
        for k,v in spec["inputs"].items():
            if you.get("inventory",{}).get(k,0) < v*qty:
                return await ctx.reply("Missing ingredients.", mention_author=False)
        # pay and consume
        db.add_coins(ctx.author.id, -total_cost)
        for k,v in spec["inputs"].items():
            db.remove_item(ctx.author.id, k, v*qty)
        db.add_item(ctx.author.id, item, qty)
        await ctx.reply(f"Crafted **{qty}x {item}** for {money_fmt(total_cost)}.", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Crafting(bot))
