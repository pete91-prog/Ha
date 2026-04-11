# Ha Bot

Ha Bot is a lightweight terminal bot starter project written in Python.
It gives you a small but useful bot foundation instead of a placeholder script:

- interactive terminal chat
- one-shot command mode
- persistent JSON-backed memory
- remembered user name
- todo management
- dice rolling
- quotes and jokes

## Quick start

Run the bot directly with Python:

```bash
python3 -m ha_bot
```

Or send a single message without entering the interactive shell:

```bash
python3 -m ha_bot "add todo ship the first version"
python3 -m ha_bot /todo list
```

If you want an installed command, use the project metadata in `pyproject.toml`:

```bash
python3 -m pip install -e .
ha-bot
```

By default, the bot stores its state in `.ha_bot_state.json` in the current directory.
You can choose a different state file:

```bash
python3 -m ha_bot --state-file /tmp/ha-bot.json
```

## Commands

```text
/help
/setname <name>
/whoami
/todo add <task>
/todo list
/todo done <id>
/todo remove <id>
/time
/quote
/joke
/roll <count>d<sides>
/quit
```

The bot also understands a few plain-language prompts such as:

- `my name is Sam`
- `add todo buy milk`
- `show my todos`
- `what's my name`
- `tell me a joke`

## Example session

```text
$ python3 -m ha_bot
Ha Bot is ready. Type /help for commands, or /quit to exit.
you> my name is Riley
ha> Nice to meet you, Riley. I'll remember that.
you> add todo write release notes
ha> Added todo #1: write release notes
you> /todo list
ha> Your todos:
ha>   1. [ ] write release notes
you> /roll 2d6
ha> Rolled 2d6: 3, 5 (total 8)
you> /quit
ha> Bye! Your memory and todos are saved.
```

## Running tests

```bash
python3 -m unittest discover -s tests
```

## Project layout

```text
ha_bot/
  __main__.py   # python -m ha_bot entrypoint
  bot.py        # core command and chat logic
  cli.py        # terminal interface
  state.py      # JSON-backed persistence
tests/
  test_bot.py   # focused behavior tests
```
