
import discord
from discord.ext import commands

class Admin(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(description="Sync slash commands to this guild.")
    @commands.is_owner()
    async def sync(self, ctx: commands.Context):
        await self.bot.tree.sync(guild=ctx.guild and discord.Object(id=ctx.guild.id))
        await ctx.reply("Slash commands synced for this guild!", mention_author=False)

    @commands.command(name="reload", help="Reload a cog (owner only).")
    @commands.is_owner()
    async def reload_cog(self, ctx: commands.Context, cog: str):
        try:
            await self.bot.reload_extension(f"cogs.{cog}")
            await ctx.reply(f"Reloaded `cogs.{cog}`", mention_author=False)
        except Exception as e:
            await ctx.reply(f"Reload failed: {e}", mention_author=False)

async def setup(bot: commands.Bot):
    await bot.add_cog(Admin(bot))
