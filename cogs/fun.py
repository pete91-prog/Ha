"""Fun and entertainment commands."""

import random

import discord
from discord.ext import commands


class Fun(commands.Cog):
    """Light-hearted entertainment commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ------------------------------------------------------------------
    # 8ball
    # ------------------------------------------------------------------
    @commands.command(name="8ball", aliases=["eightball"])
    async def eight_ball(self, ctx: commands.Context, *, question: str):
        """Ask the magic 8-ball a question."""
        responses = [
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
        embed = discord.Embed(
            title="Magic 8-Ball",
            color=discord.Color.dark_purple(),
        )
        embed.add_field(name="Question", value=question, inline=False)
        embed.add_field(name="Answer", value=random.choice(responses), inline=False)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Dice roll
    # ------------------------------------------------------------------
    @commands.command(aliases=["dice"])
    async def roll(self, ctx: commands.Context, dice: str = "1d6"):
        """Roll dice in NdN format (e.g. 2d20). Defaults to 1d6."""
        try:
            count_str, sides_str = dice.lower().split("d")
            count = int(count_str) if count_str else 1
            sides = int(sides_str)
            if count < 1 or count > 100 or sides < 2 or sides > 1000:
                raise ValueError
        except (ValueError, IndexError):
            await ctx.send("Format: `NdN` (e.g. `2d20`). Max 100 dice, max 1000 sides.")
            return

        rolls = [random.randint(1, sides) for _ in range(count)]
        total = sum(rolls)

        embed = discord.Embed(title="Dice Roll", color=discord.Color.blue())
        embed.add_field(name="Dice", value=dice, inline=True)
        embed.add_field(name="Rolls", value=", ".join(str(r) for r in rolls), inline=True)
        embed.add_field(name="Total", value=str(total), inline=True)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Coin flip
    # ------------------------------------------------------------------
    @commands.command(aliases=["flip"])
    async def coinflip(self, ctx: commands.Context):
        """Flip a coin."""
        result = random.choice(["Heads", "Tails"])
        embed = discord.Embed(
            title="Coin Flip",
            description=f"**{result}!**",
            color=discord.Color.gold(),
        )
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Choose
    # ------------------------------------------------------------------
    @commands.command()
    async def choose(self, ctx: commands.Context, *choices: str):
        """Pick one from multiple choices. Separate choices with spaces or quotes."""
        if len(choices) < 2:
            await ctx.send("Give me at least 2 choices to pick from!")
            return
        pick = random.choice(choices)
        embed = discord.Embed(
            title="I choose...",
            description=f"**{pick}**",
            color=discord.Color.teal(),
        )
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # Say
    # ------------------------------------------------------------------
    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def say(self, ctx: commands.Context, *, message: str):
        """Make the bot repeat your message (requires Manage Messages)."""
        await ctx.message.delete()
        await ctx.send(message)

    # ------------------------------------------------------------------
    # Reverse
    # ------------------------------------------------------------------
    @commands.command()
    async def reverse(self, ctx: commands.Context, *, text: str):
        """Reverse the given text."""
        await ctx.send(text[::-1])

    # ------------------------------------------------------------------
    # Mock (SpOnGeBoB cAsE)
    # ------------------------------------------------------------------
    @commands.command()
    async def mock(self, ctx: commands.Context, *, text: str):
        """Convert text to mOcKiNg SpOnGeBoB case."""
        mocked = "".join(
            c.upper() if i % 2 else c.lower() for i, c in enumerate(text)
        )
        await ctx.send(mocked)


async def setup(bot: commands.Bot):
    await bot.add_cog(Fun(bot))
