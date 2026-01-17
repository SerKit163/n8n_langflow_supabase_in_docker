"""
Миграция: Добавление таблицы campaigns для хранения рассылок
"""

import sqlite3
from pathlib import Path

def migrate():
    """Добавление таблицы campaigns"""
    # Путь к базе данных
    db_path = Path(__file__).parent / "info_bot.db"
    
    if not db_path.exists():
        print(f"ERROR: База данных не найдена: {db_path}")
        return
    
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Проверяем, существует ли таблица
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='campaigns'")
        table_exists = cursor.fetchone() is not None
        
        if table_exists:
            print("INFO: Таблица campaigns уже существует")
            conn.close()
            return
        
        # Создаем таблицу campaigns
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                title VARCHAR(255) NOT NULL,
                message TEXT NOT NULL,
                target_type VARCHAR(50) NOT NULL DEFAULT 'favorites',
                parse_mode VARCHAR(20) DEFAULT 'HTML',
                status VARCHAR(50) NOT NULL DEFAULT 'draft',
                sent_count INTEGER NOT NULL DEFAULT 0,
                failed_count INTEGER NOT NULL DEFAULT 0,
                total_users INTEGER NOT NULL DEFAULT 0,
                scheduled_at DATETIME,
                sent_at DATETIME,
                is_active BOOLEAN NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL DEFAULT (datetime('now')),
                updated_at DATETIME NOT NULL DEFAULT (datetime('now')),
                created_by BIGINT
            )
        """)
        
        # Создаем индексы
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_campaign_status ON campaigns(status)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_campaign_created_at ON campaigns(created_at)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_campaign_target_type ON campaigns(target_type)
        """)
        
        conn.commit()
        conn.close()
        print("SUCCESS: Таблица campaigns успешно создана")
        
    except Exception as e:
        print(f"ERROR: Ошибка при выполнении миграции: {e}")
        import traceback
        traceback.print_exc()
        raise

if __name__ == "__main__":
    migrate()
