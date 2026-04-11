# Simple Bot

A simple command-based bot built in Python.

## Features

- Interactive CLI bot loop
- Slash commands (`/help`, `/echo`, `/time`, `/calc`, `/todo`, `/quit`)
- Persistent todo storage in JSON (`data/todos.json`)
- Unit tests with `pytest`

## Requirements

- Python 3.10+

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Run the bot

```bash
python main.py
```

## Command examples

```text
/help
/echo hello world
/time
/calc 12 * 3
/todo add ship my bot
/todo list
/todo done 1
/todo remove 1
/quit
```

## Run tests

```bash
pytest -q
```
