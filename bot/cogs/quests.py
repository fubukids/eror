
import time
import discord
from discord.ext import commands
from ..utils import db

DAILY_RESET = 24*60*60

QUEST_DEFS = {
    "hunter": {"desc": "Hunt 3 times", "key": "hunt", "target": 3, "reward": 75},
    "gambler": {"desc": "Play 2 slots", "key": "slots", "target": 2, "reward": 50},
    "earner": {"desc": "Earn 150 coins total", "key": "earn", "target": 150, "reward": 50},
}

def _ensure_quests(uid: int):
    u = db.get_user(uid)
    q = u.get("quest", {})
    if "reset_at" not in q or int(time.time()) >= q.get("reset_at", 0):
        q = {"progress": {"hunt":0,"slots":0,"earn":0}, "claimed": [], "reset_at": int(time.time())+DAILY_RESET}
        db.update_user(uid, quest=q)
    return db.get_user(uid)["quest"]

def progress(uid: int, key: str, amount: int):
    q = _ensure_quests(uid)
    prog = q["progress"]
    prog[key] = prog.get(key, 0) + amount
    q["progress"] = prog
    db.update_user(uid, quest=q)

class Quests(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="View your daily quests.")
    async def quests(self, ctx: commands.Context):
        q = _ensure_quests(ctx.author.id)
        lines = ["**Daily Quests**"]
        remaining = q["reset_at"] - int(time.time())
        lines.append(f"Resets in: {remaining//3600}h {(remaining%3600)//60}m")
        for name, spec in QUEST_DEFS.items():
            cur = q["progress"].get(spec["key"], 0)
            status = "✅" if name in q.get("claimed", []) else f"{cur}/{spec['target']}"
            lines.append(f"- {spec['desc']} — {status} (reward {spec['reward']})")
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Claim a completed quest by name.")
    async def claim(self, ctx: commands.Context, quest_name: str):
        quest_name = quest_name.lower()
        if quest_name not in QUEST_DEFS:
            return await ctx.reply("Unknown quest.", mention_author=False)
        q = _ensure_quests(ctx.author.id)
        if quest_name in q.get("claimed", []):
            return await ctx.reply("Already claimed.", mention_author=False)
        spec = QUEST_DEFS[quest_name]
        if q["progress"].get(spec["key"], 0) < spec["target"]:
            return await ctx.reply("Not completed yet.", mention_author=False)
        q["claimed"] = q.get("claimed", []) + [quest_name]
        db.update_user(ctx.author.id, quest=q)
        db.add_coins(ctx.author.id, spec["reward"])
        await ctx.reply(f"Claimed **{quest_name}** for {spec['reward']} coins!", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Quests(bot))
