# 🚀 Info Bot Telegram CSM - Модульный инфо-бот с Mini App админкой

Современный модульный инфо-бот для Telegram с админ панелью на React, построенный на актуальных версиях библиотек с поддержкой **SQLite** и **PostgreSQL** баз данных.

## ✨ Особенности

- **Модульная архитектура** - легко подключается к любому боту
- **Mini App админка** - современный веб-интерфейс на Flet 0.28.0 прямо в Telegram
- **SQLite база данных** - простая в развертывании, не требует дополнительных серверов
- **Асинхронная архитектура** - SQLAlchemy 2.0.23 с полной поддержкой async/await
- **Dependency Injection** - чистая архитектура с управлением зависимостями
- **Аналитика** - детальная статистика использования
- **Система шаблонов** - готовые решения для разных бизнесов
- **Безопасность** - JWT авторизация, rate limiting, валидация данных

## 🏗️ Технологический стек

- **🤖 aiogram 3.22.0** - современный асинхронный фреймворк для Telegram ботов
- **🎨 Flet 0.28.0** - кроссплатформенный UI фреймворк для Mini Apps
- **🗄️ SQLite + SQLAlchemy 2.0.23** - легкая и быстрая база данных
- **⚡ FastAPI 0.104.1** - высокопроизводительный веб-фреймворк
- **🔧 Pydantic 2.5.0** - валидация данных и сериализация
- **📦 Dependency Injector 4.41.0** - управление зависимостями

## 🚀 Установка с GitHub

### Быстрая установка на VPS

1. **Клонирование репозитория**:
```bash
git clone https://github.com/your-username/Info-Bot-Telegram-CSM.git
cd Info-Bot-Telegram-CSM
```

2. **Запуск автоматического установщика**:
```bash
python3 install.py
```

Установщик автоматически:
- ✅ Проверит системные требования
- ✅ Предложит выбрать базу данных (SQLite или PostgreSQL)
- ✅ Установит PostgreSQL (если выбран)
- ✅ Установит все зависимости
- ✅ Соберет React админку
- ✅ Настроит конфигурацию
- ✅ Инициализирует базу данных

3. **Запуск веб-админки**:
```bash
python3 start_web_admin.py
```

4. **Регистрация первого суперадмина**:
   - Откройте `http://your-server-ip:8084`
   - Зарегистрируйте суперадмина (Telegram ID, токен бота, пароль)

5. **Запуск бота**:
```bash
python3 main.py
```

📖 **Подробная инструкция**: [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md)

## 🛠️ Ручная установка (для разработки)

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка окружения

```bash
cp env.example .env
# Отредактируйте .env файл
```

### 3. Инициализация базы данных

```bash
python init_db.py
```

### 4. Сборка React админки

```bash
cd react-admin
npm install
npm run build
cd ..
```

### 5. Запуск бота

```bash
python main.py
```

## 🐳 Docker деплой

### Быстрый старт
```bash
python scripts/install_docker.py --dir . --public-admin-url https://your-domain.example
```

### PostgreSQL (опционально)
```bash
python scripts/install_docker.py --dir . --use-postgres \
  --public-admin-url https://your-domain.example \
  --db-user info_bot_user --db-password change_me --db-name info_bot
```

После запуска:
- UI: `PUBLIC_ADMIN_URL`
- API: `PUBLIC_ADMIN_URL/api`

## 💾 SQLite - Преимущества

### Почему SQLite?

- **🚀 Простота развертывания** - один файл, никаких серверов
- **⚡ Быстродействие** - оптимизирован для большинства задач
- **🔒 Надежность** - проверенная временем технология
- **📱 Портативность** - легко переносить и бэкапить
- **💰 Бесплатность** - не требует лицензий

### Оптимизация для SQLite

```python
# Специальные настройки для SQLite
engine_kwargs = {
    "poolclass": StaticPool,  # Статический пул
    "connect_args": {
        "check_same_thread": False,  # Для асинхронности
        "timeout": 30,  # Таймаут блокировки
    }
}
```

## 📖 Использование как модуль

### Подключение к существующему боту

```python
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from src.info_bot import InfoBotModule, InfoBotConfig

# Создание бота с современными настройками aiogram 3.22.0
bot = Bot(
    token="your_bot_token",
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML,
        link_preview_is_disabled=True
    )
)

# Создание диспетчера с хранилищем состояний
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Создание конфигурации с SQLite
config = InfoBotConfig(
    bot_token="your_bot_token",
    admin_telegram_ids=[123456789],
    database=DatabaseConfig(url="sqlite+aiosqlite:///./info_bot.db")
)

# Инициализация модуля
info_bot = InfoBotModule(config)
await info_bot.initialize(bot, dp)

# Запуск бота
await dp.start_polling(bot, skip_updates=True)
```

## 🎛️ Функционал

