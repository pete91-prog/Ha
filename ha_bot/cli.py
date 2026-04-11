from __future__ import annotations

import argparse
from pathlib import Path

from .engine import BotEngine
from .storage import StateStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run Ha Bot.")
    parser.add_argument(
        "message",
        nargs="*",
        help="Optional one-shot message. If omitted, the bot starts interactive mode.",
    )
    parser.add_argument(
        "--state-file",
        default=".ha_bot_state.json",
        help="Path to the JSON file used for bot memory and todos.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    store = StateStore(Path(args.state_file))
    bot = BotEngine(store)

    if args.message:
        print(bot.handle(" ".join(args.message)))
        return 0

    print("Ha Bot is ready. Type `help` for commands and `bye` to exit.")
    while True:
        try:
            user_message = input("you> ").strip()
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            print("\nbot> Bye! Your saved memory and tasks will be here next time.")
            return 0

        if not user_message:
            continue

        response = bot.handle(user_message)
        print(f"bot> {response}")
        if user_message.lower() in {"bye", "exit", "quit"}:
            return 0
