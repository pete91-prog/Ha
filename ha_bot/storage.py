from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def default_state() -> dict[str, Any]:
    return {
        "memory": {},
        "todos": [],
        "next_todo_id": 1,
    }


class StateStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return default_state()

        raw = self.path.read_text(encoding="utf-8").strip()
        if not raw:
            return default_state()

        data = json.loads(raw)
        state = default_state()
        if isinstance(data, dict):
            memory = data.get("memory", {})
            todos = data.get("todos", [])
            next_todo_id = data.get("next_todo_id", 1)

            if isinstance(memory, dict):
                state["memory"] = memory
            if isinstance(todos, list):
                state["todos"] = todos
            if isinstance(next_todo_id, int) and next_todo_id > 0:
                state["next_todo_id"] = next_todo_id

        return state

    def save(self, state: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(state, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
