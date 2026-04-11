import discord
from datetime import datetime, timezone


COLOUR_OK = discord.Colour.green()
COLOUR_ERR = discord.Colour.red()
COLOUR_INFO = discord.Colour.blurple()
COLOUR_WARN = discord.Colour.orange()


def ok(description: str, title: str = "") -> discord.Embed:
    return discord.Embed(
        title=title,
        description=description,
        colour=COLOUR_OK,
        timestamp=datetime.now(timezone.utc),
    )


def error(description: str, title: str = "Error") -> discord.Embed:
    return discord.Embed(
        title=title,
        description=description,
        colour=COLOUR_ERR,
        timestamp=datetime.now(timezone.utc),
    )


def info(description: str, title: str = "") -> discord.Embed:
    return discord.Embed(
        title=title,
        description=description,
        colour=COLOUR_INFO,
        timestamp=datetime.now(timezone.utc),
    )


def warn(description: str, title: str = "Warning") -> discord.Embed:
    return discord.Embed(
        title=title,
        description=description,
        colour=COLOUR_WARN,
        timestamp=datetime.now(timezone.utc),
    )
