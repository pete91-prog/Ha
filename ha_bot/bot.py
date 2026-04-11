"""Core bot logic for Ha Bot."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import random
import re

from .state import StateStore, TodoItem

Clock = Callable[[], datetime]

HELP_TEXT = """Here are the commands I know:
  /help                 Show this help message
  /setname <name>       Save your name for future chats
  /whoami               Show the name I remember
  /todo add <task>      Add a task to your todo list
  /todo list            Show all todo items
  /todo done <id>       Mark a todo item as complete
  /todo remove <id>     Remove a todo item
  /time                 Show the current time
  /quote                Share a motivational quote
  /joke                 Tell a quick joke
  /roll <count>d<sides> Roll dice, like /roll 2d6
  /quit                 Exit the bot

You can also say things like:
  my name is Sam
  add todo buy milk
  show my todos
  what's my name
"""

QUOTES = [
    "Small steps still move the project forward.",
    "Consistency beats intensity when you're building something real.",
    "Ship the useful thing, then improve it with feedback.",
    "A clear next step can be more powerful than a perfect plan.",
]

JOKES = [
    "Why do programmers love dark mode? Because light attracts bugs.",
    "I told my backlog we should spend more time together. It said, 'Maybe next sprint.'",
    "Why did the bot get promoted? It kept taking initiative without looping forever.",
    "I tried to write a joke about UDP, but I'm not sure anyone got it.",
]


@dataclass(slots=True)
class BotReply:
    """A single bot response."""

    text: str
    should_exit: bool = False


class HaBot:
    """A simple terminal bot with persistent state."""

    def __init__(
        self,
        state_file: str | Path = ".ha_bot_state.json",
        *,
        rng: random.Random | None = None,
        clock: Clock | None = None,
    ) -> None:
        self.store = StateStore(state_file)
        self.state = self.store.load()
        self.rng = rng or random.Random()
        self.clock = clock or self._default_clock

    def handle(self, message: str) -> BotReply:
        """Handle a user message and return the bot response."""
        text = " ".join(message.strip().split())
        if not text:
            return BotReply("Say something or type /help to see what I can do.")

        if text.startswith("/"):
            return self._handle_command(text)

        return self._handle_freeform(text)

    def _handle_command(self, text: str) -> BotReply:
        command, _, arguments = text.partition(" ")
        command = command.lower()
        arguments = arguments.strip()

        if command in {"/help", "/?"}:
            return BotReply(HELP_TEXT)
        if command == "/setname":
            return self._set_name(arguments)
        if command == "/whoami":
            return self._whoami()
        if command == "/todo":
            return self._handle_todo(arguments)
        if command == "/time":
            return BotReply(self._format_time())
        if command == "/quote":
            return BotReply(self.rng.choice(QUOTES))
        if command == "/joke":
            return BotReply(self.rng.choice(JOKES))
        if command == "/roll":
            return self._roll(arguments)
        if command in {"/quit", "/exit"}:
            return BotReply("Bye! Your memory and todos are saved.", should_exit=True)

        return BotReply(f"I don't know {command}. Try /help for the full command list.")

    def _handle_freeform(self, text: str) -> BotReply:
        lowered = text.lower()

        name_match = re.fullmatch(r"my name is ([a-zA-Z][a-zA-Z '\-]{0,39})", text, re.IGNORECASE)
        if name_match:
            return self._set_name(name_match.group(1))

        add_todo_match = re.fullmatch(r"(?:add|create)\s+(?:a\s+)?todo\s+(.+)", text, re.IGNORECASE)
        if add_todo_match:
            return self._add_todo(add_todo_match.group(1))

        complete_match = re.fullmatch(
            r"(?:complete|finish|done)\s+todo\s+(\d+)",
            lowered,
        )
        if complete_match:
            return self._complete_todo(int(complete_match.group(1)))

        if lowered in {"show my todos", "show todos", "list my todos", "list todos"}:
            return self._list_todos()

        if lowered in {"what's my name", "what is my name", "who am i"}:
            return self._whoami()

        if re.search(r"\b(hi|hello|hey)\b", lowered):
            name = f", {self.state.name}" if self.state.name else ""
            return BotReply(f"Hello{name}! Try /help to see everything I can do.")

        if "time" in lowered and len(lowered.split()) <= 6:
            return BotReply(self._format_time())

        if "joke" in lowered:
            return BotReply(self.rng.choice(JOKES))

        if "quote" in lowered or "motivate" in lowered:
            return BotReply(self.rng.choice(QUOTES))

        return BotReply(
            "I'm a small starter bot, so I may need a clearer instruction. "
            "Try /help, say 'my name is Sam', or tell me to 'add todo buy milk'."
        )

    def _handle_todo(self, arguments: str) -> BotReply:
        if not arguments:
            return BotReply(
                "Usage: /todo add <task> | /todo list | /todo done <id> | /todo remove <id>"
            )

        action, _, rest = arguments.partition(" ")
        action = action.lower()
        rest = rest.strip()

        if action == "add":
            return self._add_todo(rest)
        if action == "list":
            return self._list_todos()
        if action == "done":
            return self._complete_todo_from_text(rest)
        if action == "remove":
            return self._remove_todo_from_text(rest)

        return BotReply(
            f"I don't know how to run '/todo {action}'. Use add, list, done, or remove."
        )

    def _set_name(self, raw_name: str) -> BotReply:
        name = " ".join(raw_name.strip().split())
        if not name:
            return BotReply("Tell me a name to remember, for example: /setname Sam")

        if len(name) > 40:
            return BotReply("Please keep the name to 40 characters or fewer.")

        self.state.name = name
        self._save_state()
        return BotReply(f"Nice to meet you, {name}. I'll remember that.")

    def _whoami(self) -> BotReply:
        if self.state.name:
            return BotReply(f"You're {self.state.name}.")
        return BotReply("I don't know your name yet. Use /setname <name> or say 'my name is ...'.")

    def _add_todo(self, text: str) -> BotReply:
        task = " ".join(text.strip().split())
        if not task:
            return BotReply("Tell me what to add, for example: /todo add Buy milk")

        todo = TodoItem(id=self.state.next_todo_id, text=task)
        self.state.todos.append(todo)
        self.state.next_todo_id += 1
        self._save_state()
        return BotReply(f"Added todo #{todo.id}: {todo.text}")

    def _list_todos(self) -> BotReply:
        if not self.state.todos:
            return BotReply("Your todo list is empty.")

        lines = ["Your todos:"]
        for todo in self.state.todos:
            marker = "x" if todo.done else " "
            lines.append(f"  {todo.id}. [{marker}] {todo.text}")
        return BotReply("\n".join(lines))

    def _complete_todo_from_text(self, text: str) -> BotReply:
        if not text.isdigit():
            return BotReply("Tell me which todo to finish, for example: /todo done 2")
        return self._complete_todo(int(text))

    def _complete_todo(self, todo_id: int) -> BotReply:
        todo = self._find_todo(todo_id)
        if todo is None:
            return BotReply(f"I couldn't find todo #{todo_id}.")
        if todo.done:
            return BotReply(f"Todo #{todo_id} is already done.")

        todo.done = True
        self._save_state()
        return BotReply(f"Marked todo #{todo_id} as done.")

    def _remove_todo_from_text(self, text: str) -> BotReply:
        if not text.isdigit():
            return BotReply("Tell me which todo to remove, for example: /todo remove 2")
        return self._remove_todo(int(text))

    def _remove_todo(self, todo_id: int) -> BotReply:
        todo = self._find_todo(todo_id)
        if todo is None:
            return BotReply(f"I couldn't find todo #{todo_id}.")

        self.state.todos = [item for item in self.state.todos if item.id != todo_id]
        self._save_state()
        return BotReply(f"Removed todo #{todo_id}: {todo.text}")

    def _roll(self, expression: str) -> BotReply:
        if not expression:
            return BotReply("Usage: /roll <count>d<sides>, for example: /roll 2d6")

        match = re.fullmatch(r"(\d{1,2})d(\d{1,4})", expression.lower())
        if not match:
            return BotReply("Use dice notation like /roll 2d6 or /roll 1d20.")

        count = int(match.group(1))
        sides = int(match.group(2))
        if not 1 <= count <= 20 or not 2 <= sides <= 1000:
            return BotReply("Keep rolls between 1d2 and 20d1000.")

        rolls = [self.rng.randint(1, sides) for _ in range(count)]
        rendered = ", ".join(str(value) for value in rolls)
        return BotReply(f"Rolled {count}d{sides}: {rendered} (total {sum(rolls)})")

    def _find_todo(self, todo_id: int) -> TodoItem | None:
        return next((todo for todo in self.state.todos if todo.id == todo_id), None)

    def _format_time(self) -> str:
        now = self.clock()
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        local_now = now.astimezone()
        return local_now.strftime("It's %A, %B %d, %Y at %H:%M %Z.")

    @staticmethod
    def _default_clock() -> datetime:
        return datetime.now(timezone.utc)

    def _save_state(self) -> None:
        self.store.save(self.state)
