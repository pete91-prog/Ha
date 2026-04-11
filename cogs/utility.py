"""Utility commands for information and tools."""

import datetime
import platform

import discord
from discord.ext import commands


class Utility(commands.Cog):
    """Informational and helper commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ------------------------------------------------------------------
    # Ping
    # ------------------------------------------------------------------
    @commands.command()
    async def ping(self, ctx: commands.Context):
        """Check the bot's latency."""
        latency_ms = round(self.bot.latency * 1000)
        embed = discord.Embed(
            title="Pong!",
            description=f"Latency: **{latency_ms} ms**",
            color=discord.Color.green(),
        )
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # User Info
    # ------------------------------------------------------------------
    @commands.command(aliases=["whois"])
    async def userinfo(
        self, ctx: commands.Context, member: discord.Member = None
    ):
        """Show information about a member (defaults to yourself)."""
        member = member or ctx.author
        roles = [r.mention for r in member.roles if r != ctx.guild.default_role]

        embed = discord.Embed(
            title=str(member),
            color=member.color if member.color != discord.Color.default() else discord.Color.blurple(),
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="ID", value=member.id, inline=True)
        embed.add_field(name="Nickname", value=member.nick or "None", inline=True)
        embed.add_field(
            name="Account Created",
            value=discord.utils.format_dt(member.created_at, style="R"),
            inline=True,
        )
        embed.add_field(
            name="Joined Server",
            value=discord.utils.format_dt(member.joined_at, style="R"),
            inline=True,
        )
        embed.add_field(
            name=f"Roles [{len(roles)}]",
            value=" ".join(roles) if roles else "None",
            inline=False,
        )
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Server Info
    # ------------------------------------------------------------------
    @commands.command(aliases=["guild"])
    async def serverinfo(self, ctx: commands.Context):
        """Show information about the current server."""
        guild = ctx.guild
        embed = discord.Embed(title=guild.name, color=discord.Color.blurple())
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        embed.add_field(name="Owner", value=guild.owner, inline=True)
        embed.add_field(name="Members", value=guild.member_count, inline=True)
        embed.add_field(name="Roles", value=len(guild.roles), inline=True)
        embed.add_field(name="Text Channels", value=len(guild.text_channels), inline=True)
        embed.add_field(name="Voice Channels", value=len(guild.voice_channels), inline=True)
        embed.add_field(name="Boosts", value=guild.premium_subscription_count, inline=True)
        embed.add_field(
            name="Created",
            value=discord.utils.format_dt(guild.created_at, style="R"),
            inline=True,
        )
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Avatar
    # ------------------------------------------------------------------
    @commands.command(aliases=["av"])
    async def avatar(self, ctx: commands.Context, member: discord.Member = None):
        """Display a member's avatar in full size."""
        member = member or ctx.author
        embed = discord.Embed(
            title=f"{member}'s Avatar",
            color=member.color if member.color != discord.Color.default() else discord.Color.blurple(),
        )
        embed.set_image(url=member.display_avatar.with_size(1024).url)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Poll
    # ------------------------------------------------------------------
    @commands.command()
    async def poll(self, ctx: commands.Context, question: str, *options: str):
        """Create a quick poll. Usage: !poll "Question" "Opt A" "Opt B" ...

        Provide 2-10 options.  If none are given, a simple yes/no poll is created.
        """
        reactions_map = [
            "\U0001f1e6", "\U0001f1e7", "\U0001f1e8", "\U0001f1e9", "\U0001f1ea",
            "\U0001f1eb", "\U0001f1ec", "\U0001f1ed", "\U0001f1ee", "\U0001f1ef",
        ]

        if len(options) > 10:
            await ctx.send("You can only provide up to 10 options.")
            return

        embed = discord.Embed(title="Poll", description=f"**{question}**", color=discord.Color.gold())
        embed.set_footer(text=f"Poll by {ctx.author}", icon_url=ctx.author.display_avatar.url)

        if not options:
            msg = await ctx.send(embed=embed)
            await msg.add_reaction("\u2705")
            await msg.add_reaction("\u274c")
        else:
            body = "\n".join(
                f"{reactions_map[i]}  {opt}" for i, opt in enumerate(options)
            )
            embed.description += f"\n\n{body}"
            msg = await ctx.send(embed=embed)
            for i in range(len(options)):
                await msg.add_reaction(reactions_map[i])

    # ------------------------------------------------------------------
    # Bot Info
    # ------------------------------------------------------------------
    @commands.command(aliases=["about"])
    async def botinfo(self, ctx: commands.Context):
        """Show information about the bot."""
        embed = discord.Embed(title="Bot Info", color=discord.Color.blurple())
        embed.add_field(name="Python", value=platform.python_version(), inline=True)
        embed.add_field(name="discord.py", value=discord.__version__, inline=True)
        embed.add_field(name="Servers", value=len(self.bot.guilds), inline=True)
        embed.add_field(
            name="Total Users",
            value=sum(g.member_count for g in self.bot.guilds),
            inline=True,
        )
        embed.add_field(name="Latency", value=f"{round(self.bot.latency * 1000)} ms", inline=True)
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Utility(bot))
