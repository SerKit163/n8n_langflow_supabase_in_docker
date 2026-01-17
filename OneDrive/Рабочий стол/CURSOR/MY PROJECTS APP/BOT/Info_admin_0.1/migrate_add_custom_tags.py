#!/usr/bin/env python3
"""
Миграция для создания таблицы custom_tags
"""

import sqlite3
import sys

# Настройка кодировки для Windows
sys.stdout.reconfigure(encoding='utf-8')

def migrate_add_custom_tags():
    """Создание таблицы custom_tags"""
    try:
        # Подключение к базе данных
        conn = sqlite3.connect('info_bot.db')
        cursor = conn.cursor()
        
        print("[INFO] Подключение к базе данных установлено")
        
        # Проверяем, существует ли таблица custom_tags
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='custom_tags'")
        table_exists = cursor.fetchone() is not None
        
        if table_exists:
            print("[INFO] Таблица custom_tags уже существует")
            conn.close()
            return
        
        print("[INFO] Создание таблицы custom_tags...")
        
        # Создание таблицы custom_tags
        cursor.execute('''
            CREATE TABLE custom_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tag_name VARCHAR(100) UNIQUE NOT NULL,
                tag_value TEXT NOT NULL,
                display_name VARCHAR(255) NOT NULL,
                description TEXT,
                is_active BOOLEAN DEFAULT 1 NOT NULL,
                order_index INTEGER DEFAULT 0 NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Создание индексов
        cursor.execute('CREATE INDEX ix_custom_tags_tag_name ON custom_tags (tag_name)')
        
        # Добавление примеров тегов
        sample_tags = [
            ('phone', '89053000347', 'Телефон', 'Контактный телефон', 1, 1),
            ('telegram', '@mycompany', 'Telegram', 'Telegram для связи', 1, 2),
            ('email', 'info@example.com', 'Email', 'Электронная почта', 1, 3),
            ('website', 'https://example.com', 'Сайт', 'Веб-сайт компании', 1, 4),
        ]
        
        cursor.executemany('''
            INSERT INTO custom_tags (tag_name, tag_value, display_name, description, is_active, order_index)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', sample_tags)
        
        # Сохранение изменений
        conn.commit()
        print("[OK] Таблица custom_tags создана успешно")
        print(f"[OK] Добавлено {len(sample_tags)} примеров тегов")
        
        # Проверка результата
        cursor.execute("SELECT COUNT(*) FROM custom_tags")
        count = cursor.fetchone()[0]
        print(f"[OK] Всего тегов в таблице: {count}")
        
        conn.close()
        print("[OK] Миграция завершена успешно")
        
    except Exception as e:
        print(f"[ERROR] Ошибка при выполнении миграции: {e}")
        if 'conn' in locals():
            conn.close()
        raise

if __name__ == '__main__':
    print("="*50)
    print("Миграция: Создание таблицы custom_tags")
    print("="*50)
    migrate_add_custom_tags()
    print("="*50)

