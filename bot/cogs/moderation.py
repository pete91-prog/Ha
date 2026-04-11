from __future__ import annotations

import asyncio
from datetime import timedelta

import discord
from discord.ext import commands

from bot.utils import embeds
from bot.utils.checks import is_moderator
from bot.utils.logger import setup_logger

logger = setup_logger(__name__)

_REASON_DEFAULT = "No reason provided."


class Moderation(commands.Cog, name="Moderation"):
    """Server moderation tools. Requires Manage Messages permission or higher."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    async def _notify(
        self,
        ctx: commands.Context,
        action: str,
        target: discord.Member,
        reason: str,
    ) -> None:
        embed = embeds.ok(
            title=f"✅ {action}",
            description=f"**Target:** {target.mention} (`{target.id}`)\n**Reason:** {reason}",
        )
        embed.set_footer(text=f"Actioned by {ctx.author}")
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # kick
    # ------------------------------------------------------------------
    @commands.command(name="kick")
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(kick_members=True)
    async def kick(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str = _REASON_DEFAULT,
    ) -> None:
        """Kick a member from the server."""
        if member.top_role >= ctx.author.top_role:  # type: ignore[union-attr]
            await ctx.send(embed=embeds.error("You cannot kick a member with an equal or higher role."))
            return
        await member.kick(reason=f"{ctx.author}: {reason}")
        await self._notify(ctx, "Kick", member, reason)

    # ------------------------------------------------------------------
    # ban
    # ------------------------------------------------------------------
    @commands.command(name="ban")
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(ban_members=True)
    async def ban(
        self,
        ctx: commands.Context,
        member: discord.Member,
        delete_days: int = 1,
        *,
        reason: str = _REASON_DEFAULT,
    ) -> None:
        """Ban a member. Optionally specify how many days of messages to delete (0–7)."""
        if member.top_role >= ctx.author.top_role:  # type: ignore[union-attr]
            await ctx.send(embed=embeds.error("You cannot ban a member with an equal or higher role."))
            return
        delete_days = max(0, min(7, delete_days))
        await member.ban(reason=f"{ctx.author}: {reason}", delete_message_days=delete_days)
        await self._notify(ctx, "Ban", member, reason)

    # ------------------------------------------------------------------
    # unban
    # ------------------------------------------------------------------
    @commands.command(name="unban")
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(ban_members=True)
    async def unban(
        self, ctx: commands.Context, user_id: int, *, reason: str = _REASON_DEFAULT
    ) -> None:
        """Unban a user by their Discord ID."""
        try:
            await ctx.guild.unban(discord.Object(id=user_id), reason=f"{ctx.author}: {reason}")  # type: ignore[union-attr]
        except discord.NotFound:
            await ctx.send(embed=embeds.error(f"No ban found for user ID `{user_id}`."))
            return
        embed = embeds.ok(
            title="✅ Unban",
            description=f"**User ID:** `{user_id}`\n**Reason:** {reason}",
        )
        embed.set_footer(text=f"Actioned by {ctx.author}")
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # timeout (mute via Discord's built-in timeout)
    # ------------------------------------------------------------------
    @commands.command(name="timeout", aliases=["mute"])
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(moderate_members=True)
    async def timeout(
        self,
        ctx: commands.Context,
        member: discord.Member,
        duration: int,
        *,
        reason: str = _REASON_DEFAULT,
    ) -> None:
        """Timeout a member for <duration> minutes (max 40 320 = 28 days)."""
        if member.top_role >= ctx.author.top_role:  # type: ignore[union-attr]
            await ctx.send(embed=embeds.error("You cannot timeout a member with an equal or higher role."))
            return
        duration = max(1, min(40_320, duration))
        until = discord.utils.utcnow() + timedelta(minutes=duration)
        await member.timeout(until, reason=f"{ctx.author}: {reason}")
        await self._notify(ctx, f"Timeout ({duration}m)", member, reason)

    # ------------------------------------------------------------------
    # untimeout (remove timeout)
    # ------------------------------------------------------------------
    @commands.command(name="untimeout", aliases=["unmute"])
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(moderate_members=True)
    async def untimeout(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str = _REASON_DEFAULT,
    ) -> None:
        """Remove an active timeout from a member."""
        await member.timeout(None, reason=f"{ctx.author}: {reason}")
        await self._notify(ctx, "Timeout removed", member, reason)

    # ------------------------------------------------------------------
    # purge
    # ------------------------------------------------------------------
    @commands.command(name="purge", aliases=["clear"])
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(manage_messages=True)
    async def purge(
        self,
        ctx: commands.Context,
        amount: int,
        member: discord.Member | None = None,
    ) -> None:
        """Delete up to <amount> recent messages, optionally filtered by member."""
        amount = max(1, min(200, amount))
        await ctx.message.delete()

        def check(msg: discord.Message) -> bool:
            return member is None or msg.author == member

        deleted = await ctx.channel.purge(limit=amount, check=check)  # type: ignore[union-attr]
        notice = await ctx.send(
            embed=embeds.ok(
                title="🗑 Purge complete",
                description=f"Deleted **{len(deleted)}** message(s)"
                + (f" from {member.mention}" if member else "") + ".",
            )
        )
        await asyncio.sleep(5)
        await notice.delete()

    # ------------------------------------------------------------------
    # warn  (in-memory — wire up a DB for persistence)
    # ------------------------------------------------------------------
    _warnings: dict[int, list[dict]] = {}  # guild_id -> [{user_id, reason, moderator}]

    @commands.command(name="warn")
    @commands.guild_only()
    @is_moderator()
    async def warn(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str = _REASON_DEFAULT,
    ) -> None:
        """Issue a warning to a member."""
        guild_warns = self._warnings.setdefault(ctx.guild.id, [])  # type: ignore[union-attr]
        guild_warns.append(
            {"user_id": member.id, "reason": reason, "moderator": str(ctx.author)}
        )
        user_count = sum(1 for w in guild_warns if w["user_id"] == member.id)
        await self._notify(ctx, f"Warn (#{user_count})", member, reason)

    @commands.command(name="warnings", aliases=["warns"])
    @commands.guild_only()
    @is_moderator()
    async def warnings(
        self, ctx: commands.Context, member: discord.Member
    ) -> None:
        """List all warnings for a member in this server."""
        guild_warns = self._warnings.get(ctx.guild.id, [])  # type: ignore[union-attr]
        user_warns = [w for w in guild_warns if w["user_id"] == member.id]
        if not user_warns:
            await ctx.send(embed=embeds.info(description=f"{member.mention} has no warnings."))
            return
        lines = "\n".join(
            f"`{i + 1}.` {w['reason']} — by {w['moderator']}"
            for i, w in enumerate(user_warns)
        )
        await ctx.send(
            embed=embeds.info(
                title=f"Warnings for {member.display_name} ({len(user_warns)})",
                description=lines,
            )
        )

    @commands.command(name="clearwarnings", aliases=["clearwarns"])
    @commands.guild_only()
    @is_moderator()
    async def clearwarnings(
        self, ctx: commands.Context, member: discord.Member
    ) -> None:
        """Clear all warnings for a member in this server."""
        guild_warns = self._warnings.get(ctx.guild.id, [])  # type: ignore[union-attr]
        before = len(guild_warns)
        self._warnings[ctx.guild.id] = [  # type: ignore[union-attr]
            w for w in guild_warns if w["user_id"] != member.id
        ]
        removed = before - len(self._warnings[ctx.guild.id])  # type: ignore[union-attr]
        await ctx.send(
            embed=embeds.ok(description=f"Cleared **{removed}** warning(s) for {member.mention}.")
        )

    # ------------------------------------------------------------------
    # slowmode
    # ------------------------------------------------------------------
    @commands.command(name="slowmode")
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(manage_channels=True)
    async def slowmode(
        self, ctx: commands.Context, seconds: int = 0
    ) -> None:
        """Set channel slowmode delay in seconds (0 = off, max 21600)."""
        seconds = max(0, min(21_600, seconds))
        await ctx.channel.edit(slowmode_delay=seconds)  # type: ignore[union-attr]
        msg = f"Slowmode disabled." if seconds == 0 else f"Slowmode set to **{seconds}s**."
        await ctx.send(embed=embeds.ok(description=msg))

    # ------------------------------------------------------------------
    # lock / unlock channel
    # ------------------------------------------------------------------
    @commands.command(name="lock")
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(manage_channels=True)
    async def lock(self, ctx: commands.Context) -> None:
        """Prevent @everyone from sending messages in this channel."""
        overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)  # type: ignore[union-attr]
        overwrite.send_messages = False
        await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)  # type: ignore[union-attr]
        await ctx.send(embed=embeds.warn(description="🔒 Channel locked."))

    @commands.command(name="unlock")
    @commands.guild_only()
    @is_moderator()
    @commands.bot_has_permissions(manage_channels=True)
    async def unlock(self, ctx: commands.Context) -> None:
        """Restore @everyone's ability to send messages in this channel."""
        overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)  # type: ignore[union-attr]
        overwrite.send_messages = None
        await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)  # type: ignore[union-attr]
        await ctx.send(embed=embeds.ok(description="🔓 Channel unlocked."))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
