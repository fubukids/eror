
import random, time
import discord
from discord.ext import commands
from ..utils import db
from .helpers import money_fmt

BOSS_TEMPLATES = [
    {"name": "Slime King", "hp": 300, "min": 8, "max": 20, "reward": (80, 140)},
    {"name": "Stone Golem", "hp": 450, "min": 10, "max": 25, "reward": (120, 200)},
    {"name": "Ancient Dragon", "hp": 800, "min": 15, "max": 35, "reward": (200, 350)},
]

def _get_channel_boss(cid: int):
    d = db.dungeons_all()
    return d.get(str(cid))

def _set_channel_boss(cid: int, boss: dict | None):
    d = db.dungeons_all()
    if boss is None:
        if str(cid) in d: del d[str(cid)]
    else:
        d[str(cid)] = boss
    db.dungeons_save(d)

class Dungeon(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Start a raid boss in this channel.")
    async def raid_start(self, ctx: commands.Context):
        if _get_channel_boss(ctx.channel.id):
            return await ctx.reply("A boss is already active here.", mention_author=False)
        tmpl = random.choice(BOSS_TEMPLATES).copy()
        tmpl["hp_left"] = tmpl["hp"]
        tmpl["started"] = int(time.time())
        tmpl["contributors"] = {}  # uid -> dmg
        _set_channel_boss(ctx.channel.id, tmpl)
        await ctx.reply(f"**{tmpl['name']}** appears with {tmpl['hp']} HP! Use `o!raid_attack`.", mention_author=False)

    @commands.hybrid_command(description="Attack the current raid boss.")
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def raid_attack(self, ctx: commands.Context):
        boss = _get_channel_boss(ctx.channel.id)
        if not boss:
            return await ctx.reply("No active boss. Use `o!raid_start`.", mention_author=False)
        dmg = random.randint(boss["min"], boss["max"])
        boss["hp_left"] = max(0, boss["hp_left"] - dmg)
        contrib = boss["contributors"]
        contrib[str(ctx.author.id)] = contrib.get(str(ctx.author.id), 0) + dmg
        _set_channel_boss(ctx.channel.id, boss)
        msg = f"You dealt **{dmg}**. Boss HP: {boss['hp_left']}/{boss['hp']}."
        if boss["hp_left"] == 0:
            low, high = boss["reward"]
            total = sum(contrib.values()) or 1
            # split reward proportional to damage
            for uid_str, d in contrib.items():
                share = max(low, int(high * (d/total)))
                db.add_coins(int(uid_str), share)
            _set_channel_boss(ctx.channel.id, None)
            msg += " Boss defeated! Rewards distributed."
        await ctx.reply(msg, mention_author=False)

    @commands.hybrid_command(description="Show boss status.")
    async def raid(self, ctx: commands.Context):
        boss = _get_channel_boss(ctx.channel.id)
        if not boss:
            return await ctx.reply("No active boss.", mention_author=False)
        top = sorted(boss["contributors"].items(), key=lambda x: x[1], reverse=True)[:5]
        lines = [f"**{boss['name']}** HP {boss['hp_left']}/{boss['hp']}"]
        for uid, dmg in top:
            lines.append(f"- <@{uid}> {dmg} dmg")
        await ctx.reply("\n".join(lines), mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Dungeon(bot))
