# Discord Bot

A feature-rich Discord bot built with **discord.py**, organized into modular cogs for easy extension.

## Features

### Moderation
| Command | Description |
|---------|-------------|
| `!kick @user [reason]` | Kick a member from the server |
| `!ban @user [reason]` | Ban a member from the server |
| `!unban <Name#1234 or ID>` | Unban a user |
| `!mute @user [minutes] [reason]` | Timeout a member (default 10 min) |
| `!unmute @user` | Remove a timeout |
| `!purge [amount]` | Delete messages (default 10, max 100) |

### Utility
| Command | Description |
|---------|-------------|
| `!ping` | Check bot latency |
| `!userinfo [@user]` | Display user info (alias: `!whois`) |
| `!serverinfo` | Display server info (alias: `!guild`) |
| `!avatar [@user]` | Show full-size avatar (alias: `!av`) |
| `!poll "Question" "A" "B" ...` | Create a reaction poll (2-10 options, or yes/no) |
| `!botinfo` | Show bot stats (alias: `!about`) |

### Fun
| Command | Description |
|---------|-------------|
| `!8ball <question>` | Ask the magic 8-ball |
| `!roll [NdN]` | Roll dice (default `1d6`, alias: `!dice`) |
| `!coinflip` | Flip a coin (alias: `!flip`) |
| `!choose "A" "B" ...` | Pick from multiple choices |
| `!say <message>` | Make the bot repeat a message |
| `!reverse <text>` | Reverse text |
| `!mock <text>` | SpOnGeBoB mOcKiNg case |

## Setup

### Prerequisites

- Python 3.10+
- A Discord bot token ([create one here](https://discord.com/developers/applications))

### Installation

1. **Clone the repository**

   ```bash
   git clone <repo-url>
   cd <repo-name>
   ```

2. **Create a virtual environment**

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Linux / macOS
   .venv\Scripts\activate      # Windows
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure the bot**

   ```bash
   cp .env.example .env
   ```

   Open `.env` and paste your bot token:

   ```
   DISCORD_TOKEN=your-token-here
   ```

5. **Run the bot**

   ```bash
   python bot.py
   ```

### Inviting the Bot

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications).
2. Select your application, then go to **OAuth2 → URL Generator**.
3. Under **Scopes**, select `bot`.
4. Under **Bot Permissions**, select:
   - Send Messages
   - Manage Messages
   - Embed Links
   - Add Reactions
   - Kick Members
   - Ban Members
   - Moderate Members
5. Copy the generated URL and open it in your browser to invite the bot.

## Project Structure

```
.
├── bot.py                 # Entry point and global error handler
├── cogs/
│   ├── __init__.py
│   ├── fun.py             # Entertainment commands
│   ├── moderation.py      # Server moderation commands
│   └── utility.py         # Informational / helper commands
├── .env.example           # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

## Adding New Commands

Create a new file in `cogs/` following the existing pattern:

```python
import discord
from discord.ext import commands

class MyCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command()
    async def hello(self, ctx: commands.Context):
        await ctx.send("Hello!")

async def setup(bot: commands.Bot):
    await bot.add_cog(MyCog(bot))
```

Then add `"cogs.my_cog"` to the `INITIAL_EXTENSIONS` list in `bot.py`.

## License

MIT
