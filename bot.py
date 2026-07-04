"""
Xitoy tili ustozi — Telegram bot.
Lin Laoshi (林老师): noldan boshlab, avto/ehtiyot qism savdosi uchun xitoy tili.

Ishga tushirish:
    pip install -r requirements.txt
    # .env faylini to'ldiring (TELEGRAM_BOT_TOKEN va bitta LLM kaliti)
    python bot.py
"""

import os
import asyncio
import logging

from dotenv import load_dotenv
from telegram import Update, constants
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

import llm
import storage
from prompts import SYSTEM_PROMPT, MODE_DIRECTIVES, WELCOME, HELP

load_dotenv()

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO
)
log = logging.getLogger("tutor")

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_LIMIT = 4000  # Telegram xabar uzunligi chegarasi (4096) dan xavfsiz pastroq


# ---------- Yordamchi funksiyalar ----------------------------------

async def _ask_tutor(chat_id: int, user_text: str) -> str:
    """Suhbat tarixini yuklab, ustozdan javob oladi va tarixni saqlaydi."""
    history = storage.get_history(chat_id)
    history.append({"role": "user", "content": user_text})

    # llm.chat sinxron — event loop'ni bloklamaslik uchun alohida oqimda chaqiramiz
    try:
        answer = await asyncio.to_thread(llm.chat, history, SYSTEM_PROMPT)
    except Exception as e:  # noqa: BLE001
        log.exception("LLM xatosi")
        return (
            "Kechirasiz, hozir miyamda kichik nosozlik bo'ldi 😅\n"
            f"(Texnik: {e})\nBir ozdan keyin qayta urinib ko'ring."
        )

    history.append({"role": "assistant", "content": answer})
    storage.save_history(chat_id, history)
    return answer


async def _send_long(update: Update, text: str):
    """Uzun matnni bo'laklab yuboradi (Telegram chegarasi uchun)."""
    for i in range(0, len(text), TG_LIMIT):
        chunk = text[i : i + TG_LIMIT]
        try:
            await update.message.reply_text(
                chunk, parse_mode=constants.ParseMode.MARKDOWN
            )
        except Exception:
            # Markdown buzilsa — oddiy matn sifatida yuboramiz
            await update.message.reply_text(chunk)


async def _typing(context: ContextTypes.DEFAULT_TYPE, chat_id: int):
    try:
        await context.bot.send_chat_action(chat_id, constants.ChatAction.TYPING)
    except Exception:
        pass


# ---------- Buyruqlar ----------------------------------------------

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME, parse_mode=constants.ParseMode.MARKDOWN)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP, parse_mode=constants.ParseMode.MARKDOWN)


async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    storage.reset(update.effective_chat.id)
    await update.message.reply_text(
        "Hammasi tozalandi ✅ Biz yana noldan boshlaymiz.\n/dars bosing! 加油！"
    )


async def _run_mode(update: Update, context: ContextTypes.DEFAULT_TYPE, mode: str):
    chat_id = update.effective_chat.id
    await _typing(context, chat_id)
    answer = await _ask_tutor(chat_id, MODE_DIRECTIVES[mode])
    await _send_long(update, answer)


async def cmd_dars(update, context):
    await _run_mode(update, context, "dars")


async def cmd_suhbat(update, context):
    await _run_mode(update, context, "suhbat")


async def cmd_soz(update, context):
    await _run_mode(update, context, "soz")


async def cmd_test(update, context):
    await _run_mode(update, context, "test")


# ---------- Oddiy matnli xabarlar ----------------------------------

async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = update.message.text or ""
    await _typing(context, chat_id)
    answer = await _ask_tutor(chat_id, text)
    await _send_long(update, answer)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    log.error("Handler xatosi: %s", context.error)


# ---------- Ishga tushirish ----------------------------------------

def main():
    if not TELEGRAM_TOKEN:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN topilmadi! .env faylига @BotFather bergan tokenni yozing."
        )

    storage.init_db()
    backend = llm.detect_backend()
    log.info("LLM backend: %s", backend)

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler(["help", "yordam"], cmd_help))
    app.add_handler(CommandHandler(["reset", "qayta"], cmd_reset))
    app.add_handler(CommandHandler("dars", cmd_dars))
    app.add_handler(CommandHandler("suhbat", cmd_suhbat))
    app.add_handler(CommandHandler(["soz", "so'z"], cmd_soz))
    app.add_handler(CommandHandler("test", cmd_test))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.add_error_handler(on_error)

    log.info("Bot ishga tushdi. Telegram'da botingizga /start yozing.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
