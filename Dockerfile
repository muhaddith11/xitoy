FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Bot polling rejimida ishlaydi — port ochish shart emas
CMD ["python", "bot.py"]
