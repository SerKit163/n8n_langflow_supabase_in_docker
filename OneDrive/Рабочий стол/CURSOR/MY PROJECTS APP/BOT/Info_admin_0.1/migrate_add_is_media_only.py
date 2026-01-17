#!/usr/bin/env python3
"""
Миграция для добавления поля is_media_only в таблицу contents
"""

import sqlite3
import sys
import os

# Исправляем кодировку для Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

def migrate_database():
    """Добавляет поле is_media_only в таблицу contents"""
    
    db_path = "info_bot.db"
    
    if not os.path.exists(db_path):
        print(f"❌ База данных {db_path} не найдена!")
        return False
    
    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("[INFO] Проверяем существование поля is_media_only...")
        
        # Проверяем, существует ли уже поле is_media_only
        cursor.execute("PRAGMA table_info(contents)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'is_media_only' in columns:
            print("[OK] Поле is_media_only уже существует в таблице contents")
            return True
        
        print("[INFO] Добавляем поле is_media_only в таблицу contents...")
        
        # Добавляем поле is_media_only
        cursor.execute("""
            ALTER TABLE contents 
            ADD COLUMN is_media_only BOOLEAN DEFAULT 0
        """)
        
        # Обновляем все существующие записи, устанавливая is_media_only = 0 (по умолчанию)
        cursor.execute("""
            UPDATE contents 
            SET is_media_only = 0 
            WHERE is_media_only IS NULL
        """)
        
        # Сохраняем изменения
        conn.commit()
        
        print("[OK] Поле is_media_only успешно добавлено в таблицу contents")
        print("[OK] Все существующие посты получили значение is_media_only = 0 (обычный контент)")
        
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
    print("[INFO] Запуск миграции для добавления поля is_media_only...")
    
    if migrate_database():
        print("[OK] Миграция завершена успешно!")
        sys.exit(0)
    else:
        print("[ERROR] Миграция не удалась!")
        sys.exit(1)

