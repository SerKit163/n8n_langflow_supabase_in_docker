"""
Основной файл для запуска инфо-бота с конфигурацией из базы данных
"""

import os
import asyncio
import logging
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.client.bot import DefaultBotProperties
from aiogram.enums.parse_mode import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.exceptions import TelegramBadRequest

from src.info_bot import InfoBotModule, InfoBotConfig
from src.info_bot.core.config import DatabaseConfig, MiniAppConfig, SecurityConfig
from src.info_bot.database.database import DatabaseService, get_database_url
from src.info_bot.services.config_service import ConfigService
from src.info_bot.services.migration_service import MigrationService

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def validate_bot_token(token: str) -> bool:
    """Проверка валидности токена бота"""
    try:
        bot = Bot(token=token)
        bot_info = await bot.get_me()
        logger.info(f"✅ Bot validated: @{bot_info.username} ({bot_info.first_name})")
        await bot.session.close()
        return True
    except TelegramBadRequest as e:
        logger.error(f"❌ Invalid bot token: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Error validating bot token: {e}")
        return False


async def load_config_from_db() -> tuple[str, list[int]]:
    """Загрузка конфигурации из базы данных"""
    try:
        # Создание сервиса базы данных
        database_url = get_database_url()
        db_service = DatabaseService(database_url=database_url)
        await db_service.initialize()
        
        # Создание сервиса конфигурации
        config_service = ConfigService(db_service)
        await config_service.initialize()
        
        # Получение токена бота из БД
        bot_token = await config_service.get_bot_token()
        if not bot_token:
            raise ValueError("Токен бота не найден в базе данных")
        
        # Получение ID админов из БД
        admin_ids = await config_service.get_admin_ids()
        
        # Админы должны храниться только в БД
        if not admin_ids:
            raise ValueError("Админы не найдены в базе данных")
        
        logger.info(f"✅ Конфигурация загружена из БД:")
        logger.info(f"   🔑 Токен бота: {'*' * 20}...{bot_token[-10:]}")
        logger.info(f"   👥 Админы: {admin_ids}")
        
        await db_service.close()
        return bot_token, admin_ids
        
    except Exception as e:
        logger.error(f"❌ Ошибка загрузки конфигурации из БД: {e}")
        raise


