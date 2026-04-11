import os

from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
BOT_PREFIX: str = os.getenv("BOT_PREFIX", "!")

EMBED_COLOR = 0x5865F2  # Discord blurple
ERROR_COLOR = 0xED4245
SUCCESS_COLOR = 0x57F287
WARNING_COLOR = 0xFEE75C
