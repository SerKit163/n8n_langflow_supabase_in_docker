"""
Сервис для работы с избранным
"""

import logging
from typing import List, Optional
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.database import DatabaseService
from ..database.models import Favorite, Content, User
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class FavoriteService:
    """Сервис для работы с избранным"""
    
    def __init__(self, db: DatabaseService, config: InfoBotConfig):
        self.db = db
        self.config = config
    
    async def add_to_favorites(self, user_id: int, content_id: int) -> bool:
        """Добавление контента в избранное"""
        try:
            async with self.db.get_session() as session:
                # Проверяем, есть ли уже в избранном
                existing = await session.execute(
                    select(Favorite).where(
                        Favorite.user_id == user_id,
                        Favorite.content_id == content_id
                    )
                )
                
                if existing.scalar_one_or_none():
                    logger.info(f"Content {content_id} already in favorites for user {user_id}")
                    return True
                
                # Создаем новую запись
                favorite = Favorite(
                    user_id=user_id,
                    content_id=content_id
                )
                
                session.add(favorite)
                await session.commit()
                
                logger.info(f"Added content {content_id} to favorites for user {user_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error adding to favorites: {e}")
            return False
    
    async def remove_from_favorites(self, user_id: int, content_id: int) -> bool:
        """Удаление контента из избранного"""
        try:
            async with self.db.get_session() as session:
                # Удаляем запись
                result = await session.execute(
                    delete(Favorite).where(
                        Favorite.user_id == user_id,
                        Favorite.content_id == content_id
                    )
                )
                
                await session.commit()
                
                if result.rowcount > 0:
                    logger.info(f"Removed content {content_id} from favorites for user {user_id}")
                    return True
                else:
                    logger.info(f"Content {content_id} was not in favorites for user {user_id}")
                    return True  # Считаем успехом, если уже не было в избранном
                
        except Exception as e:
            logger.error(f"Error removing from favorites: {e}")
            return False
    
    async def is_favorite(self, user_id: int, content_id: int) -> bool:
        """Проверка, есть ли контент в избранном"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Favorite).where(
                        Favorite.user_id == user_id,
                        Favorite.content_id == content_id
                    )
                )
                
                return result.scalar_one_or_none() is not None
                
        except Exception as e:
            logger.error(f"Error checking favorite: {e}")
            return False
    
    async def get_user_favorites(self, user_id: int) -> List[Content]:
        """Получение избранного пользователя"""
        try:
            async with self.db.get_session() as session:
                # Получаем контент через избранное
                result = await session.execute(
                    select(Content)
                    .join(Favorite, Content.id == Favorite.content_id)
                    .where(Favorite.user_id == user_id)
                    .where(Content.is_active == True)
                    .where(Content.is_orphaned == False)
                    .order_by(Favorite.created_at.desc())
                )
                
                return list(result.scalars().all())
                
        except Exception as e:
            logger.error(f"Error getting user favorites: {e}")
            return []
    
    async def get_user_favorites_paginated(
        self,
        user_id: int,
        page: int = 1,
        per_page: int = 5
    ) -> tuple[list[Content], int]:
        """Получение избранного пользователя с пагинацией"""
        try:
            async with self.db.get_session() as session:
                from sqlalchemy import func
                
                # Подсчет общего количества
                count_query = (
                    select(func.count(Content.id))
                    .join(Favorite, Content.id == Favorite.content_id)
                    .where(Favorite.user_id == user_id)
                    .where(Content.is_active == True)
                    .where(Content.is_orphaned == False)
                )
                total_result = await session.execute(count_query)
                total = total_result.scalar() or 0

                # Пагинация
                offset = (page - 1) * per_page
                query = (
                    select(Content)
                    .join(Favorite, Content.id == Favorite.content_id)
                    .where(Favorite.user_id == user_id)
                    .where(Content.is_active == True)
                    .where(Content.is_orphaned == False)
                    .order_by(Favorite.created_at.desc())
                    .offset(offset)
                    .limit(per_page)
                )

                result = await session.execute(query)
                items = list(result.scalars().all())
                return items, total
        except Exception as e:
            logger.error(f"Error getting paginated user favorites: {e}")
            return [], 0
    
    async def get_favorites_count(self, user_id: int) -> int:
        """Получение количества избранного у пользователя"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Favorite).where(Favorite.user_id == user_id)
                )
                
                return len(result.scalars().all())
                
        except Exception as e:
            logger.error(f"Error getting favorites count: {e}")
            return 0
