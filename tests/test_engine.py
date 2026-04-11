from __future__ import annotations

import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from ha_bot.engine import BotEngine
from ha_bot.storage import StateStore


class BotEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.state_path = Path(self.tempdir.name) / "state.json"
        clock = lambda: datetime(2026, 4, 11, 14, 30, 0, tzinfo=timezone.utc)
        self.bot = BotEngine(StateStore(self.state_path), clock=clock)

    def test_memory_persists_between_calls(self) -> None:
        response = self.bot.handle("remember name = Cursor")
        self.assertEqual("Okay, I will remember `name`.", response)

        recall = self.bot.handle("recall name")
        self.assertEqual("`name` = Cursor", recall)

        fresh_bot = BotEngine(StateStore(self.state_path))
        persisted = fresh_bot.handle("recall name")
        self.assertEqual("`name` = Cursor", persisted)

    def test_todo_lifecycle(self) -> None:
        add_response = self.bot.handle("todo add ship the bot")
        self.assertEqual("Added task #1: ship the bot", add_response)

        listing = self.bot.handle("todo list")
        self.assertIn("[ ] #1 ship the bot", listing)

        done_response = self.bot.handle("todo done 1")
        self.assertEqual("Marked task #1 complete.", done_response)

        updated_listing = self.bot.handle("todo list")
        self.assertIn("[x] #1 ship the bot", updated_listing)

        remove_response = self.bot.handle("todo remove 1")
        self.assertEqual("Removed task #1.", remove_response)
        self.assertEqual("Your todo list is empty.", self.bot.handle("todo list"))

    def test_date_and_status_responses(self) -> None:
        self.assertEqual("Today is 2026-04-11.", self.bot.handle("date"))
        self.assertEqual(
            "I remember 0 thing(s) and you have 0 open task(s).",
            self.bot.handle("status"),
        )


if __name__ == "__main__":
    unittest.main()
