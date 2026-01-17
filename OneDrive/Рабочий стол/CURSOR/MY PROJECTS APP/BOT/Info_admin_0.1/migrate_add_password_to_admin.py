"""
Миграция: Добавление поля password_hash в таблицу admins
"""

import asyncio
import logging
from sqlalchemy import text
from src.info_bot.database.database import DatabaseService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def migrate():
    """Добавление поля password_hash в таблицу admins"""
    try:
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        async with db_service.get_session() as session:
            # Проверяем, существует ли колонка
            check_query = text("""
                SELECT COUNT(*) as count 
                FROM pragma_table_info('admins') 
                WHERE name = 'password_hash'
            """)
            result = await session.execute(check_query)
            count = result.scalar()
            
            if count == 0:
                # Добавляем колонку password_hash
                alter_query = text("""
                    ALTER TABLE admins 
                    ADD COLUMN password_hash VARCHAR(255) NULL
                """)
                await session.execute(alter_query)
                await session.commit()
                logger.info("✅ Колонка password_hash успешно добавлена в таблицу admins")
            else:
                logger.info("ℹ️ Колонка password_hash уже существует в таблице admins")
        
        await db_service.close()
        
    except Exception as e:
        logger.error(f"❌ Ошибка при выполнении миграции: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(migrate())
