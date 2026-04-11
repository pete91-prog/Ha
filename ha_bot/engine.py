from __future__ import annotations

import re
from datetime import datetime
from typing import Callable

from .storage import StateStore

HELP_TEXT = """Commands:
- help
- about
- status
- remember <key> = <value>
- recall <key>
- forget <key>
- memory list
- todo add <task>
- todo list
- todo done <id>
- todo remove <id>
- time
- date
- bye
"""


class BotEngine:
    def __init__(
        self,
        store: StateStore,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.store = store
        self.clock = clock or (lambda: datetime.now().astimezone())

    def handle(self, message: str) -> str:
        cleaned = " ".join(message.strip().split())
        if not cleaned:
            return "Please say something. Try `help` to see what I can do."

        lowered = cleaned.lower()

        if lowered in {"help", "/help", "what can you do"}:
            return HELP_TEXT.strip()

        if lowered in {"about", "/about"}:
            return (
                "I'm Ha Bot, a local assistant with persistent memory and a small "
                "task manager."
            )

        if lowered == "status":
            state = self.store.load()
            memory_count = len(state["memory"])
            open_todos = sum(1 for item in state["todos"] if not item["done"])
            return (
                f"I remember {memory_count} thing(s) and you have "
                f"{open_todos} open task(s)."
            )

        if lowered in {"hi", "hello", "hey"}:
            return "Hi! I can chat a bit, remember facts, and manage your todo list."

        if lowered in {"thanks", "thank you"}:
            return "You're welcome."

        if lowered in {"bye", "exit", "quit"}:
            return "Bye! Your saved memory and tasks will be here next time."

        if lowered == "time":
            return f"It is {self.clock().strftime('%H:%M:%S %Z')}."

        if lowered == "date":
            return f"Today is {self.clock().strftime('%Y-%m-%d')}."

        if lowered == "memory list":
            state = self.store.load()
            memory = state["memory"]
            if not memory:
                return "I am not storing anything yet."
            pairs = [f"- {key}: {value}" for key, value in sorted(memory.items())]
            return "Here is what I remember:\n" + "\n".join(pairs)

        remember_match = re.fullmatch(r"remember\s+([a-zA-Z0-9_-]+)\s*=\s*(.+)", cleaned, re.I)
        if remember_match:
            key = remember_match.group(1).lower()
            value = remember_match.group(2).strip()
            state = self.store.load()
            state["memory"][key] = value
            self.store.save(state)
            return f"Okay, I will remember `{key}`."

        recall_match = re.fullmatch(r"recall\s+([a-zA-Z0-9_-]+)", cleaned, re.I)
        if recall_match:
            key = recall_match.group(1).lower()
            state = self.store.load()
            memory = state["memory"]
            if key not in memory:
                return f"I do not have anything saved for `{key}`."
            return f"`{key}` = {memory[key]}"

        forget_match = re.fullmatch(r"forget\s+([a-zA-Z0-9_-]+)", cleaned, re.I)
        if forget_match:
            key = forget_match.group(1).lower()
            state = self.store.load()
            if key not in state["memory"]:
                return f"I was not storing `{key}`."
            del state["memory"][key]
            self.store.save(state)
            return f"Forgot `{key}`."

        todo_add_match = re.fullmatch(r"todo\s+add\s+(.+)", cleaned, re.I)
        if todo_add_match:
            task = todo_add_match.group(1).strip()
            state = self.store.load()
            task_id = state["next_todo_id"]
            state["todos"].append({"id": task_id, "task": task, "done": False})
            state["next_todo_id"] += 1
            self.store.save(state)
            return f"Added task #{task_id}: {task}"

        if lowered == "todo list":
            state = self.store.load()
            todos = state["todos"]
            if not todos:
                return "Your todo list is empty."
            lines = []
            for item in todos:
                marker = "x" if item["done"] else " "
                lines.append(f"[{marker}] #{item['id']} {item['task']}")
            return "Todo list:\n" + "\n".join(lines)

        todo_done_match = re.fullmatch(r"todo\s+done\s+(\d+)", cleaned, re.I)
        if todo_done_match:
            task_id = int(todo_done_match.group(1))
            state = self.store.load()
            item = self._find_todo(state["todos"], task_id)
            if item is None:
                return f"I could not find task #{task_id}."
            item["done"] = True
            self.store.save(state)
            return f"Marked task #{task_id} complete."

        todo_remove_match = re.fullmatch(r"todo\s+remove\s+(\d+)", cleaned, re.I)
        if todo_remove_match:
            task_id = int(todo_remove_match.group(1))
            state = self.store.load()
            todos = state["todos"]
            item = self._find_todo(todos, task_id)
            if item is None:
                return f"I could not find task #{task_id}."
            state["todos"] = [entry for entry in todos if entry["id"] != task_id]
            self.store.save(state)
            return f"Removed task #{task_id}."

        return (
            "I am not sure how to help with that yet. Try `help`, "
            "`remember favorite_color = blue`, or `todo add ship the bot`."
        )

    @staticmethod
    def _find_todo(todos: list[dict[str, object]], task_id: int) -> dict[str, object] | None:
        for item in todos:
            if item.get("id") == task_id:
                return item
        return None
