"""CLI entrypoint for the simple bot."""

from __future__ import annotations

from bot.engine import Bot


def run() -> None:
    bot = Bot()
    print("Simple Bot is running. Type /help for commands.")
    while True:
        try:
            user_input = input("> ")
        except EOFError:
            print("\nBye!")
            break
        response = bot.handle_message(user_input)
        print(response.message)
        if response.should_exit:
            break


if __name__ == "__main__":
    run()
