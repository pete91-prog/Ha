"""State management for Ha Bot."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class TodoItem:
    """A single todo item remembered by the bot."""

    id: int
    text: str
    done: bool = False

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TodoItem":
        todo_id = payload.get("id")
        text = payload.get("text")
        if not isinstance(todo_id, int) or todo_id < 1:
            raise ValueError("Todo item id must be a positive integer.")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Todo item text must be a non-empty string.")
        return cls(
            id=todo_id,
            text=text.strip(),
            done=bool(payload.get("done", False)),
        )


@dataclass(slots=True)
class BotState:
    """Persisted user-facing bot state."""

    name: str | None = None
    next_todo_id: int = 1
    todos: list[TodoItem] = field(default_factory=list)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "BotState":
        todos: list[TodoItem] = []
        for item in payload.get("todos", []):
            if not isinstance(item, dict):
                continue
            try:
                todos.append(TodoItem.from_dict(item))
            except ValueError:
                continue

        highest_id = max((todo.id for todo in todos), default=0)

        raw_next_todo_id = payload.get("next_todo_id", highest_id + 1)
        try:
            next_todo_id = int(raw_next_todo_id)
        except (TypeError, ValueError):
            next_todo_id = highest_id + 1
        next_todo_id = max(next_todo_id, highest_id + 1)

        raw_name = payload.get("name")
        name = str(raw_name).strip() or None if raw_name is not None else None
        return cls(name=name, next_todo_id=next_todo_id, todos=todos)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "next_todo_id": self.next_todo_id,
            "todos": [asdict(todo) for todo in self.todos],
        }


class StateStore:
    """Loads and saves bot state from a JSON file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> BotState:
        if not self.path.exists():
            return BotState()

        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return BotState()

        if not isinstance(payload, dict):
            return BotState()

        return BotState.from_dict(payload)

    def save(self, state: BotState) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(state.to_dict(), indent=2) + "\n",
            encoding="utf-8",
        )
