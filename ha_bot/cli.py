"""Command-line interface for Ha Bot."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from .bot import HaBot


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run Ha Bot in your terminal.")
    parser.add_argument(
        "--state-file",
        default=".ha_bot_state.json",
        help="Path to the JSON file used for remembered state.",
    )
    parser.add_argument(
        "message",
        nargs="*",
        help="Optional one-shot message to send instead of starting the interactive shell.",
    )
    return parser


def render_reply(text: str) -> str:
    return "ha> " + text.replace("\n", "\nha> ")


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    bot = HaBot(state_file=args.state_file)

    if args.message:
        reply = bot.handle(" ".join(args.message))
        print(reply.text)
        return 0

    print("Ha Bot is ready. Type /help for commands, or /quit to exit.")

    while True:
        try:
            message = input("you> ")
        except (EOFError, KeyboardInterrupt):
            print("\nha> Bye! Your memory and todos are saved.")
            return 0

        reply = bot.handle(message)
        print(render_reply(reply.text))
        if reply.should_exit:
            return 0
