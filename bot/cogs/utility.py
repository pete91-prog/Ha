"""Utility and information commands."""

from __future__ import annotations

from datetime import datetime, timezone

import discord
from discord.ext import commands

from bot.config import EMBED_COLOR


class Utility(commands.Cog):
    """Useful utility commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(aliases=["ui"])
    async def userinfo(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        member: discord.Member | None = None,
    ) -> None:
        """Show information about a user."""
        member = member or ctx.author  # type: ignore[assignment]
        assert isinstance(member, discord.Member)

        roles = [r.mention for r in reversed(member.roles) if r.name != "@everyone"]
        embed = discord.Embed(color=member.color if member.color.value else EMBED_COLOR)
        embed.set_author(name=str(member), icon_url=member.display_avatar.url)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="ID", value=member.id, inline=True)
        embed.add_field(name="Nickname", value=member.nick or "None", inline=True)
        embed.add_field(
            name="Account Created",
            value=discord.utils.format_dt(member.created_at, "R"),
            inline=True,
        )
        embed.add_field(
            name="Joined Server",
            value=discord.utils.format_dt(member.joined_at, "R") if member.joined_at else "Unknown",
            inline=True,
        )
        embed.add_field(
            name=f"Roles ({len(roles)})",
            value=" ".join(roles[:20]) if roles else "None",
            inline=False,
        )
        await ctx.send(embed=embed)

    @commands.command(aliases=["si"])
    async def serverinfo(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
    ) -> None:
        """Show information about the current server."""
        guild = ctx.guild
        assert guild is not None

        text_channels = len(guild.text_channels)
        voice_channels = len(guild.voice_channels)
        categories = len(guild.categories)

        embed = discord.Embed(title=guild.name, color=EMBED_COLOR)
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        embed.add_field(name="Owner", value=guild.owner, inline=True)
        embed.add_field(name="Members", value=guild.member_count, inline=True)
        embed.add_field(name="Roles", value=len(guild.roles), inline=True)
        embed.add_field(
            name="Channels",
            value=f"{text_channels} text / {voice_channels} voice / {categories} categories",
            inline=False,
        )
        embed.add_field(name="Boosts", value=guild.premium_subscription_count, inline=True)
        embed.add_field(name="Boost Level", value=guild.premium_tier, inline=True)
        embed.add_field(
            name="Created",
            value=discord.utils.format_dt(guild.created_at, "R"),
            inline=True,
        )
        embed.set_footer(text=f"ID: {guild.id}")
        await ctx.send(embed=embed)

    @commands.command(aliases=["av"])
    async def avatar(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        member: discord.Member | None = None,
    ) -> None:
        """Show a user's avatar in full size."""
        member = member or ctx.author  # type: ignore[assignment]
        assert isinstance(member, discord.Member)

        embed = discord.Embed(title=f"{member}'s Avatar", color=EMBED_COLOR)
        embed.set_image(url=member.display_avatar.with_size(1024).url)
        await ctx.send(embed=embed)

    @commands.command()
    async def poll(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        *,
        question: str,
    ) -> None:
        """Create a simple yes/no poll."""
        embed = discord.Embed(
            title="Poll",
            description=question,
            color=EMBED_COLOR,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text=f"Asked by {ctx.author}", icon_url=ctx.author.display_avatar.url)
        msg = await ctx.send(embed=embed)
        await msg.add_reaction("\u2705")  # check mark
        await msg.add_reaction("\u274c")  # cross mark

    @commands.command()
    async def ping(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
    ) -> None:
        """Check the bot's latency."""
        latency_ms = round(self.bot.latency * 1000)
        await ctx.send(embed=discord.Embed(
            description=f"Pong! **{latency_ms}ms**",
            color=EMBED_COLOR,
        ))

    @commands.command()
    async def invite(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
    ) -> None:
        """Get the bot's invite link."""
        assert self.bot.user is not None
        perms = discord.Permissions(
            kick_members=True,
            ban_members=True,
            manage_channels=True,
            manage_messages=True,
            moderate_members=True,
            read_messages=True,
            send_messages=True,
            embed_links=True,
            attach_files=True,
            read_message_history=True,
            add_reactions=True,
        )
        url = discord.utils.oauth_url(self.bot.user.id, permissions=perms)
        embed = discord.Embed(
            description=f"[Click here to invite me to your server!]({url})",
            color=EMBED_COLOR,
        )
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Utility(bot))
