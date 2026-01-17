#!/usr/bin/env python3
"""
Простая миграция базы данных
"""

import sqlite3
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def migrate_database():
    """Миграция базы данных"""
    
    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect('info_bot.db')
        cursor = conn.cursor()
        
        logger.info("Подключение к базе данных установлено")
        
        # Проверяем структуру таблицы contents
        cursor.execute("PRAGMA table_info(contents)")
        columns = [row[1] for row in cursor.fetchall()]
        logger.info(f"Колонки в таблице contents: {columns}")
        
        # Добавляем недостающие колонки
        if 'category_id' not in columns:
            logger.info("Добавляем колонку category_id")
            cursor.execute("ALTER TABLE contents ADD COLUMN category_id INTEGER")
            logger.info("✓ Колонка category_id добавлена")
        
        if 'show_favorites_button' not in columns:
            logger.info("Добавляем колонку show_favorites_button")
            cursor.execute("ALTER TABLE contents ADD COLUMN show_favorites_button BOOLEAN DEFAULT 1")
            logger.info("✓ Колонка show_favorites_button добавлена")
        
        # Проверяем, существует ли таблица categories
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='categories'")
        if not cursor.fetchone():
            logger.info("Создаем таблицу categories")
            cursor.execute("""
                CREATE TABLE categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    section_id INTEGER NOT NULL,
                    parent_id INTEGER,
                    title VARCHAR(100) NOT NULL,
                    description TEXT,
                    emoji VARCHAR(10),
                    order_index INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    show_in_menu BOOLEAN DEFAULT 1,
                    button_text VARCHAR(50),
                    button_emoji VARCHAR(10),
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (section_id) REFERENCES sections (id),
                    FOREIGN KEY (parent_id) REFERENCES categories (id)
                )
            """)
            logger.info("✓ Таблица categories создана")
        
        # Создаем индексы
        try:
            cursor.execute("CREATE INDEX idx_category_section ON categories (section_id)")
            cursor.execute("CREATE INDEX idx_category_parent ON categories (parent_id)")
            cursor.execute("CREATE INDEX idx_category_order ON categories (order_index)")
            cursor.execute("CREATE INDEX idx_category_active ON categories (is_active)")
            logger.info("✓ Индексы для categories созданы")
        except sqlite3.OperationalError as e:
            if "already exists" in str(e):
                logger.info("Индексы для categories уже существуют")
            else:
                logger.warning(f"Ошибка создания индексов: {e}")
        
        # Сохраняем изменения
        conn.commit()
        logger.info("Миграция завершена успешно")
        
        # Показываем финальную структуру
        cursor.execute("PRAGMA table_info(contents)")
        columns = [row[1] for row in cursor.fetchall()]
        logger.info(f"Финальные колонки в таблице contents: {columns}")
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        logger.info(f"Таблицы в базе данных: {tables}")
        
    except Exception as e:
        logger.error(f"Ошибка миграции: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    migrate_database()
