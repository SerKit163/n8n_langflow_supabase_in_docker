"""
Сервис аналитики
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.models import User, Content, UserAnalytics, ContentAnalytics
from ..database.database import DatabaseService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Сервис для работы с аналитикой"""
    
    def __init__(self, database_service: DatabaseService, config: InfoBotConfig):
        self.db = database_service
        self.config = config
    
    async def get_user_stats(self) -> Dict:
        """Получение статистики пользователей"""
        try:
            async with self.db.get_session() as session:
                # Общее количество пользователей
                total_users = await session.execute(
                    select(func.count(User.id))
                )
                total_users = total_users.scalar() or 0
                
                # Пользователи за последние 7 дней
                week_ago = datetime.utcnow() - timedelta(days=7)
                new_users_week = await session.execute(
                    select(func.count(User.id))
                    .where(User.created_at >= week_ago)
                )
                new_users_week = new_users_week.scalar() or 0
                
                # Активные пользователи за последние 24 часа
                day_ago = datetime.utcnow() - timedelta(days=1)
                active_users_day = await session.execute(
                    select(func.count(User.id))
                    .where(User.last_activity >= day_ago)
                )
                active_users_day = active_users_day.scalar() or 0
                
                return {
                    "total_users": total_users,
                    "new_users_week": new_users_week,
                    "active_users_day": active_users_day
                }
                
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return {}
    
    async def get_content_stats(self) -> Dict:
        """Получение статистики контента"""
        try:
            async with self.db.get_session() as session:
                # Общее количество контента
                total_content = await session.execute(
                    select(func.count(Content.id))
                )
                total_content = total_content.scalar() or 0
                
                # Активный контент
                active_content = await session.execute(
                    select(func.count(Content.id))
                    .where(Content.is_active == True)
                )
                active_content = active_content.scalar() or 0
                
                return {
                    "total_content": total_content,
                    "active_content": active_content
                }
                
        except Exception as e:
            logger.error(f"Error getting content stats: {e}")
            return {}
    
    async def record_content_view(self, content_id: int, user_id: int) -> None:
        """Запись просмотра контента"""
        try:
            async with self.db.get_session() as session:
                # Поиск существующей записи за сегодня
                today = datetime.utcnow().date()
                result = await session.execute(
                    select(ContentAnalytics)
                    .where(ContentAnalytics.content_id == content_id)
                    .where(func.date(ContentAnalytics.date) == today)
                )
                analytics = result.scalar_one_or_none()
                
                if analytics:
                    # Обновление существующей записи
                    analytics.views_count += 1
                else:
                    # Создание новой записи
                    analytics = ContentAnalytics(
                        content_id=content_id,
                        views_count=1
                    )
                    session.add(analytics)
                
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error recording content view: {e}")
    
    async def record_user_activity(self, user_id: int) -> None:
        """Запись активности пользователя"""
        try:
            async with self.db.get_session() as session:
                # Поиск существующей записи за сегодня
                today = datetime.utcnow().date()
                result = await session.execute(
                    select(UserAnalytics)
                    .where(UserAnalytics.user_id == user_id)
                    .where(func.date(UserAnalytics.date) == today)
                )
                analytics = result.scalar_one_or_none()
                
                if analytics:
                    # Обновление существующей записи
                    analytics.total_messages += 1
                    analytics.last_activity = datetime.utcnow()
                else:
                    # Создание новой записи
                    analytics = UserAnalytics(
                        user_id=user_id,
                        total_messages=1,
                        first_activity=datetime.utcnow(),
                        last_activity=datetime.utcnow()
                    )
                    session.add(analytics)
                
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error recording user activity: {e}")
