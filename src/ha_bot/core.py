from __future__ import annotations

import ast
import operator
from dataclasses import dataclass
from datetime import datetime

from .store import MemoryStore


@dataclass(frozen=True)
class BotReply:
    message: str
    should_exit: bool = False


class SafeCalculator(ast.NodeVisitor):
    """Evaluate a narrow subset of arithmetic expressions."""

    _binary_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
    }
    _unary_operators = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def visit_Expression(self, node: ast.Expression) -> float:
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> float:
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numbers are allowed in /calc.")

    def visit_BinOp(self, node: ast.BinOp) -> float:
        operator_type = type(node.op)
        if operator_type not in self._binary_operators:
            raise ValueError("Only basic arithmetic is allowed in /calc.")
        left = self.visit(node.left)
        right = self.visit(node.right)
        return self._binary_operators[operator_type](left, right)

    def visit_UnaryOp(self, node: ast.UnaryOp) -> float:
        operator_type = type(node.op)
        if operator_type not in self._unary_operators:
            raise ValueError("Only + and - unary operators are allowed in /calc.")
        return self._unary_operators[operator_type](self.visit(node.operand))

    def generic_visit(self, node: ast.AST) -> float:
        raise ValueError("Only basic arithmetic is allowed in /calc.")


class HaBot:
    """Small assistant bot with a few built-in commands."""

    def __init__(self, store: MemoryStore, name: str | None = None) -> None:
        self.store = store
        self.name = name or self.store.recall("_bot_name") or "Ha"
        if not self.store.recall("_bot_name"):
            self.store.remember("_bot_name", self.name)

    def respond(self, message: str) -> BotReply:
        text = message.strip()
        if not text:
            return BotReply("Say something and I'll do my best to help.")

        lowered = text.lower()
        if lowered in {"/quit", "/exit", "quit", "exit"}:
            return BotReply("See you next time.", should_exit=True)

        if text.startswith("/"):
            return self._handle_command(text)

        if lowered.startswith("remember "):
            return self._remember(text[9:])
        if lowered.startswith("recall "):
            return self._recall(text[7:])
        if lowered in {"hi", "hello", "hey"}:
            return BotReply(f"Hi! I'm {self.name}. Try /help to see what I can do.")
        if "thank" in lowered:
            return BotReply("Happy to help.")
        if lowered in {"who are you", "what are you"}:
            return BotReply(
                f"I'm {self.name}, a small command-line bot with memory and utility commands."
            )

        return BotReply(
            "I'm ready for commands like /remember, /recall, /calc, /time, or /help."
        )

    def _handle_command(self, message: str) -> BotReply:
        parts = message.split(maxsplit=1)
        command = parts[0].lower()
        argument = parts[1].strip() if len(parts) > 1 else ""

        if command == "/help":
            return BotReply(
                "\n".join(
                    [
                        "Commands:",
                        "/help - show this message",
                        "/setname NAME - change the bot's name",
                        "/remember KEY=VALUE - store a note",
                        "/recall KEY - fetch a stored note",
                        "/forget KEY - delete a stored note",
                        "/list - list saved notes",
                        "/time - show the current local time",
                        "/calc EXPRESSION - evaluate simple arithmetic",
                        "/quit - exit the bot",
                    ]
                )
            )

        if command == "/setname":
            if not argument:
                return BotReply("Usage: /setname NAME")
            self.name = argument
            self.store.remember("_bot_name", self.name)
            return BotReply(f"Got it. My name is now {self.name}.")

        if command == "/remember":
            return self._remember(argument)

        if command == "/recall":
            return self._recall(argument)

        if command == "/forget":
            if not argument:
                return BotReply("Usage: /forget KEY")
            if self.store.forget(argument):
                return BotReply(f"I forgot '{argument}'.")
            return BotReply(f"I don't have anything stored for '{argument}'.")

        if command == "/list":
            items = [(key, value) for key, value in self.store.items() if not key.startswith("_")]
            if not items:
                return BotReply("I don't have any saved notes yet.")
            lines = [f"- {key}: {value}" for key, value in items]
            return BotReply("Saved notes:\n" + "\n".join(lines))

        if command == "/time":
            return BotReply(f"Current local time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if command == "/calc":
            if not argument:
                return BotReply("Usage: /calc EXPRESSION")
            try:
                tree = ast.parse(argument, mode="eval")
                result = SafeCalculator().visit(tree)
            except (SyntaxError, ValueError, ZeroDivisionError) as exc:
                return BotReply(f"I couldn't calculate that: {exc}")
            return BotReply(f"Result: {result}")

        return BotReply("Unknown command. Try /help.")

    def _remember(self, content: str) -> BotReply:
        text = content.strip()
        if "=" in text:
            key, value = (part.strip() for part in text.split("=", maxsplit=1))
        else:
            pieces = text.split(maxsplit=1)
            if len(pieces) != 2:
                return BotReply("Usage: /remember KEY=VALUE")
            key, value = pieces[0], pieces[1]

        if not key or not value:
            return BotReply("Usage: /remember KEY=VALUE")

        self.store.remember(key, value)
        return BotReply(f"I'll remember '{key}'.")

    def _recall(self, key: str) -> BotReply:
        lookup_key = key.strip()
        if not lookup_key:
            return BotReply("Usage: /recall KEY")
        value = self.store.recall(lookup_key)
        if value is None:
            return BotReply(f"I don't know anything about '{lookup_key}' yet.")
        return BotReply(f"{lookup_key}: {value}")