async def main():
    """Основная функция запуска бота с конфигурацией из БД"""
    try:
        # Диагностика
        logger.info("🔍 Загрузка конфигурации из базы данных...")
        logger.info(f"📁 Рабочая директория: {os.getcwd()}")
        logger.info(f"📄 .env файл существует: {os.path.exists('.env')}")
        
        # Загрузка конфигурации из БД
        bot_token, admin_ids = await load_config_from_db()
        
        # SQLite по умолчанию - файл будет создан автоматически
        database_url = get_database_url()
        
        # Проверка валидности токена
        logger.info("🔍 Проверка токена бота...")
        if not await validate_bot_token(bot_token):
            logger.error("❌ Токен бота недействителен!")
            public_admin_url = os.getenv('PUBLIC_ADMIN_URL', '').strip()
            if public_admin_url:
                logger.info(f"💡 Проверьте токен в веб-админке: {public_admin_url}")
            else:
                logger.info("💡 Проверьте токен в веб-админке (укажите PUBLIC_ADMIN_URL)")
            raise ValueError("Токен бота недействителен")
        
        # Проверка миграций БД
        logger.info("🔍 Проверка миграций базы данных...")
        try:
            db_service = DatabaseService(database_url=database_url)
            await db_service.initialize()
            
            migration_service = MigrationService(db_service)
            await migration_service.initialize()
            
            migration_status = await migration_service.get_migration_status()
            if migration_status.get("pending_count", 0) > 0:
                logger.warning(f"⚠️ Обнаружено {migration_status['pending_count']} ожидающих миграций!")
                public_admin_url = os.getenv('PUBLIC_ADMIN_URL', '').strip()
                if public_admin_url:
                    logger.warning(f"💡 Рекомендуется применить миграции через веб-админку: {public_admin_url}")
                else:
                    logger.warning("💡 Рекомендуется применить миграции через веб-админку (укажите PUBLIC_ADMIN_URL)")
                logger.warning("   Раздел: Система → Миграции базы данных")
            else:
                logger.info(f"✅ Все миграции применены ({migration_status.get('applied_count', 0)} применено)")
            
            await db_service.close()
        except Exception as e:
            logger.warning(f"⚠️ Не удалось проверить миграции: {e}")
            logger.warning("   Продолжаем запуск бота...")
        
        # Создание конфигурации с оптимизацией для SQLite
        # Используем первый админа как super admin
        super_admin_id = admin_ids[0] if admin_ids else 0
        
        config = InfoBotConfig(
            bot_token=bot_token,
            super_admin_id=super_admin_id,
            admin_telegram_ids=admin_ids,
            database=DatabaseConfig(
                url=database_url,
                echo=os.getenv('DEBUG', 'False').lower() == 'true',
                pool_size=5,  # Меньший пул для SQLite
                max_overflow=10  # Меньшее переполнение для SQLite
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
        
        # Создание бота с современными настройками aiogram 3.22.0
        bot = Bot(
            token=bot_token,
            default=DefaultBotProperties(
                parse_mode=ParseMode.HTML,
                link_preview_is_disabled=True,  # Отключение превью ссылок по умолчанию
                allow_sending_without_reply=True  # Разрешение отправки без ответа
            )
        )
        
        # Создание диспетчера с хранилищем состояний
        storage = MemoryStorage()
        dp = Dispatcher(storage=storage)
        
        # Инициализация модуля инфо-бота
        logger.info("🚀 Инициализация модуля инфо-бота...")
        info_bot = InfoBotModule(config)
        await info_bot.initialize(bot, dp)
        
        # Уведомление админов о запуске
        logger.info("📤 Отправка уведомлений админам...")
        for admin_id in admin_ids:
            try:
                await bot.send_message(
                    admin_id,
                    "🚀 <b>Info Bot запущен!</b>\n\n"
                    "Модульный инфо-бот успешно инициализирован и готов к работе.\n\n"
                    "📊 <b>Технологии:</b>\n"
                    "🤖 aiogram: 3.22.0\n"
                    "🎨 Flet: 0.28.0\n"
                    "🗄️ SQLite + SQLAlchemy: 2.0.23\n"
                    "⚡ FastAPI: 0.104.1\n\n"
                    "💾 База данных: SQLite (файл info_bot.db)\n"
                    "⚙️ Конфигурация: Загружена из БД",
                    parse_mode="HTML"
                )
                logger.info(f"✅ Уведомление отправлено админу {admin_id}")
            except Exception as e:
                logger.warning(f"⚠️ Не удалось отправить уведомление админу {admin_id}: {e}")
        
        logger.info("✅ Info Bot Module started successfully")
        logger.info(f"💾 Database URL: {database_url}")
        logger.info("🎯 Бот готов к работе! Отправьте /start боту")
        public_admin_url = os.getenv('PUBLIC_ADMIN_URL', '').strip()
        if public_admin_url:
            logger.info(f"🌐 Веб-админка: {public_admin_url}")
        
        # Запуск бота с современными настройками
        await dp.start_polling(
            bot, 
            skip_updates=True,
            allowed_updates=["message", "callback_query", "inline_query"]  # Только нужные типы обновлений
        )
        
    except Exception as e:
        logger.error(f"❌ Ошибка запуска бота: {e}")
        logger.info("💡 Проверьте:")
        public_admin_url = os.getenv('PUBLIC_ADMIN_URL', '').strip()
        if public_admin_url:
            logger.info(f"   1. Веб-админка запущена: {public_admin_url}")
        else:
            logger.info("   1. Веб-админка запущена (укажите PUBLIC_ADMIN_URL)")
        logger.info("   2. Токен бота настроен в веб-админке")
        logger.info("   3. Админы добавлены в веб-админке")
        logger.info("   4. База данных доступна")
        logger.info("   5. Интернет соединение работает")
        raise
    finally:
        # Корректное завершение работы
        if 'info_bot' in locals():
            await info_bot.shutdown()
        if 'bot' in locals():
            await bot.session.close()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⏹️ Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"💥 Критическая ошибка: {e}")