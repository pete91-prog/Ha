"""Minimal Telegram bot: /start, /help, /echo, and replies to plain text."""

from __future__ import annotations

import logging
import os
import sys

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message:
        await update.effective_message.reply_text(
            "Hi. I am a starter bot. Try /help, /echo <text>, or send me any message."
        )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message:
        await update.effective_message.reply_text(
            "Commands:\n"
            "/start — welcome\n"
            "/help — this message\n"
            "/echo <text> — repeat text\n\n"
            "Any other message gets a short echo reply."
        )


async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_message:
        return
    text = " ".join(context.args) if context.args else ""
    if not text.strip():
        await update.effective_message.reply_text("Usage: /echo hello world")
        return
    await update.effective_message.reply_text(text)


async def reply_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_message or update.effective_message.text is None:
        return
    await update.effective_message.reply_text(
        f"You said: {update.effective_message.text}"
    )


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        logger.error("Set TELEGRAM_BOT_TOKEN (see .env.example).")
        sys.exit(1)

    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_cmd))
    application.add_handler(CommandHandler("echo", echo))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply_text))

    logger.info("Bot is running. Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
