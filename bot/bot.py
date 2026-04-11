import discord
from discord.ext import commands

from bot import config
from bot.utils.logger import setup_logger

logger = setup_logger(__name__, config.LOG_LEVEL)


class DiscordBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix=config.PREFIX,
            intents=intents,
            owner_ids=set(config.OWNER_IDS) if config.OWNER_IDS else None,
            help_command=None,
        )

    async def setup_hook(self) -> None:
        for cog in config.COGS:
            try:
                await self.load_extension(cog)
                logger.info("Loaded cog: %s", cog)
            except Exception as exc:
                logger.error("Failed to load cog %s: %s", cog, exc)

        if config.DEV_GUILD_ID:
            guild = discord.Object(id=config.DEV_GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            logger.info("Synced slash commands to dev guild %d", config.DEV_GUILD_ID)
        else:
            await self.tree.sync()
            logger.info("Synced slash commands globally")

    async def on_ready(self) -> None:
        logger.info("Logged in as %s (ID: %d)", self.user, self.user.id)  # type: ignore[union-attr]
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"{config.PREFIX}help",
            )
        )

    async def on_command_error(
        self, ctx: commands.Context, error: commands.CommandError
    ) -> None:
        from bot.utils import embeds

        if isinstance(error, commands.CommandNotFound):
            return
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                embed=embeds.error(
                    f"Missing argument: `{error.param.name}`\n"
                    f"Usage: `{ctx.prefix}{ctx.command} {ctx.command.signature}`"  # type: ignore[union-attr]
                )
            )
        elif isinstance(error, commands.BadArgument):
            await ctx.send(embed=embeds.error(str(error)))
        elif isinstance(error, commands.CheckFailure):
            await ctx.send(
                embed=embeds.error("You don't have permission to use that command.")
            )
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.send(
                embed=embeds.warn(
                    f"You're on cooldown. Try again in **{error.retry_after:.1f}s**."
                )
            )
        elif isinstance(error, commands.NoPrivateMessage):
            await ctx.send(
                embed=embeds.error("This command can only be used in a server.")
            )
        else:
            logger.exception("Unhandled command error in %s:", ctx.command, exc_info=error)
            await ctx.send(
                embed=embeds.error("An unexpected error occurred. Please try again later.")
            )
