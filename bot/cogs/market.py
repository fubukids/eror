
import time
import discord
from discord.ext import commands
from typing import Optional
from ..utils import db
from .helpers import money_fmt

class Market(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="List an item for sale on the market.")
    async def sell(self, ctx: commands.Context, item: str, qty: int, price: int):
        if qty <= 0 or price <= 0:
            return await ctx.reply("Invalid qty/price.", mention_author=False)
        if not db.remove_item(ctx.author.id, item, qty):
            return await ctx.reply("You don't have enough of that item.", mention_author=False)
        listings = db.market_listings()
        lid = f"{int(time.time())}-{ctx.author.id}-{len(listings)+1}"
        listings.append({"id": lid, "seller": ctx.author.id, "item": item, "qty": qty, "price": price})
        db.market_save(listings)
        await ctx.reply(f"Listed **{qty}x {item}** for {money_fmt(price)} each (ID `{lid}`).", mention_author=False)

    @commands.hybrid_command(description="Buy from market by listing ID.")
    async def buy(self, ctx: commands.Context, listing_id: str, qty: Optional[int] = None):
        listings = db.market_listings()
        for l in listings:
            if l["id"] == listing_id:
                buy_qty = qty or l["qty"]
                buy_qty = max(1, min(buy_qty, l["qty"]))
                total = buy_qty * l["price"]
                you = db.get_user(ctx.author.id)
                if you.get("coins", 0) < total:
                    return await ctx.reply("Not enough coins.", mention_author=False)
                db.add_coins(ctx.author.id, -total)
                db.add_item(ctx.author.id, l["item"], buy_qty)
                # pay seller
                db.add_coins(l["seller"], total)
                l["qty"] -= buy_qty
                if l["qty"] <= 0:
                    listings.remove(l)
                db.market_save(listings)
                return await ctx.reply(f"Purchased **{buy_qty}x {l['item']}** for {money_fmt(total)}.", mention_author=False)
        await ctx.reply("Listing not found.", mention_author=False)

    @commands.hybrid_command(description="Show market listings.")
    async def listings(self, ctx: commands.Context):
        listings = db.market_listings()
        if not listings:
            return await ctx.reply("No listings.", mention_author=False)
        lines = ["**Market Listings**"]
        for l in listings[:30]:
            lines.append(f"- `{l['id']}` | <@{l['seller']}> | {l['item']} x{l['qty']} @ {money_fmt(l['price'])}")
        await ctx.reply("\n".join(lines), mention_author=False)

    @commands.hybrid_command(description="Cancel your listing by ID.")
    async def cancel(self, ctx: commands.Context, listing_id: str):
        listings = db.market_listings()
        for l in list(listings):
            if l["id"] == listing_id and l["seller"] == ctx.author.id:
                db.add_item(ctx.author.id, l["item"], l["qty"])
                listings.remove(l)
                db.market_save(listings)
                return await ctx.reply("Listing canceled and items returned.", mention_author=False)
        await ctx.reply("Listing not found or not yours.", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Market(bot))
