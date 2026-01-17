# 📦 Руководство по установке Info Bot Telegram CSM

Полное руководство по установке Info Bot Telegram CSM на VPS сервер.

## 📋 Системные требования

### Минимальные требования:
- **ОС**: Ubuntu 20.04+ / Debian 11+ / CentOS 8+ (рекомендуется Ubuntu 22.04)
- **Python**: 3.9 или выше
- **Node.js**: 16 или выше
- **npm**: 8 или выше
- **RAM**: 512 MB минимум (1 GB рекомендуется)
- **Диск**: 2 GB свободного места
- **Права**: sudo доступ для установки PostgreSQL (если выбран)

### Рекомендуемые требования:
- **ОС**: Ubuntu 22.04 LTS
- **Python**: 3.10+
- **Node.js**: 18 LTS
- **RAM**: 2 GB
- **Диск**: 5 GB

## 🚀 Быстрая установка

### Шаг 1: Подключение к VPS

Подключитесь к вашему VPS серверу через SSH:

```bash
ssh user@your-server-ip
```

### Шаг 2: Установка системных зависимостей

#### Ubuntu/Debian:

```bash
# Обновление системы
sudo apt update && sudo apt upgrade -y

# Установка Python и pip
sudo apt install -y python3 python3-pip python3-venv

# Установка Node.js и npm
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# Установка Git (если не установлен)
sudo apt install -y git

# Проверка версий
python3 --version  # Должно быть >= 3.9
node --version     # Должно быть >= 16
npm --version      # Должно быть >= 8
```

#### CentOS/RHEL:

```bash
# Обновление системы
sudo yum update -y

# Установка Python и pip
sudo yum install -y python3 python3-pip

# Установка Node.js и npm
curl -fsSL https://rpm.nodesource.com/setup_18.x | sudo bash -
sudo yum install -y nodejs

# Установка Git
sudo yum install -y git
```

### Шаг 3: Клонирование репозитория

```bash
# Переход в домашнюю директорию (или выберите другую)
cd ~

# Клонирование репозитория
git clone https://github.com/your-username/Info-Bot-Telegram-CSM.git

# Переход в директорию проекта
cd Info-Bot-Telegram-CSM
```

### Шаг 4: Запуск установщика

```bash
# Запуск установочного скрипта
python3 install.py
```

Установщик выполнит следующие действия:

1. ✅ Проверит системные требования
2. ✅ Предложит выбрать тип базы данных (SQLite или PostgreSQL)
3. ✅ Если выбран PostgreSQL - автоматически установит и настроит его
4. ✅ Установит все Python зависимости
5. ✅ Соберет React админку
6. ✅ Создаст и настроит `.env` файл
7. ✅ Инициализирует базу данных

### Шаг 5: Выбор базы данных

При запуске установщика вам будет предложено выбрать тип базы данных:

#### Вариант 1: SQLite (просто)

- ✅ Не требует дополнительной настройки
- ✅ Подходит для небольших проектов
- ✅ Файл базы данных создается автоматически
- ⚠️ Не рекомендуется для высоконагруженных проектов

#### Вариант 2: PostgreSQL (рекомендуется)

- ✅ Автоматическая установка и настройка
- ✅ Подходит для продакшена
- ✅ Лучшая производительность
- ✅ Автоматическая генерация безопасного пароля

**Важно**: Если выбран PostgreSQL, установщик:
- Автоматически установит PostgreSQL (если не установлен)
- Создаст пользователя `admin`
- Сгенерирует безопасный пароль (24 символа)
- Создаст базу данных `info_bot`
- Выведет пароль для сохранения

**⚠️ Обязательно сохраните пароль PostgreSQL!**

## 📝 После установки

### Шаг 1: Запуск веб-админки

```bash
python3 start_web_admin.py
```

Веб-админка будет доступна по адресу: `http://your-server-ip:8084`

**Примечание**: Если у вас есть домен, настройте его в `.env` файле:
```env
PUBLIC_ADMIN_URL=https://your-domain.com
MINI_APP_URL=https://your-domain.com
ALLOWED_ORIGINS=https://your-domain.com
```

### Шаг 2: Регистрация первого суперадмина

