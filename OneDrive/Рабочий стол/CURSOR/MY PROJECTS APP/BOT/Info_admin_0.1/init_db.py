"""
Скрипт для инициализации базы данных SQLite
"""

import asyncio
import logging
import os
from dotenv import load_dotenv

from src.info_bot.database.database import DatabaseService, get_database_url
from src.info_bot.database.models import Base
from src.info_bot.core.config import DatabaseConfig

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def init_database():
    """Инициализация базы данных"""
    try:
        # Получение URL базы данных
        database_url = get_database_url()
        
        logger.info(f"Initializing database: {database_url}")
        
        # Создание конфигурации
        db_config = DatabaseConfig(
            url=database_url,
            echo=True  # Включаем логирование для инициализации
        )
        
        # Создание сервиса базы данных
        db_service = DatabaseService(
            database_url=db_config.url,
            echo=db_config.echo,
            pool_size=db_config.pool_size,
            max_overflow=db_config.max_overflow,
            pool_timeout=db_config.pool_timeout,
            pool_recycle=db_config.pool_recycle,
            pool_pre_ping=db_config.pool_pre_ping
        )
        
        # Инициализация
        await db_service.initialize()
        
        # Проверка здоровья
        if await db_service.health_check():
            logger.info("✅ Database initialized successfully!")
            logger.info(f"📊 Database info: {db_service.get_database_info()}")
        else:
            logger.error("❌ Database health check failed!")
            return False
        
        # Закрытие соединения
        await db_service.close()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}")
        return False


async def main():
    """Основная функция"""
    print("🚀 Initializing Info Bot Database...")
    print("=" * 50)
    
    success = await init_database()
    
    if success:
        print("=" * 50)
        print("✅ Database initialization completed successfully!")
        print("📁 Database file: info_bot.db")
        print("🔧 You can now run the bot with: python main.py")
    else:
        print("=" * 50)
        print("❌ Database initialization failed!")
        print("🔍 Check the logs above for details")


if __name__ == '__main__':
    asyncio.run(main())
