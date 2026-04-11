"""Discord bot entry point."""

import asyncio
import logging
import sys
from pathlib import Path

import discord
from discord.ext import commands

from bot.config import BOT_PREFIX, DISCORD_TOKEN

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("bot")

COGS_DIR = Path(__file__).parent / "cogs"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True


class Bot(commands.Bot):
    def __init__(self) -> None:
        super().__init__(
            command_prefix=commands.when_mentioned_or(BOT_PREFIX),
            intents=intents,
            help_command=commands.DefaultHelpCommand(no_category="General"),
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"{BOT_PREFIX}help",
            ),
        )

    async def setup_hook(self) -> None:
        for cog_file in sorted(COGS_DIR.glob("*.py")):
            if cog_file.name.startswith("_"):
                continue
            cog_path = f"bot.cogs.{cog_file.stem}"
            try:
                await self.load_extension(cog_path)
                log.info("Loaded cog: %s", cog_file.stem)
            except Exception:
                log.exception("Failed to load cog: %s", cog_file.stem)

    async def on_ready(self) -> None:
        assert self.user is not None
        log.info("Logged in as %s (ID: %s)", self.user, self.user.id)
        log.info("Connected to %d guild(s)", len(self.guilds))

    async def on_command_error(
        self, ctx: commands.Context, error: commands.CommandError  # type: ignore[type-arg]
    ) -> None:
        if isinstance(error, commands.CommandNotFound):
            return

        if isinstance(error, commands.MissingPermissions):
            await ctx.send(
                embed=discord.Embed(
                    description="You don't have permission to use this command.",
                    color=0xED4245,
                )
            )
            return

        if isinstance(error, commands.BotMissingPermissions):
            await ctx.send(
                embed=discord.Embed(
                    description="I don't have the required permissions for that.",
                    color=0xED4245,
                )
            )
            return

        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                embed=discord.Embed(
                    description=f"Missing argument: **{error.param.name}**\n"
                    f"Usage: `{ctx.prefix}{ctx.command} {ctx.command.signature}`",  # type: ignore[union-attr]
                    color=0xFEE75C,
                )
            )
            return

        if isinstance(error, commands.BadArgument):
            await ctx.send(
                embed=discord.Embed(
                    description=f"Bad argument: {error}",
                    color=0xFEE75C,
                )
            )
            return

        log.exception("Unhandled command error in %s", ctx.command, exc_info=error)


async def main() -> None:
    if not DISCORD_TOKEN:
        log.error("DISCORD_TOKEN is not set. Create a .env file (see .env.example).")
        sys.exit(1)

    bot = Bot()
    async with bot:
        await bot.start(DISCORD_TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