### Для пользователей
- 📋 Просмотр разделов и контента
- ❤️ Добавление в избранное
- 🔍 Поиск по контенту
- 📱 Адаптивный интерфейс

### Для администраторов
- 📊 Детальная аналитика в реальном времени
- 📝 Визуальный редактор контента на Flet
- 🎨 Система шаблонов с drag-and-drop
- 👥 Управление пользователями
- ⚙️ Настройки бота через Mini App

## 🗄️ База данных SQLite

### Современные возможности SQLAlchemy 2.0.23

- **Асинхронные операции** - полная поддержка async/await
- **Типизированные модели** - с использованием Mapped
- **Оптимизация для SQLite** - специальные настройки пула соединений
- **Автоматические миграции** - с Alembic

### Основные таблицы

```python
# Пример современной модели
class User(Base):
    __tablename__ = 'users'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

### Структура базы данных

```
info_bot.db
├── users              # Пользователи бота
├── admins             # Администраторы
├── sections           # Разделы контента
├── contents           # Контент (текст, медиа, кнопки)
├── favorites          # Избранное пользователей
├── user_analytics     # Аналитика пользователей
├── content_analytics  # Аналитика контента
└── bot_settings       # Настройки бота
```

## 🌐 Mini App на Flet 0.28.0

### Современные возможности

- **Material Design 3** - современный дизайн
- **Responsive UI** - адаптивный интерфейс
- **Hot Reload** - мгновенные обновления при разработке
- **Cross-platform** - работает везде
- **Telegram Integration** - нативная интеграция с Telegram

### Пример интерфейса

```python
def main(page: ft.Page):
    page.title = "Info Bot Admin"
    page.theme_mode = ft.ThemeMode.LIGHT
    
    # Современные виджеты Flet 0.28.0
    stats_card = ft.Container(
        content=ft.Column([
            ft.Icon(ft.icons.PEOPLE, size=40),
            ft.Text("Пользователи", weight=ft.FontWeight.BOLD),
            ft.Text("1,234", size=24)
        ]),
        padding=20,
        bgcolor=ft.colors.WHITE,
        border_radius=10,
        shadow=ft.BoxShadow(...)
    )
```

## 🔧 Разработка

### Современные инструменты

```bash
# Форматирование кода
black src/
isort src/

# Тестирование
pytest --cov=src/info_bot

# Линтинг
flake8 src/
mypy src/
```

### Структура проекта

```
src/info_bot/
├── core/           # Ядро модуля
├── database/       # SQLAlchemy 2.0 модели для SQLite
├── services/       # Бизнес-логика
├── handlers/       # aiogram 3.22.0 обработчики
├── keyboards/      # Современные клавиатуры
└── mini_app/       # Flet 0.28.0 интерфейс
```

## 📦 Развертывание

### Docker с SQLite

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Установка зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода
COPY . .

# Создание директории для базы данных
RUN mkdir -p /app/data

# Запуск
CMD ["python", "main.py"]
```

### Docker Compose (опционально с PostgreSQL)

```yaml
version: '3.8'
services:
  bot:
    build: .
    environment:
      - TELEGRAM_TOKEN=${TELEGRAM_TOKEN}
      - DATABASE_URL=sqlite+aiosqlite:///./data/info_bot.db
    volumes:
      - ./data:/app/data
    restart: unless-stopped
```

## 🛠️ Утилиты

### Инициализация базы данных

```bash
python init_db.py
```

### Создание .env файла

```bash
python create_env.py
```

### Проверка здоровья базы данных

```python
from src.info_bot.database.database import DatabaseService

db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
await db_service.initialize()

if await db_service.health_check():
    print("✅ Database is healthy!")
else:
    print("❌ Database has issues!")
```

## 🗺️ Roadmap

- [x] **aiogram 3.22.0** - современный фреймворк
- [x] **Flet 0.28.0** - кроссплатформенный UI
- [x] **SQLite + SQLAlchemy 2.0.23** - легкая база данных
- [ ] Полная реализация Mini App
- [ ] Система шаблонов с визуальным редактором
- [ ] Интеграция с CRM системами
- [ ] Платежные системы
- [ ] Многоязычность
- [ ] API для внешних интеграций

## 📚 Документация

- [aiogram 3.22.0 Documentation](https://docs.aiogram.dev/en/v3.22.0)
- [Flet 0.28.0 Documentation](https://flet.dev/docs)
- [SQLAlchemy 2.0 Documentation](https://www.sqlalchemy.org)
- [SQLite Documentation](https://www.sqlite.org/docs.html)

## 🆘 Поддержка

Если у вас есть вопросы или проблемы:

1. Проверьте логи в папке `logs/`
2. Убедитесь, что база данных инициализирована: `python init_db.py`
3. Проверьте файл `.env` на корректность настроек
4. Создайте Issue с подробным описанием

---

**Сделано с ❤️ на актуальных технологиях 2025 года с SQLite**