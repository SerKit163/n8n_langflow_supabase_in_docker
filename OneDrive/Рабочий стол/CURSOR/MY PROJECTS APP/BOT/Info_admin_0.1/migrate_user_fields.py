"""
Миграция для добавления дополнительных полей в таблицу users
"""

import asyncio
import logging
from sqlalchemy import text
from src.info_bot.database.database import DatabaseService

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def migrate_user_fields():
    """Добавление дополнительных полей в таблицу users"""
    try:
        # Подключение к базе данных
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        async with db_service.get_session() as session:
            # Проверяем, существуют ли уже новые поля
            result = await session.execute(text("PRAGMA table_info(users)"))
            columns = [row[1] for row in result.fetchall()]
            
            new_fields = [
                "can_join_groups",
                "can_read_all_group_messages", 
                "supports_inline_queries",
                "can_connect_to_business",
                "added_to_attachment_menu"
            ]
            
            for field in new_fields:
                if field not in columns:
                    logger.info(f"Добавление поля {field} в таблицу users...")
                    await session.execute(text(f"ALTER TABLE users ADD COLUMN {field} BOOLEAN"))
                    logger.info(f"✅ Поле {field} добавлено")
                else:
                    logger.info(f"⚠️ Поле {field} уже существует")
            
            await session.commit()
            logger.info("🎉 Миграция завершена успешно!")
            
    except Exception as e:
        logger.error(f"❌ Ошибка миграции: {e}")
        raise
    finally:
        if 'db_service' in locals():
            await db_service.close()

async def main():
    """Основная функция"""
    print("🔄 Миграция дополнительных полей пользователей")
    print("=" * 50)
    
    try:
        await migrate_user_fields()
        print("\n✅ Миграция завершена успешно!")
        print("💡 Теперь в таблице users доступны дополнительные поля из Telegram")
    except Exception as e:
        print(f"\n❌ Ошибка миграции: {e}")

if __name__ == '__main__':
    asyncio.run(main())
