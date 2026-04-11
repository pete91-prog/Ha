# Discord Bot

A modular Discord bot built with [discord.py](https://discordpy.readthedocs.io/) featuring moderation, utility, and fun commands.

## Features

### Moderation
| Command | Description |
|---------|-------------|
| `!kick @user [reason]` | Kick a member |
| `!ban @user [reason]` | Ban a member |
| `!unban <user_id>` | Unban a user by ID |
| `!mute @user [minutes] [reason]` | Timeout a member (default 10 min) |
| `!unmute @user` | Remove a timeout |
| `!purge [amount]` | Delete messages (default 10, max 100) |
| `!slowmode [seconds]` | Set channel slowmode (0 to disable) |

### Utility
| Command | Description |
|---------|-------------|
| `!userinfo [@user]` | Show user information |
| `!serverinfo` | Show server information |
| `!avatar [@user]` | Show a user's avatar |
| `!poll <question>` | Create a yes/no poll |
| `!ping` | Check bot latency |
| `!invite` | Get the bot invite link |

### Fun
| Command | Description |
|---------|-------------|
| `!8ball <question>` | Ask the magic 8-ball |
| `!coin` | Flip a coin |
| `!roll [NdN]` | Roll dice (e.g. `2d20`, default `1d6`) |
| `!choose <a, b, c>` | Pick between comma-separated choices |
| `!rps <rock/paper/scissors>` | Rock-paper-scissors |
| `!rate <thing>` | Rate something out of 10 |

## Setup

### Prerequisites

- Python 3.10+
- A [Discord bot token](https://discord.com/developers/applications)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd <repo-name>
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/macOS
   # .venv\Scripts\activate   # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure the bot**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and add your bot token:
   ```
   DISCORD_TOKEN=your-bot-token-here
   BOT_PREFIX=!
   ```

5. **Run the bot**
   ```bash
   python -m bot.main
   ```

### Discord Developer Portal Setup

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications)
2. Click **New Application** and give it a name
3. Go to the **Bot** tab and click **Add Bot**
4. Copy the token and paste it into your `.env` file
5. Under **Privileged Gateway Intents**, enable:
   - **Server Members Intent**
   - **Message Content Intent**
6. Use the `!invite` command (once the bot is running) or generate an invite URL from the **OAuth2 > URL Generator** tab with the `bot` scope

## Project Structure

```
bot/
├── __init__.py
├── config.py          # Environment variables and constants
├── main.py            # Bot entry point and core event handlers
└── cogs/
    ├── __init__.py
    ├── fun.py         # Entertainment commands
    ├── moderation.py  # Server moderation tools
    └── utility.py     # Information and utility commands
```

## Adding New Commands

Create a new file in `bot/cogs/` — the bot auto-discovers and loads all `.py` files in that directory on startup. Use the standard discord.py cog pattern:

```python
from discord.ext import commands

class MyCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command()
    async def hello(self, ctx: commands.Context) -> None:
        await ctx.send("Hello!")

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(MyCog(bot))
```

## License

MIT
