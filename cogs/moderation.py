"""Moderation commands for server management."""

import datetime

import discord
from discord.ext import commands


class Moderation(commands.Cog):
    """Kick, ban, mute, unmute, and purge messages."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ------------------------------------------------------------------
    # Kick
    # ------------------------------------------------------------------
    @commands.command()
    @commands.has_permissions(kick_members=True)
    @commands.bot_has_permissions(kick_members=True)
    async def kick(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str = "No reason provided",
    ):
        """Kick a member from the server."""
        if member.top_role >= ctx.author.top_role:
            await ctx.send("You can't kick someone with a role equal to or higher than yours.")
            return
        await member.kick(reason=f"{ctx.author}: {reason}")
        embed = discord.Embed(
            title="Member Kicked",
            description=f"**{member}** has been kicked.",
            color=discord.Color.orange(),
        )
        embed.add_field(name="Reason", value=reason)
        embed.set_footer(text=f"By {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Ban
    # ------------------------------------------------------------------
    @commands.command()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def ban(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str = "No reason provided",
    ):
        """Ban a member from the server."""
        if member.top_role >= ctx.author.top_role:
            await ctx.send("You can't ban someone with a role equal to or higher than yours.")
            return
        await member.ban(reason=f"{ctx.author}: {reason}", delete_message_days=1)
        embed = discord.Embed(
            title="Member Banned",
            description=f"**{member}** has been banned.",
            color=discord.Color.red(),
        )
        embed.add_field(name="Reason", value=reason)
        embed.set_footer(text=f"By {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Unban
    # ------------------------------------------------------------------
    @commands.command()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def unban(self, ctx: commands.Context, *, user_tag: str):
        """Unban a user by their Name#Discriminator or ID."""
        banned_users = [entry async for entry in ctx.guild.bans()]

        target = None
        if user_tag.isdigit():
            target = discord.utils.get(banned_users, user__id=int(user_tag))
        else:
            parts = user_tag.split("#")
            if len(parts) == 2:
                target = discord.utils.get(
                    banned_users, user__name=parts[0], user__discriminator=parts[1]
                )
            else:
                target = discord.utils.get(banned_users, user__name=user_tag)

        if target is None:
            await ctx.send("User not found in the ban list.")
            return

        await ctx.guild.unban(target.user)
        await ctx.send(f"**{target.user}** has been unbanned.")

    # ------------------------------------------------------------------
    # Timeout / Mute (uses Discord's timeout feature)
    # ------------------------------------------------------------------
    @commands.command()
    @commands.has_permissions(moderate_members=True)
    @commands.bot_has_permissions(moderate_members=True)
    async def mute(
        self,
        ctx: commands.Context,
        member: discord.Member,
        duration: int = 10,
        *,
        reason: str = "No reason provided",
    ):
        """Timeout a member for <duration> minutes (default 10)."""
        if member.top_role >= ctx.author.top_role:
            await ctx.send("You can't mute someone with a role equal to or higher than yours.")
            return
        delta = datetime.timedelta(minutes=duration)
        await member.timeout(delta, reason=f"{ctx.author}: {reason}")
        embed = discord.Embed(
            title="Member Muted",
            description=f"**{member}** has been timed out for **{duration}** minute(s).",
            color=discord.Color.greyple(),
        )
        embed.add_field(name="Reason", value=reason)
        embed.set_footer(text=f"By {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Unmute
    # ------------------------------------------------------------------
    @commands.command()
    @commands.has_permissions(moderate_members=True)
    @commands.bot_has_permissions(moderate_members=True)
    async def unmute(self, ctx: commands.Context, member: discord.Member):
        """Remove a timeout from a member."""
        await member.timeout(None)
        await ctx.send(f"**{member}** has been unmuted.")

    # ------------------------------------------------------------------
    # Purge
    # ------------------------------------------------------------------
    @commands.command()
    @commands.has_permissions(manage_messages=True)
    @commands.bot_has_permissions(manage_messages=True)
    async def purge(self, ctx: commands.Context, amount: int = 10):
        """Delete the last <amount> messages (default 10, max 100)."""
        amount = max(1, min(amount, 100))
        deleted = await ctx.channel.purge(limit=amount + 1)  # +1 for the command itself
        msg = await ctx.send(f"Deleted **{len(deleted) - 1}** message(s).")
        await msg.delete(delay=3)


async def setup(bot: commands.Bot):
    await bot.add_cog(Moderation(bot))
