"""Tests for the simple command bot."""

import unittest

from bot import SafeEvaluator, SimpleBot


class SafeEvaluatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.evaluator = SafeEvaluator()

    def test_evaluates_basic_expression(self) -> None:
        self.assertEqual(self.evaluator.evaluate("1 + 2 * 3"), 7)

    def test_rejects_unsafe_expression(self) -> None:
        with self.assertRaises(ValueError):
            self.evaluator.evaluate("__import__('os').system('echo hi')")


class SimpleBotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bot = SimpleBot()

    def test_help_command(self) -> None:
        response = self.bot.respond("/help")
        self.assertIn("Commands:", response.text)
        self.assertFalse(response.should_exit)

    def test_calc_command(self) -> None:
        response = self.bot.respond("/calc (10 + 2) / 4")
        self.assertEqual(response.text, "Result: 3")

    def test_exit_command(self) -> None:
        response = self.bot.respond("/exit")
        self.assertEqual(response.text, "Goodbye!")
        self.assertTrue(response.should_exit)

    def test_unknown_message(self) -> None:
        response = self.bot.respond("something random")
        self.assertIn("did not understand", response.text)


if __name__ == "__main__":
    unittest.main()
