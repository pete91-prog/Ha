"""Storage helpers for persistent bot data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class JsonStorage:
    """Tiny JSON file storage with safe defaults."""

    def __init__(self, path: Path):
        self.path = path

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"todos": []}
        try:
            raw = self.path.read_text(encoding="utf-8")
            if not raw.strip():
                return {"todos": []}
            data = json.loads(raw)
        except (json.JSONDecodeError, OSError):
            return {"todos": []}
        if not isinstance(data, dict):
            return {"todos": []}
        if "todos" not in data or not isinstance(data["todos"], list):
            data["todos"] = []
        return data

    def save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
