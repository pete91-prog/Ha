import discord
from discord.ext import commands


def is_moderator():
    """Passes if the invoker has Manage Messages or higher, or is the guild owner."""

    async def predicate(ctx: commands.Context) -> bool:
        if ctx.guild is None:
            raise commands.NoPrivateMessage()
        member: discord.Member = ctx.author  # type: ignore[assignment]
        return (
            member.guild_permissions.manage_messages
            or member.guild_permissions.administrator
            or ctx.guild.owner_id == member.id
        )

    return commands.check(predicate)
