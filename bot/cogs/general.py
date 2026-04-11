import time
import platform
from datetime import datetime, timezone

import discord
from discord.ext import commands

from bot.utils import embeds
from bot.utils.logger import setup_logger

logger = setup_logger(__name__)


class General(commands.Cog, name="General"):
    """General-purpose utility commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._start_time = time.monotonic()

    # ------------------------------------------------------------------
    # help
    # ------------------------------------------------------------------
    @commands.command(name="help")
    async def help_command(self, ctx: commands.Context, *, cog_name: str = "") -> None:
        """Show this help message, or detailed help for a specific cog."""
        if cog_name:
            cog = self.bot.get_cog(cog_name.title())
            if cog is None:
                await ctx.send(embed=embeds.error(f"No cog named **{cog_name}** found."))
                return
            embed = embeds.info(
                title=f"{cog.qualified_name} — commands",
                description=cog.description or "No description.",
            )
            for cmd in cog.get_commands():
                embed.add_field(
                    name=f"`{ctx.prefix}{cmd.name} {cmd.signature}`",
                    value=cmd.help or "No description.",
                    inline=False,
                )
            await ctx.send(embed=embed)
            return

        embed = embeds.info(title="Bot Commands", description=f"Prefix: `{ctx.prefix}`")
        for cog in self.bot.cogs.values():
            visible = [c for c in cog.get_commands() if not c.hidden]
            if visible:
                embed.add_field(
                    name=cog.qualified_name,
                    value=", ".join(f"`{c.name}`" for c in visible),
                    inline=False,
                )
        embed.set_footer(text=f"Use {ctx.prefix}help <category> for more details.")
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # ping
    # ------------------------------------------------------------------
    @commands.command(name="ping")
    async def ping(self, ctx: commands.Context) -> None:
        """Check the bot's latency."""
        ws_latency = round(self.bot.latency * 1000)

        start = time.perf_counter()
        msg = await ctx.send("Measuring…")
        end = time.perf_counter()
        api_latency = round((end - start) * 1000)

        embed = embeds.ok(
            title="🏓 Pong!",
            description=(
                f"**Websocket:** {ws_latency} ms\n"
                f"**API round-trip:** {api_latency} ms"
            ),
        )
        await msg.edit(content=None, embed=embed)

    # ------------------------------------------------------------------
    # uptime
    # ------------------------------------------------------------------
    @commands.command(name="uptime")
    async def uptime(self, ctx: commands.Context) -> None:
        """Show how long the bot has been running."""
        elapsed = int(time.monotonic() - self._start_time)
        hours, rem = divmod(elapsed, 3600)
        minutes, seconds = divmod(rem, 60)
        await ctx.send(
            embed=embeds.info(
                title="⏱ Uptime",
                description=f"{hours}h {minutes}m {seconds}s",
            )
        )

    # ------------------------------------------------------------------
    # info
    # ------------------------------------------------------------------
    @commands.command(name="info")
    async def bot_info(self, ctx: commands.Context) -> None:
        """Display information about the bot."""
        embed = embeds.info(title="Bot Info")
        embed.add_field(name="Library", value=f"discord.py {discord.__version__}", inline=True)
        embed.add_field(name="Python", value=platform.python_version(), inline=True)
        embed.add_field(name="Guilds", value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(name="Prefix", value=f"`{ctx.prefix}`", inline=True)
        if self.bot.user:
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # serverinfo
    # ------------------------------------------------------------------
    @commands.command(name="serverinfo")
    @commands.guild_only()
    async def serverinfo(self, ctx: commands.Context) -> None:
        """Display information about this server."""
        guild = ctx.guild
        embed = embeds.info(title=guild.name)  # type: ignore[union-attr]
        embed.add_field(name="Owner", value=str(guild.owner), inline=True)  # type: ignore[union-attr]
        embed.add_field(name="Members", value=str(guild.member_count), inline=True)  # type: ignore[union-attr]
        embed.add_field(name="Channels", value=str(len(guild.channels)), inline=True)  # type: ignore[union-attr]
        embed.add_field(name="Roles", value=str(len(guild.roles)), inline=True)  # type: ignore[union-attr]
        embed.add_field(
            name="Created",
            value=discord.utils.format_dt(guild.created_at, style="D"),  # type: ignore[union-attr]
            inline=True,
        )
        embed.add_field(name="Boost level", value=str(guild.premium_tier), inline=True)  # type: ignore[union-attr]
        if guild.icon:  # type: ignore[union-attr]
            embed.set_thumbnail(url=guild.icon.url)  # type: ignore[union-attr]
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # userinfo
    # ------------------------------------------------------------------
    @commands.command(name="userinfo", aliases=["whois"])
    @commands.guild_only()
    async def userinfo(
        self, ctx: commands.Context, member: discord.Member | None = None
    ) -> None:
        """Display information about a member (defaults to yourself)."""
        member = member or ctx.author  # type: ignore[assignment]
        roles = [r.mention for r in reversed(member.roles) if r.name != "@everyone"]
        embed = embeds.info(title=str(member))
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="ID", value=str(member.id), inline=True)
        embed.add_field(name="Joined server", value=discord.utils.format_dt(member.joined_at, style="D"), inline=True)  # type: ignore[arg-type]
        embed.add_field(name="Account created", value=discord.utils.format_dt(member.created_at, style="D"), inline=True)
        embed.add_field(
            name=f"Roles ({len(roles)})",
            value=" ".join(roles[:10]) + (" …" if len(roles) > 10 else "") if roles else "None",
            inline=False,
        )
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # avatar
    # ------------------------------------------------------------------
    @commands.command(name="avatar", aliases=["av"])
    async def avatar(
        self, ctx: commands.Context, member: discord.Member | None = None
    ) -> None:
        """Show a member's full-size avatar."""
        member = member or ctx.author  # type: ignore[assignment]
        embed = embeds.info(title=f"{member.display_name}'s avatar")
        embed.set_image(url=member.display_avatar.url)
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(General(bot))
