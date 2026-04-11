from __future__ import annotations

import random
import urllib.parse
from typing import Final

import discord
import aiohttp
from discord.ext import commands

from bot.utils import embeds
from bot.utils.logger import setup_logger

logger = setup_logger(__name__)

EIGHT_BALL_RESPONSES: Final[list[str]] = [
    # Positive
    "It is certain.",
    "It is decidedly so.",
    "Without a doubt.",
    "Yes — definitely.",
    "You may rely on it.",
    "As I see it, yes.",
    "Most likely.",
    "Outlook good.",
    "Yes.",
    "Signs point to yes.",
    # Neutral
    "Reply hazy, try again.",
    "Ask again later.",
    "Better not tell you now.",
    "Cannot predict now.",
    "Concentrate and ask again.",
    # Negative
    "Don't count on it.",
    "My reply is no.",
    "My sources say no.",
    "Outlook not so good.",
    "Very doubtful.",
]

WOULD_YOU_RATHER: Final[list[tuple[str, str]]] = [
    ("Be able to fly", "Be able to breathe underwater"),
    ("Have unlimited money", "Have unlimited knowledge"),
    ("Be invisible for a day", "Be able to read minds for a day"),
    ("Live without music", "Live without the internet"),
    ("Always speak your mind", "Never speak again"),
    ("Fight 100 duck-sized horses", "Fight 1 horse-sized duck"),
    ("Only be able to whisper", "Only be able to shout"),
    ("Have a rewind button for life", "Have a pause button for life"),
]

TRIVIA_QUESTIONS: Final[list[dict]] = [
    {"q": "What is the capital of Australia?", "a": "canberra"},
    {"q": "How many sides does a hexagon have?", "a": "6"},
    {"q": "What element has the chemical symbol 'Au'?", "a": "gold"},
    {"q": "Who wrote 'Romeo and Juliet'?", "a": "shakespeare"},
    {"q": "What is the largest planet in our solar system?", "a": "jupiter"},
    {"q": "In what year did World War II end?", "a": "1945"},
    {"q": "What is the hardest natural substance on Earth?", "a": "diamond"},
    {"q": "How many bones are in the adult human body?", "a": "206"},
    {"q": "What language has the most native speakers in the world?", "a": "mandarin"},
    {"q": "What is the speed of light (approx., in km/s)?", "a": "300000"},
]


