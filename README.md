# CLI Bot

A simple Python bot you can run locally from the terminal.

## Features

- Interactive chat loop
- Built-in commands
- JSON persistence for name and todos
- Tests included

## Quick start

```bash
python3 main.py
```

Type `/help` to see all commands.

## Commands

- `/help` show available commands
- `/name <value>` set your name
- `/time` show current local time
- `/joke` tell a short programming joke
- `/add <todo>` add a todo item
- `/list` list todo items
- `/done <id>` mark a todo as done
- `/delete <id>` delete a todo
- `/quit` exit the bot

## Run tests

```bash
python3 -m unittest discover -s tests -v
```
