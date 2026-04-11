import os
from dotenv import load_dotenv

load_dotenv()

TOKEN: str = os.environ["DISCORD_TOKEN"]
PREFIX: str = os.getenv("BOT_PREFIX", "!")
OWNER_IDS: list[int] = [
    int(x) for x in os.getenv("OWNER_IDS", "").split(",") if x.strip()
]

# Optional: restrict bot to a specific guild during development
DEV_GUILD_ID: int | None = (
    int(os.environ["DEV_GUILD_ID"]) if os.getenv("DEV_GUILD_ID") else None
)

COGS: list[str] = [
    "bot.cogs.general",
    "bot.cogs.moderation",
    "bot.cogs.fun",
]

LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
