#!/usr/bin/env python3
"""
Миграция базы данных - добавление колонки category_id в таблицу contents
"""

import asyncio
import logging
import sqlite3
from src.info_bot.database.database import DatabaseService

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def migrate_database():
    """Миграция базы данных"""
    
    db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    
    try:
        await db_service.initialize()
        logger.info("Подключение к базе данных установлено")
        
        # Получаем синхронное соединение для миграции
        engine = db_service.engine
        with engine.sync_engine.connect() as conn:
            # Проверяем, существует ли колонка category_id
            cursor = conn.execute("PRAGMA table_info(contents)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'category_id' not in columns:
                logger.info("Добавляем колонку category_id в таблицу contents")
                conn.execute("ALTER TABLE contents ADD COLUMN category_id INTEGER")
                conn.execute("ALTER TABLE contents ADD COLUMN show_favorites_button BOOLEAN DEFAULT 1")
                conn.commit()
                logger.info("✓ Колонки добавлены успешно")
            else:
                logger.info("Колонка category_id уже существует")
            
            # Проверяем, существует ли колонка show_favorites_button
            if 'show_favorites_button' not in columns:
                logger.info("Добавляем колонку show_favorites_button в таблицу contents")
                conn.execute("ALTER TABLE contents ADD COLUMN show_favorites_button BOOLEAN DEFAULT 1")
                conn.commit()
                logger.info("✓ Колонка show_favorites_button добавлена успешно")
            else:
                logger.info("Колонка show_favorites_button уже существует")
        
        logger.info("Миграция завершена успешно")
        
    except Exception as e:
        logger.error(f"Ошибка миграции: {e}")
    finally:
        await db_service.close()

if __name__ == "__main__":
    asyncio.run(migrate_database())
