# Ha

Ha is a lightweight Python bot you can run from the terminal. It includes:

- an interactive chat loop,
- persistent JSON-backed memory,
- utility commands like time and calculator support,
- a small test suite.

## Requirements

- Python 3.10 or newer

## Run the bot

Use the package in-place:

```bash
PYTHONPATH=src python3 -m ha_bot
```

Or send a single message:

```bash
PYTHONPATH=src python3 -m ha_bot "hello"
```

If you want an isolated memory file while testing:

```bash
PYTHONPATH=src python3 -m ha_bot --memory-path .ha-memory.json
```

## Commands

- `/help` - show available commands
- `/setname NAME` - rename the bot
- `/remember KEY=VALUE` - save a note
- `/recall KEY` - fetch a note
- `/forget KEY` - delete a note
- `/list` - list saved notes
- `/time` - show the current local time
- `/calc EXPRESSION` - evaluate basic arithmetic
- `/quit` - exit

## Run tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```
