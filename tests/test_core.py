from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ha_bot.core import HaBot
from ha_bot.store import MemoryStore


class HaBotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.memory_path = Path(self.temp_dir.name) / "memory.json"
        self.store = MemoryStore(self.memory_path)
        self.bot = HaBot(store=self.store, name="Tester")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_remember_and_recall(self) -> None:
        remember_reply = self.bot.respond("/remember favorite_snack=pretzels")
        recall_reply = self.bot.respond("/recall favorite_snack")

        self.assertEqual(remember_reply.message, "I'll remember 'favorite_snack'.")
        self.assertEqual(recall_reply.message, "favorite_snack: pretzels")

    def test_list_omits_internal_keys(self) -> None:
        self.bot.respond("/remember project=Ha")
        list_reply = self.bot.respond("/list")

        self.assertIn("- project: Ha", list_reply.message)
        self.assertNotIn("_bot_name", list_reply.message)

    def test_setname_persists_name(self) -> None:
        self.bot.respond("/setname Harper")
        new_bot = HaBot(store=MemoryStore(self.memory_path))

        self.assertEqual(new_bot.name, "Harper")

    def test_calc_supports_basic_arithmetic(self) -> None:
        reply = self.bot.respond("/calc (3 + 5) * 2")
        self.assertEqual(reply.message, "Result: 16")

    def test_calc_rejects_unsafe_expressions(self) -> None:
        reply = self.bot.respond("/calc __import__('os').system('echo nope')")
        self.assertIn("I couldn't calculate that", reply.message)


if __name__ == "__main__":
    unittest.main()
