from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bot.bot import Bot
from bot.storage import JsonStorage


class BotTests(unittest.TestCase):
    def _make_bot(self, temp_dir: str) -> Bot:
        storage = JsonStorage(str(Path(temp_dir) / "state.json"))
        return Bot(storage=storage)

    def test_help_command(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            bot = self._make_bot(temp_dir)
            response = bot.respond("/help")
            self.assertIn("Commands:", response)
            self.assertIn("/add <todo>", response)

    def test_add_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            bot = self._make_bot(temp_dir)
            added = bot.respond("/add Write tests")
            listed = bot.respond("/list")
            self.assertIn("Added todo #1", added)
            self.assertIn("[ ] 1: Write tests", listed)

    def test_done_and_delete(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            bot = self._make_bot(temp_dir)
            bot.respond("/add Task one")
            done = bot.respond("/done 1")
            listed = bot.respond("/list")
            deleted = bot.respond("/delete 1")
            self.assertEqual("Marked todo #1 as done.", done)
            self.assertIn("[x] 1: Task one", listed)
            self.assertEqual("Deleted todo #1.", deleted)

    def test_name_persists(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state.json"
            bot = Bot(storage=JsonStorage(str(state_path)))
            bot.respond("/name Alex")
            new_bot = Bot(storage=JsonStorage(str(state_path)))
            hello = new_bot.respond("hello")
            self.assertIn("Alex", hello)


if __name__ == "__main__":
    unittest.main()