1. Откройте браузер и перейдите по адресу веб-админки
2. На странице регистрации укажите:
   - **Telegram ID**: Ваш Telegram ID (получите у [@userinfobot](https://t.me/userinfobot))
   - **Токен бота**: Токен вашего бота (получите у [@BotFather](https://t.me/BotFather))
   - **Пароль**: Придумайте надежный пароль для входа в админку
   - **Подтверждение пароля**: Повторите пароль

3. Нажмите "Зарегистрировать"

**Важно**: После регистрации токен бота и данные суперадмина сохраняются в базе данных.

### Шаг 3: Запуск бота

После регистрации суперадмина запустите бота:

```bash
python3 main.py
```

Бот начнет работать и отвечать на команды пользователей.

## 🔧 Настройка для продакшена

### Настройка домена

1. Настройте DNS записи для вашего домена:
   ```
   A запись: your-domain.com -> IP вашего сервера
   ```

2. Обновите `.env` файл:
   ```env
   PUBLIC_ADMIN_URL=https://your-domain.com
   MINI_APP_URL=https://your-domain.com
   ALLOWED_ORIGINS=https://your-domain.com
   ```

3. Настройте SSL сертификат (Let's Encrypt):
   ```bash
   sudo apt install -y certbot python3-certbot-nginx
   sudo certbot --nginx -d your-domain.com
   ```

### Настройка Nginx (опционально)

Если используете Nginx как reverse proxy:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8084;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Автозапуск бота (systemd)

Создайте файл `/etc/systemd/system/info-bot.service`:

```ini
[Unit]
Description=Info Bot Telegram CSM
After=network.target postgresql.service

[Service]
Type=simple
User=your-username
WorkingDirectory=/home/your-username/Info-Bot-Telegram-CSM
Environment="PATH=/home/your-username/Info-Bot-Telegram-CSM/venv/bin"
ExecStart=/home/your-username/Info-Bot-Telegram-CSM/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Активация сервиса:

```bash
sudo systemctl daemon-reload
sudo systemctl enable info-bot
sudo systemctl start info-bot
sudo systemctl status info-bot
```

### Автозапуск веб-админки (systemd)

Создайте файл `/etc/systemd/system/info-bot-web.service`:

```ini
[Unit]
Description=Info Bot Telegram CSM Web Admin
After=network.target postgresql.service

[Service]
Type=simple
User=your-username
WorkingDirectory=/home/your-username/Info-Bot-Telegram-CSM
Environment="PATH=/home/your-username/Info-Bot-Telegram-CSM/venv/bin"
ExecStart=/home/your-username/Info-Bot-Telegram-CSM/venv/bin/python start_web_admin.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Активация сервиса:

```bash
sudo systemctl daemon-reload
sudo systemctl enable info-bot-web
sudo systemctl start info-bot-web
sudo systemctl status info-bot-web
```

## 🔍 Проверка установки

### Проверка работы бота

```bash
# Проверка статуса
sudo systemctl status info-bot

# Просмотр логов
sudo journalctl -u info-bot -f
```

### Проверка работы веб-админки

```bash
# Проверка статуса
sudo systemctl status info-bot-web

# Просмотр логов
sudo journalctl -u info-bot-web -f

# Проверка доступности
curl http://localhost:8084/api/stats
```

### Проверка базы данных

#### SQLite:
```bash
sqlite3 info_bot.db "SELECT COUNT(*) FROM users;"
```

#### PostgreSQL:
```bash
psql -U admin -d info_bot -c "SELECT COUNT(*) FROM users;"
```

## 🐛 Решение проблем

### Проблема: PostgreSQL не устанавливается

**Решение**:
```bash
# Установка вручную
sudo apt update
sudo apt install -y postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### Проблема: React админка не собирается

**Решение**:
```bash
cd react-admin
rm -rf node_modules package-lock.json
npm install
npm run build
cd ..
```

### Проблема: Порт 8084 занят

**Решение**:
```bash
# Найти процесс
sudo lsof -i :8084

# Остановить процесс
sudo kill -9 <PID>
```

### Проблема: Ошибка подключения к базе данных

**Решение для PostgreSQL**:
```bash
# Проверка статуса PostgreSQL
sudo systemctl status postgresql

# Проверка подключения
psql -U admin -d info_bot -h localhost
```

**Решение для SQLite**:
```bash
# Проверка прав доступа
ls -la info_bot.db

# Если файл не существует, инициализируйте БД
python3 init_db.py
```

## 📚 Дополнительные ресурсы

- [Документация проекта](README.md)
- [Руководство по развертыванию](DEPLOYMENT_GUIDE.md)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [PostgreSQL документация](https://www.postgresql.org/docs/)

## 💬 Поддержка

Если у вас возникли проблемы с установкой:

1. Проверьте логи установки
2. Убедитесь, что все системные требования выполнены
3. Проверьте раздел "Решение проблем" выше
4. Создайте issue в репозитории GitHub

## ✅ Чек-лист установки

- [ ] Системные зависимости установлены (Python, Node.js, npm)
- [ ] Репозиторий склонирован с GitHub
- [ ] Установщик `install.py` выполнен успешно
- [ ] База данных инициализирована
- [ ] Веб-админка запущена и доступна
- [ ] Первый суперадмин зарегистрирован
- [ ] Бот запущен и отвечает на команды
- [ ] (Опционально) Настроен домен и SSL
- [ ] (Опционально) Настроен автозапуск через systemd

---

**Успешной установки! 🚀**
