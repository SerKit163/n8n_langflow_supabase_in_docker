#!/usr/bin/env python3
"""
Миграция базы данных - добавление колонки parse_mode в таблицу custom_tags
"""

import asyncio
import logging
import sqlite3
from pathlib import Path

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def migrate_database():
    """Миграция базы данных - добавление parse_mode в custom_tags"""
    
    db_path = Path('info_bot.db')
    
    if not db_path.exists():
        logger.error(f"База данных {db_path} не найдена!")
        return False
    
    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        logger.info("Подключение к базе данных установлено")
        
        # Проверяем, существует ли таблица custom_tags
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='custom_tags'")
        if not cursor.fetchone():
            logger.warning("Таблица custom_tags не найдена. Создание таблицы...")
            # Таблица будет создана автоматически при следующем запуске приложения
            conn.close()
            return True
        
        # Проверяем структуру таблицы custom_tags
        cursor.execute("PRAGMA table_info(custom_tags)")
        columns = {row[1]: row for row in cursor.fetchall()}
        logger.info(f"Колонки в таблице custom_tags: {list(columns.keys())}")
        
        # Добавляем колонку parse_mode, если её нет
        if 'parse_mode' not in columns:
            logger.info("Добавляем колонку parse_mode")
            try:
                cursor.execute("""
                    ALTER TABLE custom_tags 
                    ADD COLUMN parse_mode VARCHAR(20) DEFAULT 'HTML'
                """)
                conn.commit()
                logger.info("✓ Колонка parse_mode добавлена успешно")
                
                # Обновляем существующие записи, устанавливая значение по умолчанию
                cursor.execute("""
                    UPDATE custom_tags 
                    SET parse_mode = 'HTML' 
                    WHERE parse_mode IS NULL
                """)
                conn.commit()
                logger.info("✓ Существующие записи обновлены значением по умолчанию 'HTML'")
                
            except sqlite3.OperationalError as e:
                logger.error(f"Ошибка при добавлении колонки: {e}")
                conn.rollback()
                return False
        else:
            logger.info("Колонка parse_mode уже существует")
        
        # Проверяем результат
        cursor.execute("PRAGMA table_info(custom_tags)")
        columns_after = {row[1]: row for row in cursor.fetchall()}
        if 'parse_mode' in columns_after:
            logger.info("✓ Миграция успешно завершена")
            logger.info(f"Колонки в таблице custom_tags: {list(columns_after.keys())}")
        else:
            logger.error("✗ Колонка parse_mode не была добавлена")
            return False
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        logger.error(f"Ошибка базы данных: {e}")
        return False
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {e}")
        return False


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("Миграция: добавление parse_mode в custom_tags")
    logger.info("=" * 60)
    
    success = migrate_database()
    
    if success:
        logger.info("=" * 60)
        logger.info("✓ Миграция завершена успешно!")
        logger.info("=" * 60)
    else:
        logger.error("=" * 60)
        logger.error("✗ Миграция завершилась с ошибками!")
        logger.error("=" * 60)
        exit(1)

