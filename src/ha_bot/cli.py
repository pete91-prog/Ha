from __future__ import annotations

import argparse
import sys

from .core import HaBot
from .store import MemoryStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the Ha bot.")
    parser.add_argument(
        "message",
        nargs="*",
        help="Optional single-turn message. If omitted, the bot starts an interactive shell.",
    )
    parser.add_argument(
        "--name",
        help="Override the bot's display name.",
    )
    parser.add_argument(
        "--memory-path",
        help="Path to the JSON file used for persistent memory.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    store = MemoryStore.from_path(args.memory_path)
    bot = HaBot(store=store, name=args.name)

    if args.message:
        reply = bot.respond(" ".join(args.message))
        if reply.message:
            print(reply.message)
        return 0

    print(f"{bot.name} is ready. Type /help for commands and /quit to exit.")
    while True:
        try:
            message = input("you> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        reply = bot.respond(message)
        if reply.message:
            print(f"{bot.name}> {reply.message}")
        if reply.should_exit:
            return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
