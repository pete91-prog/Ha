import asyncio
from bot.bot import DiscordBot
from bot import config
from bot.utils.logger import setup_logger

logger = setup_logger("main", config.LOG_LEVEL)


async def main() -> None:
    bot = DiscordBot()
    async with bot:
        await bot.start(config.TOKEN)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user.")
