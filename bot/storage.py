"""Storage layer for the CLI bot."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class TodoItem:
    """Represents one todo in the bot state."""

    id: int
    text: str
    done: bool = False


@dataclass
class BotState:
    """Persisted bot state."""

    username: str = "friend"
    next_id: int = 1
    todos: list[TodoItem] | None = None

    def __post_init__(self) -> None:
        if self.todos is None:
            self.todos = []


class JsonStorage:
    """Save and load bot state as JSON."""

    def __init__(self, path: str = "bot_state.json") -> None:
        self.path = Path(path)

    def load(self) -> BotState:
        if not self.path.exists():
            return BotState()

        raw = json.loads(self.path.read_text(encoding="utf-8"))
        todos = [TodoItem(**todo) for todo in raw.get("todos", [])]
        return BotState(
            username=raw.get("username", "friend"),
            next_id=raw.get("next_id", 1),
            todos=todos,
        )

    def save(self, state: BotState) -> None:
        payload = {
            "username": state.username,
            "next_id": state.next_id,
            "todos": [asdict(todo) for todo in state.todos or []],
        }
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
