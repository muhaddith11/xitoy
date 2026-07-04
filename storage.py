"""
Suhbat tarixi xotirasi — ikkita backendda ishlaydi:
  - Upstash Redis (REST) — Vercel/bulut uchun (env: UPSTASH_REDIS_REST_URL/TOKEN
    yoki Vercel KV: KV_REST_API_URL/TOKEN)
  - SQLite fayli — lokal kompyuter uchun (kalit bo'lmasa avtomatik)

Har foydalanuvchi tarixi bitta JSON ro'yxat sifatida saqlanadi.
"""

import os
import json
import time
import sqlite3
import urllib.request
import urllib.error

MAX_HISTORY = 24  # token/xarajatni nazorat qilish uchun oxirgi N ta xabar
DB_PATH = os.environ.get("DB_PATH", "tutor.db")


# ---------- Backend tanlash --------------------------------------------

def _redis_creds():
    url = os.environ.get("UPSTASH_REDIS_REST_URL") or os.environ.get("KV_REST_API_URL")
    tok = os.environ.get("UPSTASH_REDIS_REST_TOKEN") or os.environ.get("KV_REST_API_TOKEN")
    if url and tok:
        return url.rstrip("/"), tok
    return None


def _redis(cmd: list):
    url, tok = _redis_creds()
    data = json.dumps(cmd).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode()).get("result")


# ---------- Umumiy API -------------------------------------------------

def init_db():
    """Faqat SQLite backendida jadval yaratadi."""
    if _redis_creds():
        return
    with sqlite3.connect(DB_PATH) as c:
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute(
            "CREATE TABLE IF NOT EXISTS kv (chat_id INTEGER PRIMARY KEY, data TEXT)"
        )


def get_history(chat_id: int) -> list:
    """Foydalanuvchi suhbat tarixini [{'role','content'}, ...] ko'rinishida qaytaradi."""
    if _redis_creds():
        raw = _redis(["GET", f"hist:{chat_id}"])
        return json.loads(raw) if raw else []
    init_db()
    with sqlite3.connect(DB_PATH) as c:
        row = c.execute("SELECT data FROM kv WHERE chat_id=?", (chat_id,)).fetchone()
    return json.loads(row[0]) if row else []


def save_history(chat_id: int, messages: list):
    """Tarixni saqlaydi (oxirgi MAX_HISTORY tasi qoladi)."""
    messages = messages[-MAX_HISTORY:]
    blob = json.dumps(messages, ensure_ascii=False)
    if _redis_creds():
        _redis(["SET", f"hist:{chat_id}", blob])
        return
    init_db()
    with sqlite3.connect(DB_PATH) as c:
        c.execute(
            "INSERT INTO kv(chat_id, data) VALUES(?,?) "
            "ON CONFLICT(chat_id) DO UPDATE SET data=excluded.data",
            (chat_id, blob),
        )


def reset(chat_id: int):
    if _redis_creds():
        _redis(["DEL", f"hist:{chat_id}"])
        return
    init_db()
    with sqlite3.connect(DB_PATH) as c:
        c.execute("DELETE FROM kv WHERE chat_id=?", (chat_id,))


def mark_update_seen(update_id) -> bool:
    """
    Vercel webhook takror yuborishidan himoya.
    Yangi update bo'lsa True, allaqachon ko'rilgan bo'lsa False qaytaradi.
    (Faqat Redis backendida; SQLite/lokal polling'da takror bo'lmaydi.)
    """
    if not _redis_creds():
        return True
    res = _redis(["SET", f"upd:{update_id}", "1", "NX", "EX", "3600"])
    return res == "OK"
