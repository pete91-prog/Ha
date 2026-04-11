"""CLI entrypoint for the bot."""

from __future__ import annotations

from bot import Bot


def run() -> None:
    bot = Bot()
    print("CLI Bot is running. Type /help for commands, /quit to exit.")
    while True:
        user_input = input("> ")
        reply = bot.respond(user_input)
        if reply == "quit":
            print("Bye.")
            break
        print(reply)


if __name__ == "__main__":
    run()
