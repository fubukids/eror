
import discord
from discord.ext import commands
from typing import Optional
from ..utils import db

def _find_guild_by_name(name: str):
    g = db.guilds_all()
    for gid, info in g.items():
        if info.get("name","").lower() == name.lower():
            return gid, info
    return None, None

def _user_guild(uid: int):
    g = db.guilds_all()
    for gid, info in g.items():
        if uid in info.get("members", []):
            return gid, info
    return None, None

class Guilds(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Create a guild.")
    async def guild_create(self, ctx: commands.Context, name: str):
        if _user_guild(ctx.author.id)[0]:
            return await ctx.reply("You are already in a guild.", mention_author=False)
        g = db.guilds_all()
        if any(info.get("name","").lower() == name.lower() for info in g.values()):
            return await ctx.reply("A guild with that name already exists.", mention_author=False)
        gid = str(len(g)+1)
        g[gid] = {"name": name, "leader": ctx.author.id, "members": [ctx.author.id], "coins": 0}
        db.guilds_save(g)
        await ctx.reply(f"Guild **{name}** created! Use `o!guild_join {name}` for others to join.", mention_author=False)

    @commands.hybrid_command(description="Join a guild by name.")
    async def guild_join(self, ctx: commands.Context, name: str):
        if _user_guild(ctx.author.id)[0]:
            return await ctx.reply("You're already in a guild.", mention_author=False)
        gid, info = _find_guild_by_name(name)
        if not gid:
            return await ctx.reply("Guild not found.", mention_author=False)
        info["members"].append(ctx.author.id)
        g = db.guilds_all()
        g[gid] = info
        db.guilds_save(g)
        await ctx.reply(f"You joined **{info['name']}**.", mention_author=False)

    @commands.hybrid_command(description="Donate coins to your guild.")
    async def guild_donate(self, ctx: commands.Context, amount: int):
        gid, info = _user_guild(ctx.author.id)
        if not gid:
            return await ctx.reply("You're not in a guild.", mention_author=False)
        if amount <= 0 or db.get_user(ctx.author.id).get("coins",0) < amount:
            return await ctx.reply("Invalid amount.", mention_author=False)
        db.add_coins(ctx.author.id, -amount)
        g = db.guilds_all()
        info["coins"] += amount
        g[gid] = info
        db.guilds_save(g)
        await ctx.reply(f"Donated {amount} coins to **{info['name']}**.", mention_author=False)

    @commands.hybrid_command(description="Show your guild info.")
    async def guild(self, ctx: commands.Context):
        gid, info = _user_guild(ctx.author.id)
        if not gid:
            return await ctx.reply("You're not in a guild.", mention_author=False)
        lines = [f"**{info['name']}** — Leader <@{info['leader']}> — Coins {info['coins']}"]
        lines.append("Members: " + ", ".join(f"<@{m}>" for m in info["members"][:20]))
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Guild leaderboard by coins.")
    async def guild_lb(self, ctx: commands.Context):
        g = db.guilds_all()
        arr = []
        for gid, info in g.items():
            arr.append((info.get("name",""), info.get("coins",0)))
        arr.sort(key=lambda x: x[1], reverse=True)
        lines = ["**Guild Leaderboard (coins)**"]
        for i, (name, coins) in enumerate(arr[:10], start=1):
            lines.append(f"{i}. {name} — {coins}")
        await ctx.reply("\n".join(lines) if len(lines)>1 else "No guilds yet.", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Guilds(bot))
