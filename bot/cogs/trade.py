
import time, uuid
import discord
from discord.ext import commands
from typing import Optional, Dict, Any
from ..utils import db

class Trade(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _new_trade(self, u1: int, u2: int) -> str:
        trades = db.trades_all()
        tid = str(uuid.uuid4())[:8]
        trades[tid] = {
            "a": u1, "b": u2,
            "a_offer": {"coins":0, "items":{}, "animals":{}},
            "b_offer": {"coins":0, "items":{}, "animals":{}},
            "a_ready": False, "b_ready": False,
            "created": int(time.time())
        }
        db.trades_save(trades)
        return tid

    @commands.hybrid_command(description="Open a trade with another user.")
    async def trade(self, ctx: commands.Context, user: discord.Member):
        if user.id == ctx.author.id:
            return await ctx.reply("You can't trade with yourself.", mention_author=False)
        tid = self._new_trade(ctx.author.id, user.id)
        await ctx.reply(f"Trade opened with {user.mention}. ID: `{tid}`. Use `o!toffer`, `o!tready`, `o!tcancel`.", mention_author=False)

    @commands.hybrid_command(description="Offer coins/items/animals to a trade.")
    async def toffer(self, ctx: commands.Context, trade_id: str, kind: str, name: str = "", qty: int = 0):
        trades = db.trades_all()
        t = trades.get(trade_id)
        if not t or ctx.author.id not in (t["a"], t["b"]):
            return await ctx.reply("Trade not found.", mention_author=False)
        key = "a_offer" if ctx.author.id == t["a"] else "b_offer"
        offer = t[key]
        # reset ready flags on change
        t["a_ready"] = False; t["b_ready"] = False
        if kind == "coins":
            if qty <= 0:
                return await ctx.reply("Qty must be > 0.", mention_author=False)
            user = db.get_user(ctx.author.id)
            if user.get("coins",0) < qty:
                return await ctx.reply("Not enough coins.", mention_author=False)
            offer["coins"] = qty
        elif kind == "item":
            if qty <= 0:
                return await ctx.reply("Qty must be > 0.", mention_author=False)
            inv = db.get_user(ctx.author.id).get("inventory",{})
            if inv.get(name,0) < qty:
                return await ctx.reply("You don't have enough of that item.", mention_author=False)
            offer["items"][name] = qty
        elif kind == "animal":
            if qty <= 0:
                return await ctx.reply("Qty must be > 0.", mention_author=False)
            animals = db.get_user(ctx.author.id).get("animals",{})
            if animals.get(name,0) < qty:
                return await ctx.reply("You don't have enough of that animal.", mention_author=False)
            offer["animals"][name] = qty
        else:
            return await ctx.reply("Kind must be 'coins', 'item', or 'animal'.", mention_author=False)
        trades[trade_id] = t
        db.trades_save(trades)
        await ctx.reply("Offer updated. Use `o!tready` when done.", mention_author=False)

    @commands.hybrid_command(description="Ready up a trade. Executes when both are ready.")
    async def tready(self, ctx: commands.Context, trade_id: str):
        trades = db.trades_all()
        t = trades.get(trade_id)
        if not t or ctx.author.id not in (t["a"], t["b"]):
            return await ctx.reply("Trade not found.", mention_author=False)
        if ctx.author.id == t["a"]:
            t["a_ready"] = True
        else:
            t["b_ready"] = True
        trades[trade_id] = t
        db.trades_save(trades)
        if t["a_ready"] and t["b_ready"]:
            # Validate and execute atomically (best-effort with JSON)
            # Check balances/inventory again
            for side in ("a","b"):
                uid = t[side]
                offer = t[f"{side}_offer"]
                if db.get_user(uid).get("coins",0) < offer["coins"]:
                    return await ctx.reply("Insufficient coins for one party.", mention_author=False)
                for name, q in offer["items"].items():
                    if db.get_user(uid).get("inventory",{}).get(name,0) < q:
                        return await ctx.reply("Insufficient items for one party.", mention_author=False)
                for name, q in offer["animals"].items():
                    if db.get_user(uid).get("animals",{}).get(name,0) < q:
                        return await ctx.reply("Insufficient animals for one party.", mention_author=False)
            # Execute transfer
            a, b = t["a"], t["b"]
            aof, bof = t["a_offer"], t["b_offer"]
            # coins
            db.add_coins(a, -aof["coins"]); db.add_coins(b, aof["coins"])
            db.add_coins(b, -bof["coins"]); db.add_coins(a, bof["coins"])
            # items
            for n,q in aof["items"].items():
                db.remove_item(a, n, q); db.add_item(b, n, q)
            for n,q in bof["items"].items():
                db.remove_item(b, n, q); db.add_item(a, n, q)
            # animals
            for n,q in aof["animals"].items():
                db.remove_animal(a, n, q); db.add_animal(b, n, q)
            for n,q in bof["animals"].items():
                db.remove_animal(b, n, q); db.add_animal(a, n, q)
            del trades[trade_id]
            db.trades_save(trades)
            return await ctx.reply("Trade executed successfully.", mention_author=False)
        else:
            await ctx.reply("You are marked ready. Waiting for the other party.", mention_author=False)

    @commands.hybrid_command(description="Cancel a trade you are part of.")
    async def tcanel(self, ctx: commands.Context, trade_id: str):
        # kept a misspelling guard; provide both tcanel and tcancel?
        return await ctx.invoke(self.tcancel, trade_id=trade_id)

    @commands.hybrid_command(description="Cancel a trade you are part of.")
    async def tcancel(self, ctx: commands.Context, trade_id: str):
        trades = db.trades_all()
        t = trades.get(trade_id)
        if not t or ctx.author.id not in (t["a"], t["b"]):
            return await ctx.reply("Trade not found.", mention_author=False)
        del trades[trade_id]
        db.trades_save(trades)
        await ctx.reply("Trade canceled.", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Trade(bot))
