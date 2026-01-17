#!/usr/bin/env python3
"""
Миграция базы данных - добавление полей кнопки контакта в таблицу welcome_messages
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
    """Миграция базы данных - добавление полей кнопки контакта в welcome_messages"""

    db_path = Path('info_bot.db')

    if not db_path.exists():
        logger.error(f"База данных {db_path} не найдена!")
        return False

    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        logger.info("Подключение к базе данных установлено")

        # Проверяем, существует ли таблица welcome_messages
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='welcome_messages'")
        if not cursor.fetchone():
            logger.warning("Таблица welcome_messages не найдена. Создание таблицы...")
            # Таблица будет создана автоматически при следующем запуске приложения
            conn.close()
            return True

        # Проверяем структуру таблицы welcome_messages
        cursor.execute("PRAGMA table_info(welcome_messages)")
        columns = {row[1]: row for row in cursor.fetchall()}
        logger.info(f"Колонки в таблице welcome_messages: {list(columns.keys())}")

        # Добавляем колонки для кнопки контакта, если их нет
        new_columns = {
            'show_contact_button': "BOOLEAN DEFAULT 0",
            'contact_button_text': "VARCHAR(100)",
            'contact_type': "VARCHAR(20)",
            'contact_info': "TEXT",
            'contact_request_name': "BOOLEAN DEFAULT 1",
            'contact_request_phone': "BOOLEAN DEFAULT 1",
            'contact_request_message': "BOOLEAN DEFAULT 1"
        }

        for col_name, col_type in new_columns.items():
            if col_name not in columns:
                logger.info(f"Добавляем колонку {col_name}")
                try:
                    cursor.execute(f"""
                        ALTER TABLE welcome_messages
                        ADD COLUMN {col_name} {col_type}
                    """)
                    conn.commit()
                    logger.info(f"✓ Колонка {col_name} добавлена успешно")
                except sqlite3.OperationalError as e:
                    logger.error(f"Ошибка при добавлении колонки {col_name}: {e}")
                    conn.rollback()
                    return False
            else:
                logger.info(f"Колонка {col_name} уже существует")

        # Проверяем результат
        cursor.execute("PRAGMA table_info(welcome_messages)")
        columns_after = {row[1]: row for row in cursor.fetchall()}
        
        all_added = all(col in columns_after for col in new_columns.keys())
        if all_added:
            logger.info("✓ Миграция успешно завершена")
            logger.info(f"Колонки в таблице welcome_messages: {list(columns_after.keys())}")
        else:
            logger.error("✗ Не все колонки были добавлены")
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
    logger.info("Миграция: добавление полей кнопки контакта в welcome_messages")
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

