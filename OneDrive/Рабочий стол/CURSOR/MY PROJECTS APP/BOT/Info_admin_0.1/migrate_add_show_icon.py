#!/usr/bin/env python3
"""
Миграция для добавления поля show_icon в таблицу contents
"""

import sqlite3
import sys
import os

# Исправляем кодировку для Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

def migrate_database():
    """Добавляет поле show_icon в таблицу contents"""
    
    db_path = "info_bot.db"
    
    if not os.path.exists(db_path):
        print(f"❌ База данных {db_path} не найдена!")
        return False
    
    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("[INFO] Проверяем существование поля show_icon...")
        
        # Проверяем, существует ли уже поле show_icon
        cursor.execute("PRAGMA table_info(contents)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'show_icon' in columns:
            print("[OK] Поле show_icon уже существует в таблице contents")
            return True
        
        print("[INFO] Добавляем поле show_icon в таблицу contents...")
        
        # Добавляем поле show_icon
        cursor.execute("""
            ALTER TABLE contents 
            ADD COLUMN show_icon BOOLEAN DEFAULT 1
        """)
        
        # Обновляем все существующие записи, устанавливая show_icon = 1
        cursor.execute("""
            UPDATE contents 
            SET show_icon = 1 
            WHERE show_icon IS NULL
        """)
        
        # Сохраняем изменения
        conn.commit()
        
        print("[OK] Поле show_icon успешно добавлено в таблицу contents")
        print("[OK] Все существующие посты получили значение show_icon = 1 (показывать иконку)")
        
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
    print("[INFO] Запуск миграции для добавления поля show_icon...")
    
    if migrate_database():
        print("[OK] Миграция завершена успешно!")
        sys.exit(0)
    else:
        print("[ERROR] Миграция не удалась!")
        sys.exit(1)
