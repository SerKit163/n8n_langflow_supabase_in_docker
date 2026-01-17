"""
Пример использования Info Bot как модуля в другом боте

Этот пример показывает, как подключить Info Bot к другому боту,
например, с ИИ ассистентом или другим функционалом.
"""

import os
import asyncio
import logging
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, Router
from aiogram.client.bot import DefaultBotProperties
from aiogram.enums.parse_mode import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, Message
from aiogram.filters import Command

# Импорт Info Bot модуля
from src.info_bot import InfoBotModule, InfoBotConfig
from src.info_bot.core.config import DatabaseConfig, MiniAppConfig, SecurityConfig
from src.info_bot.database.database import get_database_url

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Создаем отдельный Router для другого функционала (например, ИИ ассистента)
other_features_router = Router(name="other_features")


@other_features_router.message(Command("info"))
async def info_command(message: Message):
    """
    Команда /info для перехода в Info Bot модуль
    
    В реальном боте здесь можно добавить логику переключения,
    но поскольку Info Bot уже зарегистрирован, команда /start
    покажет меню Info Bot.
    """
    await message.answer(
        "📋 <b>Информационный раздел</b>\n\n"
        "Используйте команду /start для доступа к информационным разделам.\n\n"
        "Здесь вы найдете:\n"
        "• Разделы с информацией\n"
        "• Категории контента\n"
        "• Избранное\n"
        "• Поиск",
        parse_mode="HTML"
    )


@other_features_router.message(Command("help"))
async def help_command(message: Message):
    """Общая команда помощи"""
    await message.answer(
        "🤖 <b>Помощь</b>\n\n"
        "<b>Доступные команды:</b>\n"
        "/start - Главное меню\n"
        "/info - Информационный раздел\n"
        "/help - Эта справка\n\n"
        "Выберите нужный раздел из меню.",
        parse_mode="HTML"
    )


async def main():
    """Основная функция запуска бота с Info Bot модулем"""
    try:
        # Получение токена бота
        bot_token = os.getenv("TELEGRAM_TOKEN")
        if not bot_token:
            raise ValueError("TELEGRAM_TOKEN не найден в .env")
        
        # Получение ID администраторов
        admin_ids_str = os.getenv("ADMIN_TELEGRAM_IDS", "")
        admin_ids = [int(id.strip()) for id in admin_ids_str.split(",") if id.strip()] if admin_ids_str else []
        
        if not admin_ids:
            logger.warning("⚠️ ADMIN_TELEGRAM_IDS не указан в .env")
        
        # Создание бота
        bot = Bot(
            token=bot_token,
            default=DefaultBotProperties(
                parse_mode=ParseMode.HTML,
                link_preview_is_disabled=True
            )
        )
        
        # Создание диспетчера
        storage = MemoryStorage()
        dp = Dispatcher(storage=storage)
        
        # Подключение других функций (например, ИИ ассистента)
        # Это ваш собственный функционал
        dp.include_router(other_features_router)
        logger.info("✅ Other features router registered")
        
        # Создание конфигурации Info Bot модуля
        info_config = InfoBotConfig(
            bot_token=bot_token,
            super_admin_id=admin_ids[0] if admin_ids else 0,
            admin_telegram_ids=admin_ids,
            database=DatabaseConfig(
                url=get_database_url()
            ),
            mini_app=MiniAppConfig(
                url=os.getenv('MINI_APP_URL', ''),
                webhook_secret=os.getenv('WEBHOOK_SECRET', 'secret'),
                webhook_url=os.getenv('WEBHOOK_URL', '')
            ),
            security=SecurityConfig(
                jwt_secret_key=os.getenv('JWT_SECRET_KEY', 'jwt_secret'),
                encryption_key=os.getenv('ENCRYPTION_KEY', 'encryption_key')
            ),
            log_level=os.getenv('LOG_LEVEL', 'INFO')
        )
        
        # Создание Info Bot модуля в режиме модуля
        # register_commands=False - не перезаписываем команды бота
        # module_router - используем изолированный Router для обработчиков
        info_module_router = Router(name="info_bot")
        info_module = InfoBotModule(
            config=info_config,
            register_commands=False,  # Не регистрируем команды автоматически
            module_router=info_module_router  # Используем изолированный Router
        )
        
        # Инициализация Info Bot модуля
        logger.info("🚀 Инициализация Info Bot модуля...")
        await info_module.initialize(bot, dp)
        logger.info("✅ Info Bot модуль инициализирован")
        
        # Получение команд Info Bot модуля
        info_commands = info_module.get_commands(include_admin=bool(admin_ids))
        
        # Добавление команд Info Bot к общим командам
        all_commands = [
            BotCommand(command="start", description="🚀 Главное меню"),
            BotCommand(command="info", description="📋 Информация"),
            BotCommand(command="help", description="❓ Помощь"),
        ]
        
        # Добавляем команды Info Bot с префиксом или без
        # Можно добавить префикс для изоляции, например:
        # for cmd in info_commands:
        #     if cmd.command not in ["start", "help"]:  # Исключаем конфликтующие
        #         all_commands.append(BotCommand(
        #             command=f"info_{cmd.command}",
        #             description=cmd.description
        #         ))
        
        # Установка команд бота
        await bot.set_my_commands(all_commands)
        logger.info("📋 Bot commands configured")
        
        logger.info("✅ Bot started successfully!")
        logger.info("🎯 Бот готов к работе!")
        logger.info(f"   📋 Info Bot модуль подключен")
        logger.info(f"   🔧 Модульный режим: включен")
        logger.info(f"   📊 Команд Info Bot: {len(info_commands)}")
        
        # Запуск бота
        await dp.start_polling(
            bot,
            skip_updates=True,
            allowed_updates=["message", "callback_query", "inline_query"]
        )
        
    except Exception as e:
        logger.error(f"❌ Ошибка запуска бота: {e}", exc_info=True)
        raise
    finally:
        if 'bot' in locals():
            await bot.session.close()
        if 'info_module' in locals():
            await info_module.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⏹️ Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"💥 Критическая ошибка: {e}")

