from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import random
import tempfile
import unittest

from ha_bot.bot import HaBot


def fixed_clock() -> datetime:
    return datetime(2026, 4, 11, 15, 30, tzinfo=timezone.utc)


class HaBotTests(unittest.TestCase):
    def build_bot(self, state_file: Path) -> HaBot:
        return HaBot(
            state_file=state_file,
            rng=random.Random(7),
            clock=fixed_clock,
        )

    def test_help_lists_core_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bot = self.build_bot(Path(tmp_dir) / "state.json")

            reply = bot.handle("/help")

            self.assertIn("/todo add <task>", reply.text)
            self.assertIn("/setname <name>", reply.text)
            self.assertIn("/roll <count>d<sides>", reply.text)

    def test_name_is_saved_between_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            state_file = Path(tmp_dir) / "state.json"
            first = self.build_bot(state_file)

            response = first.handle("my name is Sam")
            self.assertIn("Sam", response.text)

            second = self.build_bot(state_file)
            self.assertEqual("You're Sam.", second.handle("/whoami").text)

    def test_todo_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bot = self.build_bot(Path(tmp_dir) / "state.json")

            self.assertEqual("Added todo #1: Buy milk", bot.handle("/todo add Buy milk").text)

            listing = bot.handle("show my todos").text
            self.assertIn("1. [ ] Buy milk", listing)

            self.assertEqual("Marked todo #1 as done.", bot.handle("/todo done 1").text)
            self.assertIn("1. [x] Buy milk", bot.handle("/todo list").text)

            self.assertEqual(
                "Removed todo #1: Buy milk",
                bot.handle("/todo remove 1").text,
            )
            self.assertEqual("Your todo list is empty.", bot.handle("/todo list").text)

    def test_roll_and_time_commands_return_expected_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bot = self.build_bot(Path(tmp_dir) / "state.json")

            roll = bot.handle("/roll 2d6").text
            self.assertRegex(roll, r"^Rolled 2d6: \d, \d \(total \d+\)$")

            time_reply = bot.handle("/time").text
            self.assertIn("Saturday, April 11, 2026", time_reply)
            self.assertIn("15:30", time_reply)

    def test_freeform_aliases_work(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bot = self.build_bot(Path(tmp_dir) / "state.json")

            self.assertIn("Hello", bot.handle("hello").text)
            self.assertEqual("Added todo #1: Write docs", bot.handle("add todo Write docs").text)
            self.assertIn("1. [ ] Write docs", bot.handle("list todos").text)


if __name__ == "__main__":
    unittest.main()
