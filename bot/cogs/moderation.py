"""Moderation commands for server management."""

from datetime import timedelta

import discord
from discord.ext import commands

from bot.config import ERROR_COLOR, SUCCESS_COLOR


class Moderation(commands.Cog):
    """Server moderation tools."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command()
    @commands.has_permissions(kick_members=True)
    @commands.bot_has_permissions(kick_members=True)
    async def kick(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        member: discord.Member,
        *,
        reason: str = "No reason provided",
    ) -> None:
        """Kick a member from the server."""
        if member.top_role >= ctx.author.top_role:  # type: ignore[union-attr]
            await ctx.send(embed=discord.Embed(
                description="You cannot kick someone with an equal or higher role.",
                color=ERROR_COLOR,
            ))
            return

        await member.kick(reason=f"{ctx.author}: {reason}")
        await ctx.send(embed=discord.Embed(
            description=f"**{member}** has been kicked.\nReason: {reason}",
            color=SUCCESS_COLOR,
        ))

    @commands.command()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def ban(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        member: discord.Member,
        *,
        reason: str = "No reason provided",
    ) -> None:
        """Ban a member from the server."""
        if member.top_role >= ctx.author.top_role:  # type: ignore[union-attr]
            await ctx.send(embed=discord.Embed(
                description="You cannot ban someone with an equal or higher role.",
                color=ERROR_COLOR,
            ))
            return

        await member.ban(reason=f"{ctx.author}: {reason}", delete_message_days=0)
        await ctx.send(embed=discord.Embed(
            description=f"**{member}** has been banned.\nReason: {reason}",
            color=SUCCESS_COLOR,
        ))

    @commands.command()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def unban(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        user_id: int,
    ) -> None:
        """Unban a user by their ID."""
        user = await self.bot.fetch_user(user_id)
        assert ctx.guild is not None
        await ctx.guild.unban(user)
        await ctx.send(embed=discord.Embed(
            description=f"**{user}** has been unbanned.",
            color=SUCCESS_COLOR,
        ))

    @commands.command()
    @commands.has_permissions(moderate_members=True)
    @commands.bot_has_permissions(moderate_members=True)
    async def mute(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        member: discord.Member,
        minutes: int = 10,
        *,
        reason: str = "No reason provided",
    ) -> None:
        """Timeout a member for a given number of minutes (default 10)."""
        if minutes < 1 or minutes > 40320:  # max 28 days
            await ctx.send(embed=discord.Embed(
                description="Duration must be between 1 and 40320 minutes (28 days).",
                color=ERROR_COLOR,
            ))
            return

        await member.timeout(timedelta(minutes=minutes), reason=f"{ctx.author}: {reason}")
        await ctx.send(embed=discord.Embed(
            description=f"**{member}** has been muted for {minutes} minute(s).\nReason: {reason}",
            color=SUCCESS_COLOR,
        ))

    @commands.command()
    @commands.has_permissions(moderate_members=True)
    @commands.bot_has_permissions(moderate_members=True)
    async def unmute(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        member: discord.Member,
    ) -> None:
        """Remove a timeout from a member."""
        await member.timeout(None)
        await ctx.send(embed=discord.Embed(
            description=f"**{member}** has been unmuted.",
            color=SUCCESS_COLOR,
        ))

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    @commands.bot_has_permissions(manage_messages=True)
    async def purge(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        amount: int = 10,
    ) -> None:
        """Delete a number of messages from the channel (default 10, max 100)."""
        amount = min(max(1, amount), 100)
        assert isinstance(ctx.channel, discord.TextChannel)
        deleted = await ctx.channel.purge(limit=amount + 1)  # +1 for the command message
        msg = await ctx.send(embed=discord.Embed(
            description=f"Deleted **{len(deleted) - 1}** message(s).",
            color=SUCCESS_COLOR,
        ))
        await msg.delete(delay=3)

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    @commands.bot_has_permissions(manage_channels=True)
    async def slowmode(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        seconds: int = 0,
    ) -> None:
        """Set slowmode for the current channel (0 to disable)."""
        seconds = min(max(0, seconds), 21600)
        assert isinstance(ctx.channel, discord.TextChannel)
        await ctx.channel.edit(slowmode_delay=seconds)
        if seconds == 0:
            desc = "Slowmode has been disabled."
        else:
            desc = f"Slowmode set to **{seconds}** second(s)."
        await ctx.send(embed=discord.Embed(description=desc, color=SUCCESS_COLOR))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
