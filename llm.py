"""
LLM backend qatlami — botning "miyasi".
Kalitlarga qarab avtomatik tanlaydi (yuqoridan pastga):
  1. ANTHROPIC_API_KEY -> Claude (pullik, sifatli)
  2. OPENAI_API_KEY    -> OpenAI GPT (pullik)
  3. GEMINI_API_KEY    -> Google Gemini (BEPUL, kartasiz, bulutda ishlaydi)  ✅
  4. GROQ_API_KEY      -> Groq (BEPUL, tez, Llama/Qwen)
  5. Hech biri yo'q    -> Ollama (lokal, kalitsiz, faqat o'z kompyuterда)
"""

import os
import json
import urllib.request
import urllib.error


OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")

# Gemini va Groq — OpenAI bilan mos (OpenAI SDK orqali ishlaymiz)
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def detect_backend() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("GEMINI_API_KEY"):
        return "gemini"
    if os.environ.get("GROQ_API_KEY"):
        return "groq"
    return "ollama"


def chat(messages: list, system: str = "", backend: str | None = None) -> str:
    """
    messages: [{"role": "user|assistant", "content": "..."}]
    system:   tizim ko'rsatmasi (ustozning xarakteri)
    """
    backend = backend or detect_backend()
    if backend == "anthropic":
        return _chat_anthropic(messages, system)
    if backend == "openai":
        return _chat_openai_compatible(
            messages, system,
            api_key=os.environ["OPENAI_API_KEY"],
            base_url=os.environ.get("OPENAI_BASE_URL"),  # None -> rasmiy OpenAI
            model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        )
    if backend == "gemini":
        return _chat_openai_compatible(
            messages, system,
            api_key=os.environ["GEMINI_API_KEY"],
            base_url=GEMINI_BASE_URL,
            model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
        )
    if backend == "groq":
        return _chat_openai_compatible(
            messages, system,
            api_key=os.environ["GROQ_API_KEY"],
            base_url=GROQ_BASE_URL,
            model=os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
        )
    return _chat_ollama(messages, system)


# --- Anthropic (Claude) ---------------------------------------------
def _chat_anthropic(messages: list, system: str) -> str:
    try:
        import anthropic
    except ImportError:
        raise RuntimeError("`pip install anthropic` qiling.")
    client = anthropic.Anthropic()
    resp = client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5"),
        max_tokens=1600,
        temperature=0.5,
        system=system,
        messages=messages,
    )
    return resp.content[0].text


# --- OpenAI-mos backendlar (OpenAI / Gemini / Groq) -----------------
def _chat_openai_compatible(messages, system, api_key, base_url, model) -> str:
    try:
        from openai import OpenAI
    except ImportError:
        raise RuntimeError("`pip install openai` qiling.")
    client = OpenAI(api_key=api_key, base_url=base_url)
    full = ([{"role": "system", "content": system}] if system else []) + messages
    resp = client.chat.completions.create(
        model=model,
        messages=full,
        temperature=0.5,
    )
    return resp.choices[0].message.content


# --- Ollama (lokal, kalitsiz, bepul) --------------------------------
def _chat_ollama(messages: list, system: str) -> str:
    full = ([{"role": "system", "content": system}] if system else []) + messages
    payload = {
        "model": OLLAMA_MODEL,
        "messages": full,
        "stream": False,
        "options": {"temperature": 0.5},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            result = json.loads(resp.read().decode())
        if "error" in result:
            raise RuntimeError(
                f"Ollama xatosi: {result['error']}\n"
                f"Modelni yuklang: ollama pull {OLLAMA_MODEL}"
            )
        return result["message"]["content"]
    except urllib.error.URLError:
        raise RuntimeError(
            "Ollama'ga ulanib bo'lmadi. https://ollama.com dan o'rnating va "
            f"`ollama pull {OLLAMA_MODEL}` qiling."
        )
