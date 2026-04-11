from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from bot.engine import Bot


def make_bot(tmp_path: Path) -> Bot:
    return Bot(storage_path=tmp_path / "todos.json")


def test_help_lists_commands(tmp_path: Path) -> None:
    bot = make_bot(tmp_path)
    response = bot.handle_message("/help")
    assert "Available commands:" in response.message
    assert "/todo add <task>" in response.message


def test_echo_command(tmp_path: Path) -> None:
    bot = make_bot(tmp_path)
    response = bot.handle_message("/echo hello world")
    assert response.message == "hello world"


def test_time_command_uses_provider(tmp_path: Path) -> None:
    fixed = datetime(2026, 4, 11, 9, 30, 0, tzinfo=UTC)
    bot = Bot(storage_path=tmp_path / "todos.json", now_provider=lambda: fixed)
    response = bot.handle_message("/time")
    assert response.message == "UTC time: 2026-04-11 09:30:00"


def test_calc_handles_math(tmp_path: Path) -> None:
    bot = make_bot(tmp_path)
    assert bot.handle_message("/calc 2 + 2").message == "Result: 4"
    assert bot.handle_message("/calc 3 / 2").message == "Result: 1.5"


def test_calc_divide_by_zero(tmp_path: Path) -> None:
    bot = make_bot(tmp_path)
    response = bot.handle_message("/calc 3 / 0")
    assert response.message == "Cannot divide by zero."


def test_todo_add_list_done_remove(tmp_path: Path) -> None:
    bot = make_bot(tmp_path)
    assert bot.handle_message("/todo list").message == "No todos yet."
    assert bot.handle_message("/todo add write tests").message == "Added todo #1: write tests"
    assert bot.handle_message("/todo add deploy bot").message == "Added todo #2: deploy bot"
    listing = bot.handle_message("/todo list").message
    assert listing == "1. [ ] write tests\n2. [ ] deploy bot"

    done = bot.handle_message("/todo done 1")
    assert done.message == "Marked todo #1 as done."
    listing = bot.handle_message("/todo list").message
    assert listing == "1. [x] write tests\n2. [ ] deploy bot"

    removed = bot.handle_message("/todo remove 2")
    assert removed.message == "Removed todo #2: deploy bot"
    assert bot.handle_message("/todo list").message == "1. [x] write tests"


def test_invalid_and_unknown_commands(tmp_path: Path) -> None:
    bot = make_bot(tmp_path)
    assert bot.handle_message("").message == "Please enter a command. Try /help."
    assert (
        bot.handle_message("hello").message
        == "I accept slash commands only. Try /help for available commands."
    )
    assert bot.handle_message("/unknown").message == "Unknown command: /unknown. Try /help."


def test_quit_command_sets_exit(tmp_path: Path) -> None:
    bot = make_bot(tmp_path)
    response = bot.handle_message("/quit")
    assert response.message == "Bye!"
    assert response.should_exit is True
