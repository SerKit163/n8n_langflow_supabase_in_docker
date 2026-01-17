# 📦 Использование Info Bot как модуля

Info Bot может использоваться как модуль в других ботах. Это позволяет легко интегрировать информационный функционал в существующие проекты.

## 🎯 Два режима работы

### 1. Автономный режим (по умолчанию)

Info Bot работает как самостоятельный бот со всеми своими командами:

```python
from src.info_bot import InfoBotModule, InfoBotConfig

config = InfoBotConfig(...)
info_module = InfoBotModule(config)  # register_commands=True по умолчанию
await info_module.initialize(bot, dp)
# Все команды Info Bot будут установлены автоматически
```

### 2. Модульный режим

Info Bot подключается к другому боту как модуль, не перезаписывая команды:

```python
from src.info_bot import InfoBotModule, InfoBotConfig
from aiogram import Router

# Создаем изолированный Router для модуля
info_router = Router(name="info_bot")

config = InfoBotConfig(...)
info_module = InfoBotModule(
    config=config,
    register_commands=False,  # Не регистрируем команды автоматически
    module_router=info_router  # Используем изолированный Router
)
await info_module.initialize(bot, dp)
# Обработчики зарегистрированы, но команды не перезаписаны
```

## 📝 Пример использования

См. файл `example_bot_with_info_module.py` для полного примера.

### Базовый пример

```python
import asyncio
from aiogram import Bot, Dispatcher, Router
from aiogram.fsm.storage.memory import MemoryStorage

from src.info_bot import InfoBotModule, InfoBotConfig
from src.info_bot.core.config import DatabaseConfig

async def main():
    # Создание бота и диспетчера
    bot = Bot(token="YOUR_BOT_TOKEN")
    dp = Dispatcher(storage=MemoryStorage())
    
    # Ваш собственный функционал (например, ИИ ассистент)
    my_router = Router()
    @my_router.message(Command("my_feature"))
    async def my_feature_handler(message: Message):
        await message.answer("Мой функционал")
    dp.include_router(my_router)
    
    # Подключение Info Bot как модуля
    info_config = InfoBotConfig(
        bot_token="YOUR_BOT_TOKEN",
        admin_telegram_ids=[123456789],
        database=DatabaseConfig(url="sqlite+aiosqlite:///./info_bot.db")
    )
    
    info_router = Router(name="info_bot")
    info_module = InfoBotModule(
        config=info_config,
        register_commands=False,  # Не перезаписываем команды
        module_router=info_router  # Изолированный Router
    )
    
    await info_module.initialize(bot, dp)
    
    # Запуск бота
    await dp.start_polling(bot)

asyncio.run(main())
```

## 🔧 API модуля

### Методы InfoBotModule

#### `__init__(config, register_commands=True, module_router=None)`

- `config`: Конфигурация модуля (InfoBotConfig)
- `register_commands`: Автоматически регистрировать команды (True) или нет (False)
- `module_router`: Опциональный Router для изоляции обработчиков

#### `async initialize(bot, dp)`

Инициализация модуля. Должен быть вызван перед использованием.

#### `get_commands(include_admin=True) -> List[BotCommand]`

Получить список команд модуля без их установки.

#### `get_user_commands() -> List[BotCommand]`

Получить команды для пользователей.

#### `get_admin_commands() -> List[BotCommand]`

Получить команды для администраторов.

#### `get_module_router() -> Router`

Получить изолированный Router модуля (только в module_mode).

#### `async shutdown()`

Корректное завершение работы модуля.

## ⚙️ Конфигурация

### Минимальная конфигурация

```python
from src.info_bot.core.config import InfoBotConfig, DatabaseConfig

config = InfoBotConfig(
    bot_token="YOUR_BOT_TOKEN",
    admin_telegram_ids=[123456789],
    database=DatabaseConfig(url="sqlite+aiosqlite:///./info_bot.db")
)
```

### Полная конфигурация

```python
from src.info_bot.core.config import (
    InfoBotConfig,
    DatabaseConfig,
    MiniAppConfig,
    SecurityConfig
)

config = InfoBotConfig(
    bot_token="YOUR_BOT_TOKEN",
    super_admin_id=123456789,
    admin_telegram_ids=[123456789],
    editor_telegram_ids=[],
    database=DatabaseConfig(
        url="sqlite+aiosqlite:///./info_bot.db",
        echo=False,
        pool_size=5
    ),
    mini_app=MiniAppConfig(
        url="https://yourdomain.com/mini-app",
        webhook_secret="secret",
        webhook_url="https://yourdomain.com/webhook"
    ),
    security=SecurityConfig(
        jwt_secret_key="jwt_secret",
        rate_limit_per_minute=30
    ),
    log_level="INFO"
)
```

## 📋 Команды Info Bot

### Пользовательские команды

- `/start` - Запустить бота / Главное меню
- `/help` - Помощь
- `/menu` - Главное меню
- `/favorites` - Избранное

### Команды администраторов

- `/admin` - Админ панель
- `/stats` - Статистика
- `/get_file_id` - Получить File ID медиафайла

## 🔄 Переключение между модулями

Вы можете создать систему переключения между модулями через callback кнопки:

```python
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

@router.callback_query(lambda c: c.data == "switch_to_info")
async def switch_to_info(callback: CallbackQuery):
    """Переключение в Info Bot модуль"""
    await callback.answer("Переход в раздел 'Информация'")
    # Триггерим /start из Info Bot
    await callback.message.answer(
        "📋 <b>Информационный раздел</b>\n\n"
        "Добро пожаловать! Используйте команду /start для навигации.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")]
        ])
    )
```

## ✅ Преимущества модульного режима

1. **Изоляция**: Обработчики модуля не конфликтуют с другими
2. **Гибкость**: Можно легко включить/отключить модуль
3. **Переиспользование**: Один Info Bot можно использовать в разных ботах
4. **Расширяемость**: Легко добавлять новые модули (ИИ, платежи и т.д.)

## ⚠️ Важные замечания

1. **Команды**: В модульном режиме команды не устанавливаются автоматически
2. **Middleware**: В модульном режиме middleware не добавляется (чтобы не конфликтовать с основным ботом)
3. **База данных**: Каждый модуль использует свою базу данных (можно указать разные пути)
4. **Обратная совместимость**: Текущий `main.py` работает без изменений

## 🚀 Пример: Бот с Info Bot и ИИ ассистентом

```python
# main_with_ai.py
from src.info_bot import InfoBotModule, InfoBotConfig
from src.ai_assistant import AIAssistantModule  # Ваш будущий модуль

async def main():
    bot = Bot(token="...")
    dp = Dispatcher(storage=MemoryStorage())
    
    # Подключение Info Bot
    info_module = InfoBotModule(
        InfoBotConfig(...),
        register_commands=False,
        module_router=Router(name="info")
    )
    await info_module.initialize(bot, dp)
    
    # Подключение ИИ ассистента (пример)
    ai_module = AIAssistantModule(...)
    await ai_module.initialize(bot, dp)
    
    await dp.start_polling(bot)
```

## 📚 Дополнительная информация

- См. `example_bot_with_info_module.py` для полного рабочего примера
- См. `main.py` для примера автономного использования
- См. документацию aiogram 3.x для работы с Router

