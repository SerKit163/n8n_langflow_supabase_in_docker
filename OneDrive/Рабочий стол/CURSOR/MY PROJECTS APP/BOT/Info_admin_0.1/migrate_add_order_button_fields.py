#!/usr/bin/env python3
"""
Миграция для добавления полей кнопки "Заказать" в таблицу contents
"""

import sqlite3
import os

def migrate_database():
    """Добавляет поля кнопки заказа в таблицу contents"""
    
    db_path = 'info_bot.db'
    
    if not os.path.exists(db_path):
        print(f"[ERROR] База данных {db_path} не найдена")
        return False
    
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Получаем список всех колонок
        cursor.execute("PRAGMA table_info(contents)")
        columns = [row[1] for row in cursor.fetchall()]
        
        print(f"[INFO] Текущие колонки в таблице contents: {len(columns)}")
        
        # Определяем поля для добавления
        order_fields = [
            ('show_order_button', 'BOOLEAN DEFAULT 0'),
            ('order_button_text', 'VARCHAR(100)')
        ]
        
        # Добавляем отсутствующие поля
        for field_name, field_type in order_fields:
            if field_name not in columns:
                print(f"[INFO] Добавляем поле {field_name}...")
                cursor.execute(f"""
                    ALTER TABLE contents 
                    ADD COLUMN {field_name} {field_type}
                """)
            else:
                print(f"[INFO] Поле {field_name} уже существует")
        
        # Сохраняем изменения
        conn.commit()
        
        print("[OK] Поля кнопки 'Заказать' успешно добавлены в таблицу contents")
        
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
    print("=" * 60)
    print("Миграция: Добавление полей кнопки 'Заказать'")
    print("=" * 60)
    
    if migrate_database():
        print("\n[OK] Миграция успешно завершена")
    else:
        print("\n[ERROR] Миграция завершена с ошибками")
        exit(1)
