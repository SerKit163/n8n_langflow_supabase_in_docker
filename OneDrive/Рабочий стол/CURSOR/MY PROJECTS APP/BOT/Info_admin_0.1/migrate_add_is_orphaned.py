#!/usr/bin/env python3
"""
Миграция для добавления поля is_orphaned в таблицы categories и contents
"""

import sqlite3
import sys
import os

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

def migrate_database():
    db_path = "info_bot.db"
    if not os.path.exists(db_path):
        print(f"❌ База данных {db_path} не найдена!")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Проверяем и добавляем is_orphaned в categories
        print("[INFO] Проверяем существование поля is_orphaned в categories...")
        cursor.execute("PRAGMA table_info(categories)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'is_orphaned' not in columns:
            print("[INFO] Добавляем поле is_orphaned в таблицу categories...")
            cursor.execute("""
                ALTER TABLE categories 
                ADD COLUMN is_orphaned BOOLEAN DEFAULT 0
            """)
            print("[OK] Поле is_orphaned успешно добавлено в таблицу categories")
        else:
            print("[OK] Поле is_orphaned уже существует в таблице categories")
        
        # Проверяем и добавляем is_orphaned в contents
        print("[INFO] Проверяем существование поля is_orphaned в contents...")
        cursor.execute("PRAGMA table_info(contents)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'is_orphaned' not in columns:
            print("[INFO] Добавляем поле is_orphaned в таблицу contents...")
            cursor.execute("""
                ALTER TABLE contents 
                ADD COLUMN is_orphaned BOOLEAN DEFAULT 0
            """)
            print("[OK] Поле is_orphaned успешно добавлено в таблицу contents")
        else:
            print("[OK] Поле is_orphaned уже существует в таблице contents")
        
        conn.commit()
        print("[OK] Миграция завершена успешно!")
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
    print("[INFO] Запуск миграции для добавления поля is_orphaned...")
    if migrate_database():
        print("[OK] Миграция завершена успешно!")
        sys.exit(0)
    else:
        print("[ERROR] Миграция не удалась!")
        sys.exit(1)
