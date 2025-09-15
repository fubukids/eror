
import asyncio
import time
import random
import discord
from discord.ext import commands
from typing import Optional
from .helpers import money_fmt
from ..utils import db, game

DAILY_COOLDOWN = 20 * 60  # 20 minutes for demo; change to 24*60*60 for daily
START_BAL = 100

SHOP = {
    "cookie": 25,
    "potion": 120,
    "lucky_charm": 500,
}

class Economy(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Helpers
    def ensure(self, uid: int):
        u = db.ensure_user(uid)
        if u.get("coins", 0) == 0 and u.get("gems", 0) == 0 and u.get("inventory", {}) == {} and u.get("animals", {}) == {} and u.get("last_daily", 0) == 0:
            # Give a starter bonus once
            db.add_coins(uid, START_BAL)
        return db.get_user(uid)

    @commands.hybrid_command(description="Claim your daily reward.")
    async def daily(self, ctx: commands.Context):
        user = self.ensure(ctx.author.id)
        now = int(time.time())
        if now - user.get("last_daily", 0) < DAILY_COOLDOWN:
            remain = DAILY_COOLDOWN - (now - user.get("last_daily", 0))
            await ctx.reply(f"You've already claimed. Try again in **{remain//60}m {remain%60}s**.", mention_author=False)
            return
        reward = random.randint(75, 150)
        bonus = max(0, min(100, user.get("luck", 0)))
        reward += bonus // 10
        new_bal = db.add_coins(ctx.author.id, reward)
        db.update_user(ctx.author.id, last_daily=now)
        await ctx.reply(f"**Daily!** You received {money_fmt(reward)}. Balance: {money_fmt(new_bal)}", mention_author=False)

    @commands.hybrid_command(description="Show your balance.")
    async def balance(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        user = db.get_user(target.id)
        await ctx.reply(f"{target.mention} has {money_fmt(user.get('coins', 0))}.", mention_author=False)

    @commands.hybrid_command(description="Give coins to another user.")
    async def give(self, ctx: commands.Context, member: discord.Member, amount: int):
        if amount <= 0:
            return await ctx.reply("Amount must be positive.", mention_author=False)
        if member.id == ctx.author.id:
            return await ctx.reply("You can't pay yourself.", mention_author=False)
        you = db.get_user(ctx.author.id)
        if you.get("coins", 0) < amount:
            return await ctx.reply("Not enough coins.", mention_author=False)
        db.add_coins(ctx.author.id, -amount)
        db.add_coins(member.id, amount)
        await ctx.reply(f"Transferred {money_fmt(amount)} to {member.mention}.", mention_author=False)

    @commands.hybrid_command(description="Open the shop.")
    async def shop(self, ctx: commands.Context):
        lines = [f"**Shop**"]
        for item, price in SHOP.items():
            lines.append(f"- **{item}** — {money_fmt(price)}")
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Buy an item from the shop.")
    async def buy(self, ctx: commands.Context, item: str, qty: int = 1):
        item = item.lower()
        if item not in SHOP:
            return await ctx.reply("Item not found.", mention_author=False)
        if qty <= 0 or qty > 100:
            return await ctx.reply("Invalid qty (1-100).", mention_author=False)
        cost = SHOP[item] * qty
        user = db.get_user(ctx.author.id)
        if user.get("coins", 0) < cost:
            return await ctx.reply("You can't afford that.", mention_author=False)
        db.add_coins(ctx.author.id, -cost)
        db.add_item(ctx.author.id, item, qty)
        await ctx.reply(f"Purchased **{qty}x {item}** for {money_fmt(cost)}.", mention_author=False)

    @commands.hybrid_command(description="Show your inventory.")
    async def inventory(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        user = db.get_user(target.id)
        inv = user.get("inventory", {})
        if not inv:
            return await ctx.reply(f"{target.mention} has an empty inventory.", mention_author=False)
        lines = [f"**{target.display_name}'s Inventory**"]
        for k, v in inv.items():
            lines.append(f"- {k} x{v}")
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Use an item in your inventory.")
    async def use(self, ctx: commands.Context, item: str):
        item = item.lower()
        if item == "lucky_charm":
            if not db.remove_item(ctx.author.id, item, 1):
                return await ctx.reply("You don't have that item.", mention_author=False)
            user = db.get_user(ctx.author.id)
            luck = user.get("luck", 0) + 5
            db.update_user(ctx.author.id, luck=luck)
            return await ctx.reply("You feel luckier! (+5 luck)", mention_author=False)
        elif item == "cookie":
            if not db.remove_item(ctx.author.id, item, 1):
                return await ctx.reply("You don't have that item.", mention_author=False)
            gain = random.randint(10, 25)
            new_bal = db.add_coins(ctx.author.id, gain)
            return await ctx.reply(f"Yum! Gained {money_fmt(gain)}. Balance: {money_fmt(new_bal)}", mention_author=False)
        elif item == "potion":
            if not db.remove_item(ctx.author.id, item, 1):
                return await ctx.reply("You don't have that item.", mention_author=False)
            # simple buff on next hunt (handled in animals cog via luck)
            user = db.get_user(ctx.author.id)
            luck = user.get("luck", 0) + 10
            db.update_user(ctx.author.id, luck=luck)
            return await ctx.reply("A warm glow surrounds you. (+10 luck)", mention_author=False)
        elif item == "xp_boost":
            if not db.remove_item(ctx.author.id, item, 1):
                return await ctx.reply("You don't have that item.", mention_author=False)
            db.apply_effect(ctx.author.id, "xp_boost", game.EFFECTS["xp_boost"])
            return await ctx.reply("XP boost active for 30m.", mention_author=False)
        elif item == "bait":
            if not db.remove_item(ctx.author.id, item, 1):
                return await ctx.reply("You don't have that item.", mention_author=False)
            db.apply_effect(ctx.author.id, "luck_boost", game.EFFECTS["bait"])
            return await ctx.reply("You sprinkle bait... hunting odds improved for 15m.", mention_author=False)
        else:
            return await ctx.reply("Unknown item.", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Economy(bot))
