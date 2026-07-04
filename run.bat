@echo off
REM Windows'da botni ishga tushirish uchun shu faylni ikki marta bosing
cd /d "%~dp0"
if not exist ".venv" (
    echo Birinchi ishga tushirish: virtual muhit yaratilmoqda...
    python -m venv .venv
    call .venv\Scripts\activate
    pip install -r requirements-local.txt
) else (
    call .venv\Scripts\activate
)
python bot.py
pause
