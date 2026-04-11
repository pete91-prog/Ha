"""Core command bot engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, UTC
from pathlib import Path
from typing import Callable

from bot.storage import JsonStorage


@dataclass
class CommandResponse:
    message: str
    should_exit: bool = False


class Bot:
    """Simple slash-command bot."""

    def __init__(
        self,
        storage_path: Path = Path("data/todos.json"),
        now_provider: Callable[[], datetime] | None = None,
    ):
        self.storage = JsonStorage(storage_path)
        self._now_provider = now_provider or (lambda: datetime.now(UTC))
        self.commands: dict[str, Callable[[list[str]], CommandResponse]] = {
            "/help": self._cmd_help,
            "/echo": self._cmd_echo,
            "/time": self._cmd_time,
            "/calc": self._cmd_calc,
            "/todo": self._cmd_todo,
            "/quit": self._cmd_quit,
        }

    def handle_message(self, text: str) -> CommandResponse:
        clean = text.strip()
        if not clean:
            return CommandResponse("Please enter a command. Try /help.")
        if not clean.startswith("/"):
            return CommandResponse(
                "I accept slash commands only. Try /help for available commands."
            )

        parts = clean.split()
        command = parts[0].lower()
        args = parts[1:]
        handler = self.commands.get(command)
        if handler is None:
            return CommandResponse(f"Unknown command: {command}. Try /help.")
        return handler(args)

    def _cmd_help(self, _args: list[str]) -> CommandResponse:
        return CommandResponse(
            "\n".join(
                [
                    "Available commands:",
                    "  /help                      Show this help message",
                    "  /echo <text>               Repeat text back",
                    "  /time                      Show current UTC time",
                    "  /calc <a> <op> <b>         Basic math (+, -, *, /)",
                    "  /todo add <task>           Add a todo",
                    "  /todo list                 List todos",
                    "  /todo done <index>         Mark todo as done",
                    "  /todo remove <index>       Remove todo",
                    "  /quit                      Exit the bot",
                ]
            )
        )

    def _cmd_echo(self, args: list[str]) -> CommandResponse:
        if not args:
            return CommandResponse("Usage: /echo <text>")
        return CommandResponse(" ".join(args))

    def _cmd_time(self, _args: list[str]) -> CommandResponse:
        now = self._now_provider().astimezone(UTC)
        return CommandResponse(now.strftime("UTC time: %Y-%m-%d %H:%M:%S"))

    def _cmd_calc(self, args: list[str]) -> CommandResponse:
        if len(args) != 3:
            return CommandResponse("Usage: /calc <a> <op> <b>")
        left_raw, op, right_raw = args
        try:
            left = float(left_raw)
            right = float(right_raw)
        except ValueError:
            return CommandResponse("Both numbers must be valid numeric values.")

        operations = {
            "+": lambda a, b: a + b,
            "-": lambda a, b: a - b,
            "*": lambda a, b: a * b,
            "/": lambda a, b: a / b,
        }
        if op not in operations:
            return CommandResponse("Operator must be one of +, -, *, /.")
        if op == "/" and right == 0:
            return CommandResponse("Cannot divide by zero.")

        result = operations[op](left, right)
        if result.is_integer():
            return CommandResponse(f"Result: {int(result)}")
        return CommandResponse(f"Result: {result}")

    def _cmd_todo(self, args: list[str]) -> CommandResponse:
        if not args:
            return CommandResponse(
                "Usage: /todo <add|list|done|remove> [arguments]"
            )
        action = args[0].lower()
        if action == "add":
            return self._todo_add(args[1:])
        if action == "list":
            return self._todo_list()
        if action == "done":
            return self._todo_done(args[1:])
        if action == "remove":
            return self._todo_remove(args[1:])
        return CommandResponse("Unknown /todo action. Use add, list, done, or remove.")

    def _todo_add(self, args: list[str]) -> CommandResponse:
        if not args:
            return CommandResponse("Usage: /todo add <task>")
        task = " ".join(args).strip()
        if not task:
            return CommandResponse("Task cannot be empty.")
        data = self.storage.load()
        data["todos"].append({"task": task, "done": False})
        self.storage.save(data)
        return CommandResponse(f"Added todo #{len(data['todos'])}: {task}")

    def _todo_list(self) -> CommandResponse:
        data = self.storage.load()
        todos = data["todos"]
        if not todos:
            return CommandResponse("No todos yet.")
        lines = []
        for idx, item in enumerate(todos, start=1):
            marker = "x" if item.get("done") else " "
            lines.append(f"{idx}. [{marker}] {item.get('task', '')}")
        return CommandResponse("\n".join(lines))

    def _todo_done(self, args: list[str]) -> CommandResponse:
        if len(args) != 1:
            return CommandResponse("Usage: /todo done <index>")
        index = self._parse_index(args[0])
        if index is None:
            return CommandResponse("Index must be a positive integer.")
        data = self.storage.load()
        todos = data["todos"]
        if index > len(todos):
            return CommandResponse("Todo index out of range.")
        todos[index - 1]["done"] = True
        self.storage.save(data)
        return CommandResponse(f"Marked todo #{index} as done.")

    def _todo_remove(self, args: list[str]) -> CommandResponse:
        if len(args) != 1:
            return CommandResponse("Usage: /todo remove <index>")
        index = self._parse_index(args[0])
        if index is None:
            return CommandResponse("Index must be a positive integer.")
        data = self.storage.load()
        todos = data["todos"]
        if index > len(todos):
            return CommandResponse("Todo index out of range.")
        removed = todos.pop(index - 1)
        self.storage.save(data)
        return CommandResponse(f"Removed todo #{index}: {removed.get('task', '')}")

    @staticmethod
    def _parse_index(raw: str) -> int | None:
        try:
            value = int(raw)
        except ValueError:
            return None
        if value <= 0:
            return None
        return value

    @staticmethod
    def _cmd_quit(_args: list[str]) -> CommandResponse:
        return CommandResponse("Bye!", should_exit=True)
