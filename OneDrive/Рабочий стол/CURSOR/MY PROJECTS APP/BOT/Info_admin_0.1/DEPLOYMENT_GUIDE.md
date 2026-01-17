# 🚀 Руководство по развертыванию Info Bot

## 📋 Обзор архитектуры

Info Bot состоит из трех компонентов:

1. **🤖 Telegram Bot** - основной интерфейс для пользователей
2. **🌐 Web Panel** - веб-админка для управления
3. **📱 Mobile App** - мобильное приложение для админов

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Telegram Bot  │    │   Web Panel     │    │   Mobile App    │
│                 │    │                 │    │                 │
│ • Только контент│    │ • Управление    │    │ • Управление    │
│ • Навигация     │    │ • Аналитика     │    │ • Быстрый доступ│
│ • Избранное     │    │ • Настройки     │    │ • Уведомления   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Database      │
                    │                 │
                    │ • SQLite/PostgreSQL
                    │ • API endpoints │
                    └─────────────────┘
```

## 🛠️ Требования

### Минимальные требования:
- **Python 3.8+**
- **RAM**: 512 MB
- **Диск**: 1 GB свободного места
- **Сеть**: Доступ к интернету

### Рекомендуемые требования:
- **Python 3.10+**
- **RAM**: 2 GB
- **Диск**: 5 GB свободного места
- **ОС**: Ubuntu 20.04+ / Windows 10+ / macOS 10.15+

## 📦 Установка

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd Info_admin_0.1
```

### 2. Создание виртуального окружения

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка переменных окружения

Создайте файл `.env`:

```env
# Telegram Bot
TELEGRAM_TOKEN=your_bot_token_here
ADMIN_TELEGRAM_IDS=123456789,987654321

# Database
DATABASE_URL=sqlite+aiosqlite:///./info_bot.db

# Web Panel
WEB_PANEL_PORT=8084
WEB_PANEL_HOST=0.0.0.0

# Mobile App
MOBILE_APP_PORT=8083
MOBILE_APP_HOST=0.0.0.0
```

## 🚀 Запуск

### Локальная разработка

```bash
# Терминал 1 - Telegram Bot
python main.py

# Терминал 2 - Web Panel
python start_admin_panel.py

# Терминал 3 - Mobile App
python src/info_bot/mobile_app/admin_mobile_app.py
```

### Продакшн развертывание

#### Вариант 1: Docker (Рекомендуется)

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8083 8084

CMD ["python", "main.py"]
```

```bash
# Сборка и запуск
docker build -t info-bot .
docker run -d -p 8083:8083 -p 8084:8084 --env-file .env info-bot
```

#### Вариант 2: Systemd (Linux)

```ini
# /etc/systemd/system/info-bot.service
[Unit]
Description=Info Bot Service
After=network.target

[Service]
Type=simple
User=info-bot
WorkingDirectory=/opt/info-bot
Environment=PATH=/opt/info-bot/venv/bin
ExecStart=/opt/info-bot/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Активация сервиса
sudo systemctl enable info-bot
sudo systemctl start info-bot
```

#### Вариант 3: PM2 (Node.js процесс-менеджер)

```bash
# Установка PM2
npm install -g pm2

# Создание ecosystem файла
cat > ecosystem.config.js << EOF
module.exports = {
  apps: [{
    name: 'info-bot',
    script: 'main.py',
    interpreter: 'python',
    env: {
      NODE_ENV: 'production'
    }
  }]
}
EOF

# Запуск
pm2 start ecosystem.config.js
pm2 save
pm2 startup
```

## 🌐 Настройка веб-сервера

### Nginx (Рекомендуется)

```nginx
# /etc/nginx/sites-available/info-bot
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass https://your-domain.example;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /mobile {
        proxy_pass https://your-domain.example:8083;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
# Активация конфигурации
sudo ln -s /etc/nginx/sites-available/info-bot /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Apache

```apache
# /etc/apache2/sites-available/info-bot.conf
<VirtualHost *:80>
    ServerName your-domain.com
    
    ProxyPreserveHost On
    ProxyPass / https://your-domain.example/
    ProxyPassReverse / https://your-domain.example/
    
    ProxyPass /mobile https://your-domain.example:8083/
    ProxyPassReverse /mobile https://your-domain.example:8083/
</VirtualHost>
```

## 🔒 SSL/HTTPS настройка

### Let's Encrypt (Бесплатно)

```bash
# Установка Certbot
sudo apt install certbot python3-certbot-nginx

# Получение сертификата
sudo certbot --nginx -d your-domain.com

# Автообновление
sudo crontab -e
# Добавить: 0 12 * * * /usr/bin/certbot renew --quiet
```

## 📊 Мониторинг

### Логирование

```python
# Настройка логирования в main.py
import logging
from logging.handlers import RotatingFileHandler

# Создание логгера
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Файловый хендлер
file_handler = RotatingFileHandler(
    'logs/info_bot.log',
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5
)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))
logger.addHandler(file_handler)
```

### Мониторинг процессов

```bash
# Проверка статуса
systemctl status info-bot

# Просмотр логов
journalctl -u info-bot -f

# Мониторинг ресурсов
htop
```

## 🔧 Настройка базы данных

