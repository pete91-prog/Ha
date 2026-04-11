"""Fun and entertainment commands."""

from __future__ import annotations

import random

import discord
from discord.ext import commands

from bot.config import EMBED_COLOR

EIGHT_BALL_RESPONSES = [
    "It is certain.",
    "It is decidedly so.",
    "Without a doubt.",
    "Yes, definitely.",
    "You may rely on it.",
    "As I see it, yes.",
    "Most likely.",
    "Outlook good.",
    "Yes.",
    "Signs point to yes.",
    "Reply hazy, try again.",
    "Ask again later.",
    "Better not tell you now.",
    "Cannot predict now.",
    "Concentrate and ask again.",
    "Don't count on it.",
    "My reply is no.",
    "My sources say no.",
    "Outlook not so good.",
    "Very doubtful.",
]


class Fun(commands.Cog):
    """Fun commands for entertainment."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="8ball", aliases=["eightball"])
    async def eight_ball(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        *,
        question: str,
    ) -> None:
        """Ask the magic 8-ball a question."""
        answer = random.choice(EIGHT_BALL_RESPONSES)
        embed = discord.Embed(color=EMBED_COLOR)
        embed.add_field(name="Question", value=question, inline=False)
        embed.add_field(name="Answer", value=f":8ball: {answer}", inline=False)
        await ctx.send(embed=embed)

    @commands.command(aliases=["flip"])
    async def coin(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
    ) -> None:
        """Flip a coin."""
        result = random.choice(["Heads", "Tails"])
        emoji = "\U0001fa99"  # coin emoji
        await ctx.send(embed=discord.Embed(
            description=f"{emoji} **{result}!**",
            color=EMBED_COLOR,
        ))

    @commands.command(aliases=["dice"])
    async def roll(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        dice: str = "1d6",
    ) -> None:
        """Roll dice in NdN format (e.g. 2d20). Default: 1d6."""
        try:
            count_str, sides_str = dice.lower().split("d")
            count = int(count_str) if count_str else 1
            sides = int(sides_str)
        except (ValueError, IndexError):
            await ctx.send(embed=discord.Embed(
                description="Invalid format. Use **NdN** (e.g. `2d20`).",
                color=0xFEE75C,
            ))
            return

        if count < 1 or count > 100 or sides < 2 or sides > 1000:
            await ctx.send(embed=discord.Embed(
                description="Keep it between 1-100 dice with 2-1000 sides.",
                color=0xFEE75C,
            ))
            return

        rolls = [random.randint(1, sides) for _ in range(count)]
        total = sum(rolls)
        rolls_str = ", ".join(str(r) for r in rolls)
        embed = discord.Embed(title=f"Rolling {dice}", color=EMBED_COLOR)
        embed.add_field(name="Rolls", value=rolls_str, inline=False)
        embed.add_field(name="Total", value=f"**{total}**", inline=True)
        await ctx.send(embed=embed)

    @commands.command()
    async def choose(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        *,
        choices: str,
    ) -> None:
        """Pick between multiple choices (separate with commas)."""
        options = [c.strip() for c in choices.split(",") if c.strip()]
        if len(options) < 2:
            await ctx.send(embed=discord.Embed(
                description="Give me at least 2 choices, separated by commas.",
                color=0xFEE75C,
            ))
            return

        pick = random.choice(options)
        await ctx.send(embed=discord.Embed(
            description=f"I choose: **{pick}**",
            color=EMBED_COLOR,
        ))

    @commands.command()
    async def rps(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        choice: str,
    ) -> None:
        """Play rock-paper-scissors. Usage: !rps rock"""
        choice = choice.lower()
        valid = {"rock", "paper", "scissors"}
        if choice not in valid:
            await ctx.send(embed=discord.Embed(
                description="Choose **rock**, **paper**, or **scissors**.",
                color=0xFEE75C,
            ))
            return

        bot_choice = random.choice(list(valid))
        outcomes = {
            ("rock", "scissors"): "win",
            ("paper", "rock"): "win",
            ("scissors", "paper"): "win",
        }

        if choice == bot_choice:
            result = "It's a **tie**!"
        elif outcomes.get((choice, bot_choice)):
            result = "You **win**! :tada:"
        else:
            result = "You **lose**! :smiling_imp:"

        emojis = {"rock": ":rock:", "paper": ":page_facing_up:", "scissors": ":scissors:"}
        embed = discord.Embed(color=EMBED_COLOR)
        embed.add_field(name="You", value=f"{emojis[choice]} {choice}", inline=True)
        embed.add_field(name="Bot", value=f"{emojis[bot_choice]} {bot_choice}", inline=True)
        embed.add_field(name="Result", value=result, inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    async def rate(
        self,
        ctx: commands.Context,  # type: ignore[type-arg]
        *,
        thing: str,
    ) -> None:
        """Rate something out of 10."""
        score = random.randint(0, 10)
        bar = "\u2b50" * score + "\u2606" * (10 - score)
        await ctx.send(embed=discord.Embed(
            description=f"I rate **{thing}** a **{score}/10**\n{bar}",
            color=EMBED_COLOR,
        ))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
