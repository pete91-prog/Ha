from __future__ import annotations

import json
import os
from pathlib import Path


class MemoryStore:
    """Simple JSON-backed storage for the bot's long-term memory."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, str] = {}
        self._load()

    @classmethod
    def from_path(cls, raw_path: str | None = None) -> "MemoryStore":
        configured_path = raw_path or os.environ.get("HA_BOT_MEMORY_PATH")
        if configured_path:
            return cls(Path(configured_path).expanduser())
        return cls(Path.home() / ".ha-bot-memory.json")

    def _load(self) -> None:
        if not self.path.exists():
            return

        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid memory file: {self.path}") from exc

        if not isinstance(payload, dict):
            raise ValueError("Memory file must contain a JSON object.")

        self._data = {str(key): str(value) for key, value in payload.items()}

    def _save(self) -> None:
        self.path.write_text(
            json.dumps(self._data, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def remember(self, key: str, value: str) -> None:
        self._data[key] = value
        self._save()

    def recall(self, key: str) -> str | None:
        return self._data.get(key)

    def forget(self, key: str) -> bool:
        if key not in self._data:
            return False
        del self._data[key]
        self._save()
        return True

    def items(self) -> list[tuple[str, str]]:
        return sorted(self._data.items())
