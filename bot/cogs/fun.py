
import random
import math
import time
from typing import Optional
import discord
from discord.ext import commands
from ..utils import db
from . import quests as qmod
from .helpers import money_fmt

class Fun(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Pray for good fortune (boosts luck).")
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def pray(self, ctx: commands.Context):
        gain = random.randint(1, 5)
        user = db.get_user(ctx.author.id)
        luck = user.get("luck", 0) + gain
        db.update_user(ctx.author.id, luck=luck)
        await ctx.reply(f"You feel luckier (+{gain} luck).", mention_author=False)

    @commands.hybrid_command(description="Curse someone to reduce their luck.")
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def curse(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        loss = random.randint(1, 5)
        user = db.get_user(target.id)
        luck = max(0, user.get("luck", 0) - loss)
        db.update_user(target.id, luck=luck)
        await ctx.reply(f"{target.mention} feels a chill (-{loss} luck).", mention_author=False)

    @commands.hybrid_command(description="Spin the slots.")
    async def slots(self, ctx: commands.Context, bet: int = 10):
        if bet <= 0:
            return await ctx.reply("Bet must be positive.", mention_author=False)
        user = db.get_user(ctx.author.id)
        if user.get("coins", 0) < bet:
            return await ctx.reply("You don't have enough coins.", mention_author=False)
        db.add_coins(ctx.author.id, -bet)
        reels = [random.choice(["🍒","🍋","🔔","⭐","💎"]) for _ in range(3)]
        payout = 0
        if len(set(reels)) == 1:
            payout = bet * 8
        elif len(set(reels)) == 2:
            payout = bet * 2
        if payout:
            db.add_coins(ctx.author.id, payout)
            qmod.progress(ctx.author.id, 'earn', payout)
        qmod.progress(ctx.author.id, 'slots', 1)
        await ctx.reply(f"Slots: {' '.join(reels)} — {'You win ' + money_fmt(payout) if payout else 'You lost.'}", mention_author=False)

    @commands.hybrid_command(description="Coinflip game.")
    async def coinflip(self, ctx: commands.Context, side: str, bet: int = 10):
        side = side.lower()
        if side not in ("heads", "tails"):
            return await ctx.reply("Choose 'heads' or 'tails'.", mention_author=False)
        if bet <= 0:
            return await ctx.reply("Bet must be positive.", mention_author=False)
        user = db.get_user(ctx.author.id)
        if user.get("coins", 0) < bet:
            return await ctx.reply("You don't have enough coins.", mention_author=False)
        db.add_coins(ctx.author.id, -bet)
        result = random.choice(["heads", "tails"])
        if result == side:
            db.add_coins(ctx.author.id, bet * 2)
            msg = f"It's **{result}**! You win {money_fmt(bet)}."
        else:
            msg = f"It's **{result}**. You lose."
        await ctx.reply(msg, mention_author=False)

    @commands.hybrid_command(description="Fight a simple monster (PvE).")
    async def battle(self, ctx: commands.Context, bet: int = 0):
        hp = 20
        dmg = 0
        turns = 0
        while hp > 0 and turns < 10:
            hit = random.randint(3, 8)
            hp -= hit
            turns += 1
        win = hp <= 0
        reward = random.randint(15, 40) + (bet if win and bet > 0 else 0)
        if bet > 0:
            user = db.get_user(ctx.author.id)
            if user.get("coins", 0) < bet:
                return await ctx.reply("You don't have enough coins for that bet.", mention_author=False)
            db.add_coins(ctx.author.id, -bet)
        if win:
            db.add_coins(ctx.author.id, reward)
            u = db.get_user(ctx.author.id)
            db.update_user(ctx.author.id, wins=u.get("wins",0)+1)
            msg = f"You won in {turns} turns and earned {money_fmt(reward)}!"
        else:
            u = db.get_user(ctx.author.id)
            db.update_user(ctx.author.id, losses=u.get("losses",0)+1)
            msg = "You lost the battle."
        await ctx.reply(msg, mention_author=False)

    @commands.hybrid_command(description="Show your profile (stats).")
    async def profile(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        u = db.get_user(target.id)
        embed = discord.Embed(title=f"{target.display_name}'s Profile", color=discord.Color.blurple())
        embed.add_field(name="Coins", value=str(u.get("coins",0)))
        embed.add_field(name="Luck", value=str(u.get("luck",0)))
        embed.add_field(name="Wins", value=str(u.get("wins",0)))
        embed.add_field(name="Losses", value=str(u.get("losses",0)))
        embed.add_field(name="Animals", value=str(sum(u.get("animals",{}).values())))
        await ctx.reply(embed=embed, mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Fun(bot))
