# 🀄 Lin Laoshi — Xitoy tili ustozi (Telegram bot)

Noldan boshlab, **avto va ehtiyot qism savdosi** uchun xitoy tilini o'rgatadigan
shaxsiy Telegram ustoz. Barcha izohlar **o'zbekcha**, har bir so'z
`汉字 — [pinyin] — o'zbekcha` ko'rinishida. Maqsad — xitoylik ta'minotchilar bilan
**erkin gaplasha olish**.

---

## Botning imkoniyatlari

| Buyruq | Nima qiladi |
|--------|-------------|
| `/start` | Tanishuv va yo'riqnoma |
| `/dars` | Kunlik dars (asosiy rejim, ~1 soat) |
| `/suhbat` | Ta'minotchi bilan rol-o'yin (gapirish mashqi) |
| `/soz` | 5 ta yangi so'z (avto sohasi) |
| `/test` | Bilimni tekshirish |
| `/qayta` | Hammasini noldan boshlash |
| `/yordam` | Yordam |

Oddiy xabar yozsangiz ham ustoz javob beradi. Suhbat tarixi saqlanadi —
bot qayta ishga tushsa ham, dars qoldirgan joydan davom etadi.

---

## 1-qadam: Telegram bot tokenini olish (2 daqiqa)

1. Telegram'da **@BotFather** ni oching.
2. `/newbot` yozing.
3. Botga nom bering (masalan: `Asia Auto Xitoy Ustoz`).
4. Username bering (masalan: `asia_auto_xitoy_bot` — `bot` bilan tugashi shart).
5. BotFather sizga **token** beradi, masalan:
   `8123456789:AAH...`. Uni saqlab qo'ying.

## 2-qadam: "Miya" uchun API kaliti

Bot javoblarini sun'iy intellekt yozadi. Bittasini tanlang:

- **Google Gemini (BEPUL, tavsiya)** — https://aistudio.google.com/apikey → *Create API key*.
  Karta kerak emas, bulutda ishlaydi, xitoy tilini yaxshi biladi. Kuniga 1 soatga limit yetadi.
- **Groq (BEPUL)** — https://console.groq.com/keys → tez, Llama/Qwen modellari.
- **Claude (pullik, eng sifatli)** — https://console.anthropic.com → *Create Key* (bir necha $).
- **Ollama (bepul, faqat o'z kompyuteringizda)** — [ollama.com](https://ollama.com),
  `ollama pull qwen2.5:7b`. Bulutda ishlamaydi (RAM yetmaydi).

---

## 2 yo'l bor

### 🅰️ Tez sinash — o'z kompyuteringizda

```bash
cd chinese-tutor-bot
copy .env.example .env        # keyin .env ni ochib to'ldiring
pip install -r requirements-local.txt
python bot.py
```

Windows'da soddaroq: **`run.bat`** faylini ikki marta bosing (o'zi hammasini o'rnatadi).

Terminalda `Bot ishga tushdi` chiqsa — Telegram'da botingizni ochib `/start` yozing. ✅

> Bu holatda bot faqat kompyuteringiz yoniq turganda ishlaydi.

### 🅱️ Doimiy 24/7 bepul bulut — Vercel (webhook)

Vercel bepul (`Hobby`) rejasi kartasiz, uxlab qolmaydi. Bot webhook orqali ishlaydi
va suhbat tarixini bepul Upstash Redis (Vercel KV) da saqlaydi.

**1. Kodni GitHub'ga joylang**
   - `chinese-tutor-bot` **ichidagi** fayllarni repo ildiziga yuklang
     (`api/`, `llm.py`, `prompts.py`, `storage.py`, `requirements.txt`, `vercel.json` ...).
   - `.env` YUKLANMAYDI (`.gitignore` da) — sirlar himoyalangan.

**2. Vercel'ga import qiling**
   - https://vercel.com → GitHub bilan kiring → *Add New → Project* → repongizni *Import*.
   - Framework: *Other* (o'zi aniqlaydi). *Deploy* bosing.

**3. Bepul xotira (Vercel KV) ulang**
   - Loyiha → *Storage* → *Create Database* → **KV (Upstash Redis)** → *Free*.
   - Loyihaga *Connect* qiling — `KV_REST_API_URL` va `KV_REST_API_TOKEN` avtomatik qo'shiladi.

**4. Environment variables qo'shing** (loyiha → *Settings → Environment Variables*):
   ```
   TELEGRAM_BOT_TOKEN = 8123...:AAH...
   GEMINI_API_KEY     = AIza...
   GEMINI_MODEL       = gemini-2.5-flash
   WEBHOOK_SECRET     = asiaauto2026   (o'zingiz o'ylab toping)
   ```
   So'ng *Deployments → Redeploy* (yangi o'zgaruvchilar kuchga kirishi uchun).

**5. Webhook'ni ulang** — brauzerda bir marta oching (SECRET ni o'zingiznikiga almashtiring):
   ```
   https://<loyiha>.vercel.app/api/index?setup=asiaauto2026
   ```
   `✅ Webhook: ...` chiqsa — tayyor! Telegram'da botga `/start` yozing. 🎉

> **Eslatma:** Vercel'da Ollama ishlamaydi (serverless), shuning uchun **Gemini** (bepul)
> yoki Claude/OpenAI kaliti kerak. Xizmat shartlari o'zgarsa — yordam kerak bo'lsa ayting.

---

## Sozlashni o'zgartirish

- Ustozning uslubi, qoidalari — `prompts.py` faylida (`SYSTEM_PROMPT`).
- Rejim ko'rsatmalari — `prompts.py` dagi `MODE_DIRECTIVES`.
- Xotira uzunligi (xarajatga ta'sir qiladi) — `storage.py` dagi `MAX_HISTORY`.

## Xavfsizlik

- `.env` fayl va API kalitlaringizni **hech kimga bermang**, GitHub'ga yuklamang.
- Token oshkor bo'lsa — @BotFather'da `/revoke` qilib yangisini oling.

祝你成功！ — [zhù nǐ chénggōng] — Muvaffaqiyat tilayman! 🚗🀄
