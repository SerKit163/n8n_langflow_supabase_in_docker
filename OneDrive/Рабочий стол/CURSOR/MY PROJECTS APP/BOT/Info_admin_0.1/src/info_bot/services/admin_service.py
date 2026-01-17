"""
Сервис для работы с администраторами
"""

import logging
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.database import DatabaseService
from ..database.models import Admin

logger = logging.getLogger(__name__)


class AdminService:
    """Сервис для работы с администраторами"""
    
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
    
    async def is_admin(self, telegram_id: int) -> bool:
        """Проверить, является ли пользователь администратором"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(Admin).where(Admin.telegram_id == telegram_id)
                result = await session.execute(stmt)
                admin = result.scalar_one_or_none()
                
                return admin is not None
                
        except Exception as e:
            logger.error(f"Error checking admin status for {telegram_id}: {e}")
            return False
    
    async def get_admin_by_telegram_id(self, telegram_id: int) -> Optional[Admin]:
        """Получить администратора по Telegram ID"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(Admin).where(Admin.telegram_id == telegram_id)
                result = await session.execute(stmt)
                return result.scalar_one_or_none()
                
        except Exception as e:
            logger.error(f"Error getting admin by telegram_id {telegram_id}: {e}")
            return None
    
    async def get_all_admins(self) -> List[Admin]:
        """Получить всех администраторов"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(Admin).order_by(Admin.created_at)
                result = await session.execute(stmt)
                return result.scalars().all()
                
        except Exception as e:
            logger.error(f"Error getting all admins: {e}")
            return []
    
    async def create_admin(self, telegram_id: int, username: str = None, first_name: str = None) -> Optional[Admin]:
        """Создать нового администратора"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, не существует ли уже такой админ
                existing_admin = await self.get_admin_by_telegram_id(telegram_id)
                if existing_admin:
                    logger.warning(f"Admin with telegram_id {telegram_id} already exists")
                    return existing_admin
                
                admin = Admin(
                    telegram_id=telegram_id,
                    username=username,
                    first_name=first_name
                )
                
                session.add(admin)
                await session.commit()
                await session.refresh(admin)
                
                logger.info(f"Created new admin: {telegram_id} ({username or first_name})")
                return admin
                
        except Exception as e:
            logger.error(f"Error creating admin {telegram_id}: {e}")
            return None
    
    async def delete_admin(self, telegram_id: int) -> bool:
        """Удалить администратора"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(Admin).where(Admin.telegram_id == telegram_id)
                result = await session.execute(stmt)
                admin = result.scalar_one_or_none()
                
                if admin:
                    await session.delete(admin)
                    await session.commit()
                    logger.info(f"Deleted admin: {telegram_id}")
                    return True
                else:
                    logger.warning(f"Admin with telegram_id {telegram_id} not found")
                    return False
                
        except Exception as e:
            logger.error(f"Error deleting admin {telegram_id}: {e}")
            return False