### SQLite (По умолчанию)

```python
# Автоматически создается при первом запуске
DATABASE_URL = "sqlite+aiosqlite:///./info_bot.db"
```

### PostgreSQL (Продакшн)

```bash
# Установка PostgreSQL
sudo apt install postgresql postgresql-contrib

# Создание базы данных
sudo -u postgres createdb info_bot
sudo -u postgres createuser info_bot_user
sudo -u postgres psql -c "ALTER USER info_bot_user PASSWORD 'your_password';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE info_bot TO info_bot_user;"
```

```env
# .env
DB_URL=postgresql+asyncpg://info_bot_user:your_password@db-host.example/info_bot
```

## 🚀 Масштабирование

### Горизонтальное масштабирование

```yaml
# docker-compose.yml
version: '3.8'
services:
  bot:
    build: .
    environment:
      - DB_URL=postgresql+asyncpg://user:pass@db:5432/info_bot
    depends_on:
      - db
      - redis
    
  web:
    build: .
    command: python start_admin_panel.py
    ports:
      - "8084:8084"
    environment:
      - DB_URL=postgresql+asyncpg://user:pass@db:5432/info_bot
    
  mobile:
    build: .
    command: python src/info_bot/mobile_app/admin_mobile_app.py
    ports:
      - "8083:8083"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/info_bot
    
  db:
    image: postgres:13
    environment:
      - POSTGRES_DB=info_bot
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data
    
  redis:
    image: redis:6-alpine
    
volumes:
  postgres_data:
```

### Load Balancer

```nginx
# nginx.conf
upstream bot_backend {
    server your-domain.example:8084;
    server your-domain.example:8085;
    server your-domain.example:8086;
}

server {
    listen 80;
    location / {
        proxy_pass http://bot_backend;
    }
}
```

## 🔐 Безопасность

### Firewall

```bash
# UFW (Ubuntu)
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# iptables
sudo iptables -A INPUT -p tcp --dport 22 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 80 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 443 -j ACCEPT
sudo iptables -A INPUT -j DROP
```

### Аутентификация

```python
# Добавление базовой аутентификации для веб-панели
from aiohttp_basicauth import BasicAuthMiddleware

auth = BasicAuthMiddleware(username='admin', password='secure_password')
app.middlewares.append(auth)
```

## 📱 Мобильное приложение

### Сборка APK (Android)

```bash
# Установка Buildozer
pip install buildozer

# Создание buildozer.spec
buildozer init

# Сборка APK
buildozer android debug
```

### iOS (требует macOS)

```bash
# Установка Xcode и iOS SDK
# Сборка через Xcode
```

## 🔄 Обновления

### Автоматические обновления

```bash
# Скрипт обновления
#!/bin/bash
cd /opt/info-bot
git pull origin main
pip install -r requirements.txt
systemctl restart info-bot
```

```bash
# Crontab для автообновлений
0 2 * * 0 /opt/info-bot/update.sh
```

### Резервное копирование

```bash
# Скрипт бэкапа
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/opt/backups"
DB_FILE="/opt/info-bot/info_bot.db"

# Создание бэкапа БД
cp $DB_FILE $BACKUP_DIR/info_bot_$DATE.db

# Очистка старых бэкапов (старше 30 дней)
find $BACKUP_DIR -name "info_bot_*.db" -mtime +30 -delete
```

## 🆘 Устранение неполадок

### Частые проблемы

1. **Бот не отвечает**
   ```bash
   # Проверка токена
   curl "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"
   
   # Проверка логов
   journalctl -u info-bot -f
   ```

2. **Веб-панель недоступна**
   ```bash
   # Проверка портов
   netstat -tlnp | grep :8084
   
   # Проверка nginx
   sudo nginx -t
   ```

3. **Ошибки базы данных**
   ```bash
   # Проверка подключения к PostgreSQL
   psql -h db-host.example -U info_bot_user -d info_bot
   
   # Проверка SQLite
   sqlite3 info_bot.db ".tables"
   ```

### Логи и отладка

```python
# Включение debug режима
import logging
logging.basicConfig(level=logging.DEBUG)

# Логирование в файл
logging.basicConfig(
    filename='debug.log',
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

## 📞 Поддержка

### Контакты
- **Email**: support@yourcompany.com
- **Telegram**: @your_support_bot
- **GitHub Issues**: [Repository Issues](https://github.com/your-repo/issues)

### Документация
- **API Docs**: http://your-domain.com/api/docs
- **User Guide**: [User Guide](USER_GUIDE.md)
- **Admin Guide**: [Admin Guide](ADMIN_GUIDE.md)

---

## 🎯 Быстрый старт для клиентов

### 1. Минимальная установка (5 минут)

```bash
# Скачать и запустить
git clone <repository-url>
cd Info_admin_0.1
pip install -r requirements.txt
cp .env.example .env
# Отредактировать .env файл
python main.py
```

### 2. Доступ к админке
- **Веб-панель**: https://your-domain.example
- **Мобильное приложение**: https://your-domain.example:8083

### 3. Настройка бота
1. Создать бота через @BotFather
2. Получить токен
3. Добавить токен в .env файл
4. Перезапустить бота

**Готово! Ваш бот работает!** 🎉
