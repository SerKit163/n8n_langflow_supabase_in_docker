# Система миграций базы данных

## Описание

Эта папка содержит миграции базы данных для проекта Info Bot. Система автоматически отслеживает примененные миграции и позволяет безопасно обновлять структуру БД.

## Формат миграций

Все миграции должны:
- Начинаться с префикса `migrate_`
- Иметь расширение `.py`
- Содержать функцию `migrate_database()` или `migrate()`

### Пример миграции

```python
#!/usr/bin/env python3
"""
Миграция: добавление колонки parse_mode в таблицу custom_tags
"""

import asyncio
import logging
import sqlite3
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_database():
    """Применение миграции"""
    db_path = Path('info_bot.db')
    
    if not db_path.exists():
        logger.error(f"База данных {db_path} не найдена!")
        return False
    
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Проверяем, существует ли колонка
        cursor.execute("PRAGMA table_info(custom_tags)")
        columns = {row[1]: row for row in cursor.fetchall()}
        
        if 'parse_mode' not in columns:
            logger.info("Добавляем колонку parse_mode")
            cursor.execute("""
                ALTER TABLE custom_tags
                ADD COLUMN parse_mode VARCHAR(20) DEFAULT 'HTML'
            """)
            conn.commit()
            logger.info("✓ Колонка parse_mode добавлена успешно")
        else:
            logger.info("Колонка parse_mode уже существует")
        
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Ошибка миграции: {e}")
        return False

if __name__ == "__main__":
    migrate_database()
```

## Применение миграций

### Через веб-админку (рекомендуется)

1. Откройте веб-админку: https://your-domain.example
2. Перейдите в раздел **Система**
3. Найдите секцию **Миграции базы данных**
4. Нажмите кнопку **Применить все миграции**

### Автоматическая проверка

При запуске бота (`python main.py`) или веб-админки (`python start_web_admin.py`) система автоматически проверяет наличие ожидающих миграций и выводит предупреждение, если они есть.

## Безопасность

- ✅ Все миграции применяются в транзакциях
- ✅ Откат при ошибке
- ✅ Логирование всех операций
- ✅ Требуется права администратора для применения

## Отслеживание

Все примененные миграции записываются в таблицу `schema_migrations`:
- `version` - версия миграции (имя файла)
- `name` - название миграции
- `description` - описание из docstring
- `applied_at` - дата применения
- `applied_by` - Telegram ID администратора

## Рекомендации

1. **Всегда делайте резервную копию БД** перед применением миграций
2. **Тестируйте миграции** на тестовой БД перед применением на продакшене
3. **Используйте описательные имена** для файлов миграций
4. **Добавляйте docstring** с описанием изменений
5. **Проверяйте существование** колонок/таблиц перед их созданием

