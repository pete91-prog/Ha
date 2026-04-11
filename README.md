# Ha Bot

Ha Bot is a lightweight local assistant you can run from the terminal.
It keeps a small persistent memory, manages a todo list, and works without
external APIs or credentials.

## Features

- Interactive chat mode
- One-shot command mode
- Persistent memory stored in JSON
- Built-in todo list management
- No third-party dependencies

## Run it

Start the interactive bot:

```bash
python3 -m ha_bot
```

Send a single message:

```bash
python3 -m ha_bot "help"
python3 -m ha_bot "remember favorite_color = blue"
python3 -m ha_bot "todo add ship the bot"
```

Use a custom state file:

```bash
python3 -m ha_bot --state-file /tmp/ha-bot.json
```

## Commands

- `help`
- `about`
- `status`
- `remember <key> = <value>`
- `recall <key>`
- `forget <key>`
- `memory list`
- `todo add <task>`
- `todo list`
- `todo done <id>`
- `todo remove <id>`
- `time`
- `date`
- `bye`

## Run tests

```bash
python3 -m unittest discover -s tests
```
