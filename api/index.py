"""
Vercel serverless webhook — Telegram xabarlarini shu funksiya qabul qiladi.
(Lokal ishlashda `bot.py` polling ishlatadi; Vercel'da esa shu fayl webhook.)

Sozlash:
  Deploy'dan keyin brauzerda bir marta oching:
    https://<loyiha>.vercel.app/api/index?setup=<WEBHOOK_SECRET>
  Bu Telegram webhook'ini avtomatik ulaydi.
"""

import os
import sys
import json
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Ildizdagi umumiy modullarni import qilish uchun yo'l qo'shamiz
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import llm  # noqa: E402
import storage  # noqa: E402
from prompts import SYSTEM_PROMPT, MODE_DIRECTIVES, WELCOME, HELP  # noqa: E402

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
SECRET = os.environ.get("WEBHOOK_SECRET", "").strip()
TG_CHUNK = 4000


# ---------- Telegram API yordamchilari ---------------------------------

def tg(method: str, payload: dict) -> dict:
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode() or "{}")
        except Exception:
            return {"ok": False}


def send_message(chat_id: int, text: str):
    for i in range(0, len(text), TG_CHUNK):
        chunk = text[i : i + TG_CHUNK]
        res = tg("sendMessage", {
            "chat_id": chat_id, "text": chunk, "parse_mode": "Markdown"
        })
        if not res.get("ok"):  # Markdown buzilgan bo'lsa — oddiy matn
            tg("sendMessage", {"chat_id": chat_id, "text": chunk})


# ---------- Ustoz mantiqi ----------------------------------------------

def ask_tutor(chat_id: int, user_text: str) -> str:
    history = storage.get_history(chat_id)
    history.append({"role": "user", "content": user_text})
    try:
        answer = llm.chat(history, SYSTEM_PROMPT)
    except Exception as e:  # noqa: BLE001
        return (
            "Kechirasiz, hozir miyamda kichik nosozlik bo'ldi 😅\n"
            f"(Texnik: {e})"
        )
    history.append({"role": "assistant", "content": answer})
    storage.save_history(chat_id, history)
    return answer


def route(chat_id: int, text: str) -> str:
    if text.startswith("/"):
        cmd = text[1:].split()[0].split("@")[0].lower()
        if cmd == "start":
            return WELCOME
        if cmd in ("help", "yordam"):
            return HELP
        if cmd in ("reset", "qayta"):
            storage.reset(chat_id)
            return "Hammasi tozalandi ✅ Biz yana noldan boshlaymiz.\n/dars bosing! 加油！"
        if cmd in ("soz", "so'z"):
            return ask_tutor(chat_id, MODE_DIRECTIVES["soz"])
        if cmd in MODE_DIRECTIVES:  # dars, suhbat, test
            return ask_tutor(chat_id, MODE_DIRECTIVES[cmd])
    return ask_tutor(chat_id, text)


def handle_update(update: dict):
    uid = update.get("update_id")
    if uid is not None and not storage.mark_update_seen(uid):
        return  # takror yuborilgan — e'tiborsiz qoldiramiz
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return
    chat_id = msg["chat"]["id"]
    text = msg.get("text", "")
    if not text:
        send_message(chat_id, "Hozircha faqat matnli xabarlarni tushunaman 🙂")
        return
    tg("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    send_message(chat_id, route(chat_id, text))


def set_webhook() -> str:
    base = (
        os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")
        or os.environ.get("VERCEL_URL")
    )
    if not base:
        return "VERCEL_URL topilmadi (Vercel'da ishga tushiring)."
    hook = f"https://{base}/api/index"
    payload = {"url": hook, "allowed_updates": ["message"]}
    if SECRET:
        payload["secret_token"] = SECRET
    res = tg("setWebhook", payload)
    ok = "✅" if res.get("ok") else "❌"
    return f"{ok} Webhook: {hook}\nTelegram: {json.dumps(res, ensure_ascii=False)}"


# ---------- Vercel handler ---------------------------------------------

class handler(BaseHTTPRequestHandler):
    def _reply(self, code: int, text: str):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode("utf-8"))

    def do_POST(self):
        # Telegram maxfiy sarlavhasini tekshiramiz
        if SECRET and self.headers.get("X-Telegram-Bot-Api-Secret-Token") != SECRET:
            self._reply(401, "unauthorized")
            return
        try:
            length = int(self.headers.get("content-length", 0) or 0)
            body = self.rfile.read(length) if length else b"{}"
            handle_update(json.loads(body.decode() or "{}"))
        except Exception as e:  # noqa: BLE001
            print("Webhook xatosi:", e)
        self._reply(200, "ok")

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        setup = (q.get("setup") or [""])[0]
        if setup and SECRET and setup == SECRET:
            self._reply(200, set_webhook())
            return
        self._reply(200, "Lin Laoshi (林老师) bot ishlayapti ✅")
