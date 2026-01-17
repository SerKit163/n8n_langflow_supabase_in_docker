#!/usr/bin/env python3
"""
Обновление базы данных с новыми таблицами
"""

import asyncio
import logging
from src.info_bot.database.database import DatabaseService
from src.info_bot.database.models import Base

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def update_database():
    """Обновление базы данных"""
    
    # Инициализация сервиса базы данных
    db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    
    try:
        await db_service.initialize()
        logger.info("База данных обновлена успешно")
        
        # Создание новых таблиц
        async with db_service.engine.begin() as conn:
            # Создаем все таблицы (включая новые)
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("Новые таблицы созданы")
        
    except Exception as e:
        logger.error(f"Ошибка обновления базы данных: {e}")
    finally:
        await db_service.close()

if __name__ == "__main__":
    asyncio.run(update_database())
