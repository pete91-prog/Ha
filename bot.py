"""Discord bot entry point."""

import asyncio
import logging
import os
import sys

import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
PREFIX = os.getenv("BOT_PREFIX", "!")

if not TOKEN:
    sys.exit(
        "DISCORD_TOKEN is not set. "
        "Copy .env.example to .env and add your bot token."
    )

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("bot")

INITIAL_EXTENSIONS = [
    "cogs.moderation",
    "cogs.utility",
    "cogs.fun",
]

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)


@bot.event
async def on_ready():
    log.info("Logged in as %s (ID: %s)", bot.user, bot.user.id)
    log.info("Connected to %d guild(s)", len(bot.guilds))
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name=f"{PREFIX}help",
        )
    )


@bot.event
async def on_command_error(ctx: commands.Context, error: commands.CommandError):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("You don't have permission to use that command.")
        return
    if isinstance(error, commands.BotMissingPermissions):
        await ctx.send("I don't have the required permissions for that.")
        return
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"Missing argument: **{error.param.name}**")
        return
    if isinstance(error, commands.BadArgument):
        await ctx.send(f"Bad argument: {error}")
        return
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(
            f"Slow down! Try again in **{error.retry_after:.1f}s**."
        )
        return
    log.exception("Unhandled command error in %s", ctx.command, exc_info=error)
    await ctx.send("Something went wrong. The error has been logged.")


async def main():
    async with bot:
        for ext in INITIAL_EXTENSIONS:
            try:
                await bot.load_extension(ext)
                log.info("Loaded extension: %s", ext)
            except Exception:
                log.exception("Failed to load extension: %s", ext)
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