class Fun(commands.Cog, name="Fun"):
    """Entertainment and game commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._active_trivia: dict[int, dict] = {}  # channel_id -> question info

    # ------------------------------------------------------------------
    # 8ball
    # ------------------------------------------------------------------
    @commands.command(name="8ball", aliases=["eightball"])
    async def eight_ball(self, ctx: commands.Context, *, question: str) -> None:
        """Ask the magic 8-ball a yes/no question."""
        response = random.choice(EIGHT_BALL_RESPONSES)
        embed = embeds.info(title="🎱 Magic 8-Ball")
        embed.add_field(name="Question", value=question, inline=False)
        embed.add_field(name="Answer", value=response, inline=False)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # coinflip
    # ------------------------------------------------------------------
    @commands.command(name="coinflip", aliases=["flip", "coin"])
    async def coinflip(self, ctx: commands.Context) -> None:
        """Flip a coin."""
        result = random.choice(["Heads 🪙", "Tails 🪙"])
        await ctx.send(embed=embeds.ok(title="Coin Flip", description=result))

    # ------------------------------------------------------------------
    # roll
    # ------------------------------------------------------------------
    @commands.command(name="roll", aliases=["dice"])
    async def roll(self, ctx: commands.Context, dice: str = "1d6") -> None:
        """Roll dice in NdN format (e.g. `2d20`, `1d6`)."""
        try:
            num_str, sides_str = dice.lower().split("d")
            num = max(1, min(100, int(num_str) if num_str else 1))
            sides = max(2, min(1_000_000, int(sides_str)))
        except (ValueError, AttributeError):
            await ctx.send(embed=embeds.error("Use the format `NdN`, e.g. `2d20` or `1d6`."))
            return

        rolls = [random.randint(1, sides) for _ in range(num)]
        total = sum(rolls)
        rolls_str = ", ".join(str(r) for r in rolls[:20])
        if len(rolls) > 20:
            rolls_str += f" … (+{len(rolls) - 20} more)"

        embed = embeds.info(title=f"🎲 {dice}")
        embed.add_field(name="Rolls", value=rolls_str, inline=False)
        if num > 1:
            embed.add_field(name="Total", value=str(total), inline=True)
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # choose
    # ------------------------------------------------------------------
    @commands.command(name="choose", aliases=["pick"])
    async def choose(self, ctx: commands.Context, *options: str) -> None:
        """Randomly choose between several options. Separate options with spaces."""
        if len(options) < 2:
            await ctx.send(embed=embeds.error("Please provide at least two options."))
            return
        choice = random.choice(options)
        await ctx.send(
            embed=embeds.ok(
                title="🤔 I choose…",
                description=f"**{choice}**",
            )
        )

    # ------------------------------------------------------------------
    # rps (rock-paper-scissors)
    # ------------------------------------------------------------------
    _RPS_BEATS: Final[dict[str, str]] = {
        "rock": "scissors",
        "scissors": "paper",
        "paper": "rock",
    }
    _RPS_EMOJI: Final[dict[str, str]] = {
        "rock": "🪨",
        "scissors": "\u2702\ufe0f",
        "paper": "📄",
    }

    @commands.command(name="rps")
    async def rps(self, ctx: commands.Context, choice: str) -> None:
        """Play Rock, Paper, or Scissors against the bot."""
        choice = choice.lower()
        if choice not in self._RPS_BEATS:
            await ctx.send(embed=embeds.error("Choose `rock`, `paper`, or `scissors`."))
            return

        bot_choice = random.choice(list(self._RPS_BEATS))
        player_emoji = self._RPS_EMOJI[choice]
        bot_emoji = self._RPS_EMOJI[bot_choice]

        if choice == bot_choice:
            result_text = "It's a **tie**! 🤝"
            colour_fn = embeds.warn
        elif self._RPS_BEATS[choice] == bot_choice:
            result_text = "You **win**! 🎉"
            colour_fn = embeds.ok
        else:
            result_text = "You **lose**! 😢"
            colour_fn = embeds.error

        embed = colour_fn(
            title="Rock, Paper, Scissors",
            description=(
                f"You: {player_emoji} **{choice}**\n"
                f"Bot: {bot_emoji} **{bot_choice}**\n\n"
                f"{result_text}"
            ),
        )
        await ctx.send(embed=embed)

    # ------------------------------------------------------------------
    # wouldyourather
    # ------------------------------------------------------------------
    @commands.command(name="wouldyourather", aliases=["wyr"])
    async def wouldyourather(self, ctx: commands.Context) -> None:
        """Get a random 'Would you rather?' question."""
        a, b = random.choice(WOULD_YOU_RATHER)
        embed = embeds.info(title="🤔 Would You Rather…")
        embed.add_field(name="Option A", value=a, inline=True)
        embed.add_field(name="Option B", value=b, inline=True)
        msg = await ctx.send(embed=embed)
        await msg.add_reaction("🅰️")
        await msg.add_reaction("🅱️")

    # ------------------------------------------------------------------
    # trivia
    # ------------------------------------------------------------------
    @commands.command(name="trivia")
    @commands.cooldown(1, 30, commands.BucketType.channel)
    async def trivia(self, ctx: commands.Context) -> None:
        """Start a trivia question in this channel. First to answer wins!"""
        if ctx.channel.id in self._active_trivia:  # type: ignore[union-attr]
            await ctx.send(embed=embeds.warn(description="A trivia question is already active in this channel!"))
            return

        question = random.choice(TRIVIA_QUESTIONS)
        self._active_trivia[ctx.channel.id] = question  # type: ignore[union-attr]

        embed = embeds.info(
            title="❓ Trivia Time!",
            description=f"{question['q']}\n\nType your answer in chat. You have **30 seconds**!",
        )
        await ctx.send(embed=embed)

        def check(msg: discord.Message) -> bool:
            return (
                msg.channel == ctx.channel
                and not msg.author.bot
                and question["a"].lower() in msg.content.lower()
            )

        try:
            winner_msg = await self.bot.wait_for("message", check=check, timeout=30.0)
            del self._active_trivia[ctx.channel.id]  # type: ignore[union-attr]
            await ctx.send(
                embed=embeds.ok(
                    title="🎉 Correct!",
                    description=f"{winner_msg.author.mention} got it!\nThe answer was **{question['a']}**.",
                )
            )
        except TimeoutError:
            self._active_trivia.pop(ctx.channel.id, None)  # type: ignore[union-attr]
            await ctx.send(
                embed=embeds.error(
                    title="⏱ Time's up!",
                    description=f"No one answered in time. The answer was **{question['a']}**.",
                )
            )

    # ------------------------------------------------------------------
    # rate
    # ------------------------------------------------------------------
    @commands.command(name="rate")
    async def rate(self, ctx: commands.Context, *, thing: str) -> None:
        """Rate anything out of 10."""
        seed = sum(ord(c) for c in thing.lower())
        random.seed(seed)
        score = random.randint(0, 10)
        random.seed()  # reset seed
        await ctx.send(
            embed=embeds.info(
                title="⭐ Rating",
                description=f"I'd rate **{thing}** a **{score}/10**.",
            )
        )

    # ------------------------------------------------------------------
    # mock (SpOnGeBoB mOcKiNg TeXt)
    # ------------------------------------------------------------------
    @commands.command(name="mock")
    async def mock(self, ctx: commands.Context, *, text: str) -> None:
        """Convert text to mocking SpongeBob case."""
        result = "".join(
            c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(text)
        )
        await ctx.send(
            embed=embeds.info(description=f"🧽 {result}"),
        )

    # ------------------------------------------------------------------
    # meme (via Meme API)
    # ------------------------------------------------------------------
    @commands.command(name="meme")
    @commands.cooldown(1, 5, commands.BucketType.channel)
    async def meme(self, ctx: commands.Context) -> None:
        """Fetch a random meme from Reddit."""
        url = "https://meme-api.com/gimme"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        raise ValueError(f"HTTP {resp.status}")
                    data = await resp.json()
        except Exception as exc:
            logger.warning("Meme API request failed: %s", exc)
            await ctx.send(embed=embeds.error("Couldn't fetch a meme right now. Try again later."))
            return

        embed = embeds.info(title=data.get("title", "Random Meme"))
        embed.set_image(url=data["url"])
        embed.set_footer(text=f"r/{data.get('subreddit', '?')} • 👍 {data.get('ups', 0)}")
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
