
import os
import asyncio
import discord
from discord.ext import commands

INTENTS = discord.Intents.default()
INTENTS.message_content = True
INTENTS.members = True
INTENTS.guilds = True

PREFIX = "o!"
bot = commands.Bot(command_prefix=PREFIX, intents=INTENTS, help_command=commands.DefaultHelpCommand())

INITIAL_EXTS = [
    "cogs.admin",
    "cogs.economy",
    "cogs.animals",
    "cogs.fun",
    "cogs.market",
    "cogs.trade",
    "cogs.crafting",
    "cogs.quests",
    "cogs.breeding",
    "cogs.tuning",
    "cogs.auction",
    "cogs.leaderboard",
    "cogs.pets",
    "cogs.dungeon",
    "cogs.gacha",
    "cogs.guilds",
]

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    try:
        # Load cogs
        for ext in INITIAL_EXTS:
            if ext not in bot.extensions:
                await bot.load_extension(ext)
        print("Cogs loaded.")
    except Exception as e:
        print("Error loading extensions:", e)

    # Sync app commands globally (first run may take time). For faster iteration, use /sync in-guild.
    try:
        await bot.tree.sync()
        print("Global slash commands synced.")
    except Exception as e:
        print("Slash sync error:", e)

# Basic ping
@bot.hybrid_command(description="Ping the bot.")
async def ping(ctx: commands.Context):
    await ctx.reply(f"Pong! {round(bot.latency*1000)}ms", mention_author=False)

def read_token():
    token_path = os.path.join(os.path.dirname(__file__), "token.txt")
    token = None
    if os.path.exists(token_path):
        with open(token_path, "r") as f:
            token = f.readline().strip()
    return token or os.getenv("DISCORD_TOKEN")

def main():
    token = read_token()
    if not token:
        raise RuntimeError("No token found. Put it in bot/token.txt or DISCORD_TOKEN env var.")
    bot.run(token)

if __name__ == "__main__":
    main()
