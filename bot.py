"""A simple interactive command bot."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import ast
import operator
import re


@dataclass(frozen=True)
class BotReply:
    """A response message with optional exit signal."""

    text: str
    should_exit: bool = False


class SafeEvaluator:
    """Evaluates arithmetic expressions using a constrained AST."""

    _binary_ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _unary_ops = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def evaluate(self, expression: str) -> float | int:
        """Safely evaluate a numeric expression."""
        parsed = ast.parse(expression, mode="eval")
        return self._eval_node(parsed.body)

    def _eval_node(self, node: ast.AST) -> float | int:
        if isinstance(node, ast.BinOp) and type(node.op) in self._binary_ops:
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            return self._binary_ops[type(node.op)](left, right)

        if isinstance(node, ast.UnaryOp) and type(node.op) in self._unary_ops:
            operand = self._eval_node(node.operand)
            return self._unary_ops[type(node.op)](operand)

        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value

        raise ValueError("Unsupported expression")


class SimpleBot:
    """Rule-based command bot."""

    def __init__(self) -> None:
        self.evaluator = SafeEvaluator()

    def respond(self, message: str) -> BotReply:
        raw = message.strip()
        lowered = raw.lower()

        if not raw:
            return BotReply("Please type something. Use /help to see commands.")

        if lowered in {"/quit", "/exit"}:
            return BotReply("Goodbye!", should_exit=True)

        if lowered == "/help":
            return BotReply(
                "\n".join(
                    [
                        "Commands:",
                        "  /help            Show this help message",
                        "  /time            Show current local time",
                        "  /echo <text>     Repeat your text",
                        "  /calc <expr>     Evaluate arithmetic expression",
                        "  /exit            Exit the bot",
                    ]
                )
            )

        if lowered == "/time":
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return BotReply(f"Current local time: {now}")

        if lowered.startswith("/echo"):
            echoed = raw[5:].strip()
            if not echoed:
                return BotReply("Usage: /echo <text>")
            return BotReply(echoed)

        if lowered.startswith("/calc"):
            expression = raw[5:].strip()
            if not expression:
                return BotReply("Usage: /calc <expression>")
            try:
                result = self.evaluator.evaluate(expression)
            except ZeroDivisionError:
                return BotReply("Error: division by zero.")
            except (SyntaxError, ValueError):
                return BotReply("Error: invalid expression.")

            if isinstance(result, float) and result.is_integer():
                result = int(result)
            return BotReply(f"Result: {result}")

        if re.search(r"\b(hello|hi|hey)\b", lowered):
            return BotReply("Hello! Try /help to see what I can do.")

        if "how are you" in lowered:
            return BotReply("I am running smoothly. Thanks for asking.")

        return BotReply("I did not understand that. Use /help for available commands.")


def main() -> None:
    bot = SimpleBot()
    print("Simple Bot started. Type /help for commands.")
    while True:
        try:
            user_input = input("you> ")
        except (EOFError, KeyboardInterrupt):
            print("\nbot> Goodbye!")
            break

        reply = bot.respond(user_input)
        print(f"bot> {reply.text}")
        if reply.should_exit:
            break


if __name__ == "__main__":
    main()
