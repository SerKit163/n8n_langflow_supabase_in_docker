FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8084

# Запуск API и бота в одном контейнере
CMD ["sh", "-c", "python start_web_admin.py & python main.py"]
