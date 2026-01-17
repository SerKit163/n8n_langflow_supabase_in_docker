"""
Сервис для работы с пользователями
"""

import logging
from datetime import datetime
from typing import Optional, List
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.models import User
from ..database.database import DatabaseService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class UserService:
    """Сервис для работы с пользователями"""
    
    def __init__(self, database_service: DatabaseService, config: InfoBotConfig):
        self.db = database_service
        self.config = config
    
    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Получение пользователя по Telegram ID"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(User).where(User.telegram_id == telegram_id)
                )
                return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting user by telegram_id {telegram_id}: {e}")
            return None
    
    async def get_or_create_user(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: str = "",
        last_name: Optional[str] = None,
        is_bot: bool = False,
        language_code: Optional[str] = None,
        is_premium: bool = False,
        can_join_groups: Optional[bool] = None,
        can_read_all_group_messages: Optional[bool] = None,
        supports_inline_queries: Optional[bool] = None,
        can_connect_to_business: Optional[bool] = None,
        added_to_attachment_menu: Optional[bool] = None
    ) -> User:
        """Получение или создание пользователя"""
        try:
            async with self.db.get_session() as session:
                # Поиск существующего пользователя
                result = await session.execute(
                    select(User).where(User.telegram_id == telegram_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    # Обновление данных существующего пользователя
                    user.username = username
                    user.first_name = first_name
                    user.last_name = last_name
                    user.language_code = language_code
                    user.last_activity = datetime.utcnow()
                    user.updated_at = datetime.utcnow()
                    
                    # Обновление дополнительной информации (только если значения не None)
                    if is_premium is not None:
                        user.is_premium = is_premium
                    if can_join_groups is not None:
                        user.can_join_groups = can_join_groups
                    if can_read_all_group_messages is not None:
                        user.can_read_all_group_messages = can_read_all_group_messages
                    if supports_inline_queries is not None:
                        user.supports_inline_queries = supports_inline_queries
                    if can_connect_to_business is not None:
                        user.can_connect_to_business = can_connect_to_business
                    if added_to_attachment_menu is not None:
                        user.added_to_attachment_menu = added_to_attachment_menu
                    
                    await session.commit()
                    logger.info(f"Updated user {telegram_id}")
                else:
                    # Создание нового пользователя
                    user = User(
                        telegram_id=telegram_id,
                        username=username,
                        first_name=first_name,
                        last_name=last_name,
                        is_bot=is_bot,
                        language_code=language_code,
                        is_premium=is_premium,
                        can_join_groups=can_join_groups,
                        can_read_all_group_messages=can_read_all_group_messages,
                        supports_inline_queries=supports_inline_queries,
                        can_connect_to_business=can_connect_to_business,
                        added_to_attachment_menu=added_to_attachment_menu,
                        last_activity=datetime.utcnow()
                    )
                    session.add(user)
                    await session.commit()
                    logger.info(f"Created new user {telegram_id}")
                
                return user
                
        except Exception as e:
            logger.error(f"Error creating/updating user {telegram_id}: {e}")
            raise
    
    async def update_user_activity(self, telegram_id: int) -> None:
        """Обновление времени последней активности пользователя"""
        try:
            async with self.db.get_session() as session:
                await session.execute(
                    update(User)
                    .where(User.telegram_id == telegram_id)
                    .values(
                        last_activity=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                )
        except Exception as e:
            logger.error(f"Error updating user activity {telegram_id}: {e}")
    
    async def get_all_users(self, limit: int = 100, offset: int = 0) -> List[User]:
        """Получение списка всех пользователей"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(User)
                    .order_by(User.created_at.desc())
                    .limit(limit)
                    .offset(offset)
                )
                return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            return []
    
    async def get_users_count(self) -> int:
        """Получение общего количества пользователей"""
        try:
            async with self.db.get_session() as session:
                from sqlalchemy import func
                result = await session.execute(
                    select(func.count(User.id))
                )
                return result.scalar() or 0
        except Exception as e:
            logger.error(f"Error getting users count: {e}")
            return 0
    
    async def is_admin(self, telegram_id: int) -> bool:
        """Проверка, является ли пользователь администратором"""
        return telegram_id in self.config.admin_telegram_ids
