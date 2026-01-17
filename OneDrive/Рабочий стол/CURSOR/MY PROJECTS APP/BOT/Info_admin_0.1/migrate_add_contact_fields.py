#!/usr/bin/env python3
"""
Миграция для добавления полей кнопки связи в таблицу contents
"""

import sqlite3
import sys
import os

# Исправляем кодировку для Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

def migrate_database():
    """Добавляет поля кнопки связи в таблицу contents"""
    
    db_path = "info_bot.db"
    
    if not os.path.exists(db_path):
        print(f"[ERROR] База данных {db_path} не найдена!")
        return False
    
    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("[INFO] Проверяем существование полей кнопки связи...")
        
        # Проверяем, существуют ли уже поля кнопки связи
        cursor.execute("PRAGMA table_info(contents)")
        columns = [column[1] for column in cursor.fetchall()]
        
        contact_fields = [
            'show_contact_button',
            'contact_button_text', 
            'contact_type',
            'contact_info',
            'contact_request_name',
            'contact_request_phone',
            'contact_request_message',
            'contact_request_auto'
        ]
        
        existing_fields = [field for field in contact_fields if field in columns]
        
        if len(existing_fields) == len(contact_fields):
            print("[OK] Все поля кнопки связи уже существуют в таблице contents")
            return True
        
        print(f"[INFO] Найдено {len(existing_fields)} из {len(contact_fields)} полей")
        print(f"[INFO] Отсутствующие поля: {[field for field in contact_fields if field not in columns]}")
        
        # Добавляем отсутствующие поля
        fields_to_add = [
            ('show_contact_button', 'BOOLEAN DEFAULT 0'),
            ('contact_button_text', 'VARCHAR(100)'),
            ('contact_type', 'VARCHAR(20)'),
            ('contact_info', 'TEXT'),
            ('contact_request_name', 'BOOLEAN DEFAULT 1'),
            ('contact_request_phone', 'BOOLEAN DEFAULT 1'),
            ('contact_request_message', 'BOOLEAN DEFAULT 1'),
            ('contact_request_auto', 'BOOLEAN DEFAULT 1')
        ]
        
        for field_name, field_type in fields_to_add:
            if field_name not in columns:
                print(f"[INFO] Добавляем поле {field_name}...")
                cursor.execute(f"""
                    ALTER TABLE contents 
                    ADD COLUMN {field_name} {field_type}
                """)
        
        # Обновляем значения по умолчанию для boolean полей
        boolean_fields = [
            'contact_request_name',
            'contact_request_phone', 
            'contact_request_message',
            'contact_request_auto'
        ]
        
        for field in boolean_fields:
            cursor.execute(f"""
                UPDATE contents 
                SET {field} = 1 
                WHERE {field} IS NULL
            """)
        
        # Сохраняем изменения
        conn.commit()
        
        print("[OK] Поля кнопки связи успешно добавлены в таблицу contents")
        print("[OK] Все существующие посты получили значения по умолчанию")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Ошибка при миграции: {e}")
        if conn:
            conn.rollback()
        return False
        
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("[INFO] Запуск миграции для добавления полей кнопки связи...")
    
    if migrate_database():
        print("[OK] Миграция завершена успешно!")
        sys.exit(0)
    else:
        print("[ERROR] Миграция не удалась!")
        sys.exit(1)

