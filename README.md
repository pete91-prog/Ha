# Discord Bot

A feature-rich Discord bot built with [discord.py](https://discordpy.readthedocs.io/), organised into modular cogs.

## Features

### General
| Command | Description |
|---------|-------------|
| `!help [category]` | Show all commands or detail for a specific category |
| `!ping` | Check websocket and API latency |
| `!uptime` | Show how long the bot has been running |
| `!info` | Display bot information |
| `!serverinfo` | Display server information |
| `!userinfo [@member]` | Display a member's information |
| `!avatar [@member]` | Show a member's full-size avatar |

### Moderation *(requires Manage Messages or higher)*
| Command | Description |
|---------|-------------|
| `!kick <member> [reason]` | Kick a member |
| `!ban <member> [delete_days] [reason]` | Ban a member |
| `!unban <user_id> [reason]` | Unban a user by ID |
| `!timeout <member> <minutes> [reason]` | Timeout a member (Discord native, max 28 days) |
| `!untimeout <member> [reason]` | Remove a timeout |
| `!purge <amount> [@member]` | Bulk-delete messages (up to 200) |
| `!warn <member> [reason]` | Issue a warning |
| `!warnings <member>` | List a member's warnings |
| `!clearwarnings <member>` | Clear all warnings for a member |
| `!slowmode [seconds]` | Set channel slowmode (0 = off) |
| `!lock` | Lock the current channel |
| `!unlock` | Unlock the current channel |

### Fun
| Command | Description |
|---------|-------------|
| `!8ball <question>` | Ask the magic 8-ball |
| `!coinflip` | Flip a coin |
| `!roll [NdN]` | Roll dice (e.g. `!roll 2d20`) |
| `!choose <opt1> <opt2> …` | Pick a random option |
| `!rps <rock\|paper\|scissors>` | Play Rock Paper Scissors |
| `!wouldyourather` | Get a random WYR question |
| `!trivia` | Start a 30-second trivia question |
| `!rate <thing>` | Rate anything out of 10 |
| `!mock <text>` | Convert text to mOcKiNg SpOnGeBoB case |
| `!meme` | Fetch a random meme from Reddit |

## Setup

### 1. Prerequisites

- Python 3.11+
- A Discord application & bot token — create one at [discord.com/developers](https://discord.com/developers/applications)

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env and set DISCORD_TOKEN (and any other options you want)
```

### 4. Invite the bot to your server

Generate an invite URL in the Discord Developer Portal with the following scopes and permissions:

- Scopes: `bot`, `applications.commands`
- Bot permissions: `Send Messages`, `Read Message History`, `Embed Links`, `Manage Messages`, `Kick Members`, `Ban Members`, `Moderate Members`, `Manage Channels`

### 5. Run the bot

```bash
python main.py
```

## Project structure

```
.
├── main.py              # Entry point
├── requirements.txt
├── .env.example
└── bot/
    ├── bot.py           # DiscordBot subclass, setup_hook, error handler
    ├── config.py        # Environment variable loading
    ├── cogs/
    │   ├── general.py   # Utility commands
    │   ├── moderation.py
    │   └── fun.py
    └── utils/
        ├── checks.py    # Custom permission checks
        ├── embeds.py    # Embed helpers
        └── logger.py    # Structured logging
```

## Extending the bot

Add a new cog:

1. Create `bot/cogs/my_cog.py` with a class that extends `commands.Cog`.
2. Add an `async def setup(bot)` function at the bottom.
3. Add the dotted path `"bot.cogs.my_cog"` to the `COGS` list in `bot/config.py`.

> **Note:** Warnings are stored in memory only. If you need persistence, replace the `_warnings` dict in `moderation.py` with a database backend (e.g. SQLite via `aiosqlite`, or PostgreSQL via `asyncpg`).
