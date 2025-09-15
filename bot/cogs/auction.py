
import time, uuid
import discord
from discord.ext import commands
from ..utils import db
from .helpers import money_fmt

def _cleanup_expired():
    auctions = db.auctions_all()
    changed = False
    now = int(time.time())
    for aid, a in list(auctions.items()):
        if a.get("ends_at", 0) and now >= a["ends_at"] and not a.get("resolved", False):
            a["resolved"] = True
            auctions[aid] = a
            changed = True
    if changed:
        db.auctions_save(auctions)

class Auction(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Create a timed auction for an item.")
    async def auction_create(self, ctx: commands.Context, item: str, qty: int, start_price: int, minutes: int = 30):
        if qty <= 0 or start_price <= 0 or minutes <= 0:
            return await ctx.reply("Invalid parameters.", mention_author=False)
        if not db.remove_item(ctx.author.id, item, qty):
            return await ctx.reply("You don't have enough of that item.", mention_author=False)
        auctions = db.auctions_all()
        aid = str(uuid.uuid4())[:8]
        auctions[aid] = {
            "seller": ctx.author.id,
            "item": item,
            "qty": qty,
            "start": start_price,
            "top_bid": 0,
            "top_bidder": None,
            "ends_at": int(time.time()) + minutes*60,
            "resolved": False
        }
        db.auctions_save(auctions)
        await ctx.reply(f"Auction `{aid}` created for **{qty}x {item}** starting at {money_fmt(start_price)}; ends in {minutes}m.", mention_author=False)

    @commands.hybrid_command(description="Bid on an auction by ID.")
    async def auction_bid(self, ctx: commands.Context, auction_id: str, amount: int):
        _cleanup_expired()
        auctions = db.auctions_all()
        a = auctions.get(auction_id)
        if not a or a.get("resolved"):
            return await ctx.reply("Auction not found or already resolved.", mention_author=False)
        if ctx.author.id == a["seller"]:
            return await ctx.reply("You can't bid on your own auction.", mention_author=False)
        min_bid = max(a["start"], a["top_bid"] + 1)
        if amount < min_bid:
            return await ctx.reply(f"Minimum bid is {money_fmt(min_bid)}.", mention_author=False)
        if db.get_user(ctx.author.id).get("coins",0) < amount:
            return await ctx.reply("Not enough coins.", mention_author=False)
        a["top_bid"] = amount
        a["top_bidder"] = ctx.author.id
        auctions[auction_id] = a
        db.auctions_save(auctions)
        await ctx.reply(f"Top bid updated to {money_fmt(amount)} by {ctx.author.mention}.", mention_author=False)

    @commands.hybrid_command(description="List active auctions.")
    async def auction_list(self, ctx: commands.Context):
        _cleanup_expired()
        auctions = db.auctions_all()
        lines = ["**Active Auctions**"]
        now = int(time.time())
        found = False
        for aid, a in auctions.items():
            if a.get("resolved"):
                continue
            found = True
            rem = max(0, a["ends_at"] - now)
            lines.append(f"- `{aid}` | {a['item']} x{a['qty']} | top {money_fmt(a['top_bid'])} | ends in {rem//60}m {rem%60}s | seller <@{a['seller']}>")
        if not found:
            return await ctx.reply("No active auctions.", mention_author=False)
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Resolve/claim a finished auction.")
    async def auction_claim(self, ctx: commands.Context, auction_id: str):
        auctions = db.auctions_all()
        a = auctions.get(auction_id)
        if not a:
            return await ctx.reply("Auction not found.", mention_author=False)
        if not a.get("resolved") and int(time.time()) < a["ends_at"]:
            return await ctx.reply("Auction still running.", mention_author=False)
        if a.get("resolved") and a.get("claimed"):
            return await ctx.reply("Already claimed.", mention_author=False)
        # resolve outcome
        a["resolved"] = True
        if a["top_bidder"]:
            # transfer coins and item
            if db.get_user(a["top_bidder"]).get("coins",0) < a["top_bid"]:
                # fallback: cancel, refund item to seller
                db.add_item(a["seller"], a["item"], a["qty"])
                msg = "Top bidder lacked coins; auction canceled, item returned to seller."
            else:
                db.add_coins(a["top_bidder"], -a["top_bid"])
                db.add_coins(a["seller"], a["top_bid"])
                db.add_item(a["top_bidder"], a["item"], a["qty"])
                msg = f"Sold to <@{a['top_bidder']}> for {money_fmt(a['top_bid'])}."
        else:
            # no bids: return item
            db.add_item(a["seller"], a["item"], a["qty"])
            msg = "No bids. Item returned to seller."
        a["claimed"] = True
        auctions[auction_id] = a
        db.auctions_save(auctions)
        await ctx.reply(f"Auction `{auction_id}` resolved: {msg}", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Auction(bot))
