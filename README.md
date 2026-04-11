# Telegram starter bot

Python bot using [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot).

## Setup

1. Create a bot with [BotFather](https://t.me/BotFather) and copy the token.
2. Copy `.env.example` to `.env` and set `TELEGRAM_BOT_TOKEN=...`, or export the variable in your shell.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export TELEGRAM_BOT_TOKEN="your-token-here"
python -m bot.main
```

Commands: `/start`, `/help`, `/echo <text>`. Any other text message gets a simple echo reply.
