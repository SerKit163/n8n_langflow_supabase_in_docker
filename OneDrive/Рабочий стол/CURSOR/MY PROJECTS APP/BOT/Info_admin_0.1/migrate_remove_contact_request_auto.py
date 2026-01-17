#!/usr/bin/env python3
"""
Миграция для удаления столбца contact_request_auto из таблицы contents
"""

import sqlite3
import sys

# Настройка кодировки для Windows
sys.stdout.reconfigure(encoding='utf-8')

def migrate_remove_contact_request_auto():
    """Удаление столбца contact_request_auto из таблицы contents"""
    try:
        # Подключение к базе данных
        conn = sqlite3.connect('info_bot.db')
        cursor = conn.cursor()
        
        print("[INFO] Подключение к базе данных установлено")
        
        # Проверяем, существует ли столбец contact_request_auto
        cursor.execute("PRAGMA table_info(contents)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'contact_request_auto' in columns:
            print("[INFO] Столбец contact_request_auto найден в таблице contents")
            
            # SQLite не поддерживает ALTER TABLE DROP COLUMN напрямую
            # Нужно создать новую таблицу без этого столбца
            
            # Создаем новую таблицу contents_new без столбца contact_request_auto
            create_new_table_sql = """
            CREATE TABLE contents_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                section_id INTEGER NOT NULL,
                category_id INTEGER,
                title VARCHAR(255) NOT NULL,
                text TEXT,
                photo_file_id VARCHAR(255),
                video_file_id VARCHAR(255),
                document_file_id VARCHAR(255),
                audio_file_id VARCHAR(255),
                voice_file_id VARCHAR(255),
                button_text VARCHAR(255),
                button_url TEXT,
                button_callback VARCHAR(255),
                order_index INTEGER DEFAULT 0,
                is_active BOOLEAN DEFAULT 1,
                is_pinned BOOLEAN DEFAULT 0,
                show_favorites_button BOOLEAN DEFAULT 1,
                show_icon BOOLEAN DEFAULT 1,
                show_contact_button BOOLEAN DEFAULT 0,
                contact_button_text VARCHAR(100),
                contact_type VARCHAR(20),
                contact_info TEXT,
                contact_request_name BOOLEAN DEFAULT 1,
                contact_request_phone BOOLEAN DEFAULT 1,
                contact_request_message BOOLEAN DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (section_id) REFERENCES sections(id),
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
            """
            
            cursor.execute(create_new_table_sql)
            print("[INFO] Создана новая таблица contents_new")
            
            # Копируем данные из старой таблицы в новую (без contact_request_auto)
            copy_data_sql = """
            INSERT INTO contents_new (
                id, section_id, category_id, title, text, photo_file_id, 
                video_file_id, document_file_id, audio_file_id, voice_file_id,
                button_text, button_url, button_callback, order_index,
                is_active, is_pinned, show_favorites_button, show_icon,
                show_contact_button, contact_button_text, contact_type, contact_info,
                contact_request_name, contact_request_phone, contact_request_message,
                created_at, updated_at
            )
            SELECT 
                id, section_id, category_id, title, text, photo_file_id, 
                video_file_id, document_file_id, audio_file_id, voice_file_id,
                button_text, button_url, button_callback, order_index,
                is_active, is_pinned, show_favorites_button, show_icon,
                show_contact_button, contact_button_text, contact_type, contact_info,
                contact_request_name, contact_request_phone, contact_request_message,
                created_at, updated_at
            FROM contents
            """
            
            cursor.execute(copy_data_sql)
            print("[INFO] Данные скопированы в новую таблицу")
            
            # Удаляем старую таблицу
            cursor.execute("DROP TABLE contents")
            print("[INFO] Старая таблица contents удалена")
            
            # Переименовываем новую таблицу
            cursor.execute("ALTER TABLE contents_new RENAME TO contents")
            print("[INFO] Новая таблица переименована в contents")
            
            # Создаем индексы
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_contents_section_id ON contents(section_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_contents_category_id ON contents(category_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_contents_is_active ON contents(is_active)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_contents_order_index ON contents(order_index)")
            print("[INFO] Индексы созданы")
            
            # Сохраняем изменения
            conn.commit()
            print("[OK] Миграция успешно завершена")
            
        else:
            print("[INFO] Столбец contact_request_auto не найден в таблице contents - миграция не требуется")
        
        conn.close()
        print("[OK] Соединение с базой данных закрыто")
        
    except Exception as e:
        print(f"[ERROR] Ошибка при выполнении миграции: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        sys.exit(1)

if __name__ == "__main__":
    print("[INFO] Начинаем миграцию для удаления столбца contact_request_auto")
    migrate_remove_contact_request_auto()
    print("[INFO] Миграция завершена")

