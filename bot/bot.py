"""Main chatbot logic."""

from __future__ import annotations

import random
from datetime import datetime

from .storage import BotState, JsonStorage, TodoItem


class Bot:
    """A simple command-driven assistant."""

    def __init__(self, storage: JsonStorage | None = None) -> None:
        self.storage = storage or JsonStorage()
        self.state = self.storage.load()

    def respond(self, message: str) -> str:
        text = message.strip()
        if not text:
            return "Say something and I will help."

        if text.startswith("/"):
            return self._handle_command(text)

        return self._chat_response(text)

    def _chat_response(self, text: str) -> str:
        lowered = text.lower()
        if "hello" in lowered or "hi" in lowered:
            return f"Hey {self.state.username}! Type /help to see what I can do."
        if "your name" in lowered:
            return "I am your local CLI bot."
        if "thanks" in lowered:
            return "You are welcome."
        return "I did not fully get that. Try /help."

    def _handle_command(self, command_line: str) -> str:
        command, _, rest = command_line.partition(" ")
        arg = rest.strip()

        if command == "/help":
            return (
                "Commands:\n"
                "/help - show this help\n"
                "/name <value> - set your name\n"
                "/time - current local time\n"
                "/joke - random short joke\n"
                "/add <todo> - add todo item\n"
                "/list - list todo items\n"
                "/done <id> - mark todo done\n"
                "/delete <id> - delete todo item\n"
                "/quit - exit bot"
            )
        if command == "/name":
            if not arg:
                return "Usage: /name <value>"
            self.state.username = arg
            self.storage.save(self.state)
            return f"Nice to meet you, {arg}."
        if command == "/time":
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return f"Current time: {now}"
        if command == "/joke":
            return random.choice(
                [
                    "Why do programmers confuse Halloween and Christmas? Because OCT 31 == DEC 25.",
                    "I told my computer I needed a break, and it said: no problem, I will go to sleep.",
                    "There are 10 kinds of people: those who understand binary and those who do not.",
                ]
            )
        if command == "/add":
            if not arg:
                return "Usage: /add <todo>"
            todo = TodoItem(id=self.state.next_id, text=arg, done=False)
            self.state.next_id += 1
            self.state.todos.append(todo)
            self.storage.save(self.state)
            return f"Added todo #{todo.id}: {todo.text}"
        if command == "/list":
            if not self.state.todos:
                return "No todos yet."
            lines = ["Your todos:"]
            for todo in self.state.todos:
                marker = "x" if todo.done else " "
                lines.append(f"[{marker}] {todo.id}: {todo.text}")
            return "\n".join(lines)
        if command == "/done":
            return self._mark_done(arg)
        if command == "/delete":
            return self._delete(arg)
        if command == "/quit":
            return "quit"
        return "Unknown command. Try /help."

    def _mark_done(self, arg: str) -> str:
        if not arg.isdigit():
            return "Usage: /done <id>"
        target = int(arg)
        for todo in self.state.todos:
            if todo.id == target:
                todo.done = True
                self.storage.save(self.state)
                return f"Marked todo #{target} as done."
        return f"Todo #{target} not found."

    def _delete(self, arg: str) -> str:
        if not arg.isdigit():
            return "Usage: /delete <id>"
        target = int(arg)
        original_count = len(self.state.todos)
        self.state.todos = [todo for todo in self.state.todos if todo.id != target]
        if len(self.state.todos) == original_count:
            return f"Todo #{target} not found."
        self.storage.save(self.state)
        return f"Deleted todo #{target}."
