#!/usr/bin/env python3
"""
Миграция для добавления поля video_note_file_id в таблицу contents
"""

import sqlite3
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate_add_video_note_file_id():
    """Добавляет поле video_note_file_id в таблицу contents"""
    try:
        conn = sqlite3.connect('info_bot.db')
        cursor = conn.cursor()
        
        # Проверяем текущую структуру таблицы
        cursor.execute("PRAGMA table_info(contents)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'video_note_file_id' not in columns:
            logger.info("Добавляем поле video_note_file_id в таблицу contents")
            cursor.execute("ALTER TABLE contents ADD COLUMN video_note_file_id VARCHAR(255)")
            conn.commit()
            logger.info("✓ Поле video_note_file_id добавлено успешно")
        else:
            logger.info("Поле video_note_file_id уже существует")
        
        conn.close()
        logger.info("[OK] Миграция успешно завершена")
        
    except Exception as e:
        logger.error(f"[ERROR] Ошибка миграции: {e}")
        raise


if __name__ == "__main__":
    migrate_add_video_note_file_id()
