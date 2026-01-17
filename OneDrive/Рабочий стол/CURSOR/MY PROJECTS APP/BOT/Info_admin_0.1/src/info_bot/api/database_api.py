"""
API для работы с базой данных
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy import select, func, desc, and_, delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.database import DatabaseService, get_database_url
from ..database.models import User, Section, Content, Favorite, UserAnalytics, ContentAnalytics, Category, Admin, BotSettings, WelcomeMessage, PendingFileId, CustomTag, Campaign, BotInstance, NotificationPreferences
from ..core.config import InfoBotConfig
from ..services.migration_service import MigrationService

logger = logging.getLogger(__name__)


class DatabaseAPI:
    """API для работы с базой данных"""
    
    def __init__(self, database_url: str = ""):
        self.database_url = database_url or get_database_url()
        self.db_service = None
        self.migration_service = None
    
    async def initialize(self):
        """Инициализация подключения к базе данных"""
        try:
            self.db_service = DatabaseService(self.database_url)
            await self.db_service.initialize()
            
            # Инициализируем сервис миграций
            self.migration_service = MigrationService(self.db_service)
            await self.migration_service.initialize()
            
            logger.info("Database API initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing Database API: {e}")
            raise
    
    async def close(self):
        """Закрытие подключения к базе данных"""
        if self.db_service:
            await self.db_service.close()
    
    async def get_stats(self) -> Dict[str, Any]:
        """Получение общей статистики"""
        try:
            async with self.db_service.get_session() as session:
                now = datetime.utcnow()
                day_ago = now - timedelta(days=1)
                week_ago = now - timedelta(days=7)

                # Статистика пользователей
                users_count = await session.scalar(select(func.count(User.id))) or 0
                new_users_week = await session.scalar(
                    select(func.count(User.id)).where(User.created_at >= week_ago)
                ) or 0
                active_users_day = await session.scalar(
                    select(func.count(User.id)).where(User.last_activity >= day_ago)
                ) or 0

                # Статистика персонала
                staff_total = await session.scalar(select(func.count(Admin.id))) or 0
                staff_active = await session.scalar(
                    select(func.count(Admin.id)).where(Admin.is_active == True)
                ) or 0
                admins_count = await session.scalar(
                    select(func.count(Admin.id)).where(Admin.role == "admin")
                ) or 0
                editors_count = await session.scalar(
                    select(func.count(Admin.id)).where(Admin.role == "editor")
                ) or 0
                super_admins_count = await session.scalar(
                    select(func.count(Admin.id)).where(Admin.is_super_admin == True)
                ) or 0

                # Статистика контента
                total_content = await session.scalar(select(func.count(Content.id))) or 0
                active_content = await session.scalar(
                    select(func.count(Content.id)).where(Content.is_active == True)
                ) or 0
                total_sections = await session.scalar(select(func.count(Section.id))) or 0
                active_sections = await session.scalar(
                    select(func.count(Section.id)).where(Section.is_active == True)
                ) or 0
                total_categories = await session.scalar(select(func.count(Category.id))) or 0
                active_categories = await session.scalar(
                    select(func.count(Category.id)).where(Category.is_active == True)
                ) or 0

                # Статистика просмотров
                total_views = await session.scalar(
                    select(func.coalesce(func.sum(ContentAnalytics.views_count), 0))
                ) or 0
                views_today = await session.scalar(
                    select(func.coalesce(func.sum(ContentAnalytics.views_count), 0))
                    .where(ContentAnalytics.date >= day_ago)
                ) or 0

                # Самый популярный контент по просмотрам
                popular_result = await session.execute(
                    select(
                        Content.title,
                        func.coalesce(func.sum(ContentAnalytics.views_count), 0).label("views")
                    )
                    .outerjoin(ContentAnalytics, Content.id == ContentAnalytics.content_id)
                    .group_by(Content.id, Content.title)
                    .order_by(desc("views"))
                    .limit(1)
                )
                popular_row = popular_result.first()
                popular_title = popular_row.title if popular_row else None

                return {
                    "users": {
                        "total": users_count,
                        "new_week": new_users_week,
                        "active_day": active_users_day
                    },
                    "staff": {
                        "total": staff_total,
                        "active": staff_active,
                        "admins": admins_count,
                        "editors": editors_count,
                        "super_admins": super_admins_count
                    },
                    "content": {
                        "total": total_content,
                        "active": active_content
                    },
                    "sections": {
                        "total": total_sections,
                        "active": active_sections
                    },
                    "categories": {
                        "total": total_categories,
                        "active": active_categories
                    },
                    "analytics": {
                        "total_views": total_views,
                        "views_today": views_today,
                        "popular_content": popular_title
                    }
                }
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}
    
    async def get_sections(self, page: int = 1, per_page: int = 10, 
                          include_inactive: bool = False) -> Dict[str, Any]:
        """Получение разделов с пагинацией"""
        try:
            async with self.db_service.get_session() as session:
                # Базовый запрос
                query = select(Section)
                
                # Фильтр по активности
                if not include_inactive:
                    query = query.where(Section.is_active == True)
                
                # Подсчет общего количества
                total_count = await session.scalar(
                    select(func.count(Section.id)).where(
                        Section.is_active == True if not include_inactive else True
                    )
                )
                
                # Пагинация
                offset = (page - 1) * per_page
                query = query.order_by(Section.order_index, Section.created_at).offset(offset).limit(per_page)
                
                result = await session.execute(query)
                sections = result.scalars().all()
                
                sections_data = []
                for section in sections:
                    # Подсчет контента в разделе
                    content_count = await session.scalar(
                        select(func.count(Content.id)).where(Content.section_id == section.id)
                    )
                    
                    # Подсчет категорий в разделе
                    categories_count = await session.scalar(
                        select(func.count(Category.id)).where(Category.section_id == section.id)
                    )
                    
                    sections_data.append({
                        "id": section.id,
                        "title": section.title,
                        "description": section.description,
                        "emoji": section.emoji,
                        "button_text": section.button_text,
                        "button_emoji": section.button_emoji,
                        "is_active": section.is_active,
                        "show_in_menu": section.show_in_menu,
                        "order_index": section.order_index,
                        "content_count": content_count,
                        "categories_count": categories_count,
                        "created_at": section.created_at.isoformat(),
                        "updated_at": section.updated_at.isoformat()
                    })
                
                # Расчет пагинации
                total_pages = (total_count + per_page - 1) // per_page
                
                return {
                    "sections": sections_data,
                    "pagination": {
                        "page": page,
                        "per_page": per_page,
                        "total": total_count,
                        "total_pages": total_pages,
                        "has_next": page < total_pages,
                        "has_prev": page > 1
                    }
                }
        except Exception as e:
            logger.error(f"Error getting sections: {e}")
            return {"sections": [], "pagination": {"page": 1, "per_page": 10, "total": 0, "total_pages": 0, "has_next": False, "has_prev": False}}
    
    async def get_section_by_id(self, section_id: int) -> Optional[Dict[str, Any]]:
        """Получение раздела по ID"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Section).where(Section.id == section_id)
                )
                section = result.scalar_one_or_none()
                
                if not section:
                    return None
                
                # Подсчет контента в разделе
                content_count = await session.scalar(
                    select(func.count(Content.id)).where(Content.section_id == section.id)
                )
                
                return {
                    "id": section.id,
                    "title": section.title,
                    "description": section.description,
                    "emoji": section.emoji,
                    "button_text": section.button_text,
                    "button_emoji": section.button_emoji,
                    "is_active": section.is_active,
                    "show_in_menu": section.show_in_menu,
                    "order_index": section.order_index,
                    "content_count": content_count,
                    "created_at": section.created_at.isoformat(),
                    "updated_at": section.updated_at.isoformat()
                }
        except Exception as e:
            logger.error(f"Error getting section by ID: {e}")
            return None
    
    async def create_section(self, title: str, description: str = None, emoji: str = None, 
                           button_text: str = None, button_emoji: str = None, 
                           order_index: int = None, is_active: bool = True) -> Optional[Dict[str, Any]]:
        """
        Создание нового раздела с защитой от race condition.
        
        При одновременном создании разделов несколькими пользователями используется
        атомарная операция для получения следующего order_index с использованием
        timestamp-based fallback для предотвращения конфликтов.
        """
        import time
        
        try:
            async with self.db_service.get_session() as session:
                # Проверка на дубликат по названию (только title)
                existing = await session.scalar(
                    select(Section.id).where(Section.title == title)
                )
                if existing:
                    return {"error": f"Раздел с таким названием '{title}' уже существует"}
                
                # Получение максимального order_index с защитой от race condition
                if order_index is None or order_index == 0:
                    # Получаем максимальный order_index
                    max_order = await session.scalar(
                        select(func.max(Section.order_index))
                    ) or 0
                    
                    # Добавляем микросекунды к order_index для уникальности при одновременных запросах
                    # Это гарантирует, что даже при race condition order_index будет уникальным
                    timestamp_suffix = int(time.time() * 1000) % 1000  # Последние 3 цифры миллисекунд
                    order_index = (max_order + 1) * 1000 + timestamp_suffix
                
                section = Section(
                    title=title,
                    description=description,
                    emoji=emoji,
                    button_text=button_text or title,
                    button_emoji=button_emoji or emoji,
                    order_index=order_index,
                    is_active=is_active
                )
                
                session.add(section)
                await session.commit()
                await session.refresh(section)
                
                logger.info(f"Created section '{title}' with order_index={order_index}")
                
                return {
                    "id": section.id,
                    "title": section.title,
                    "description": section.description,
                    "emoji": section.emoji,
                    "button_text": section.button_text,
                    "button_emoji": section.button_emoji,
                    "is_active": section.is_active,
                    "show_in_menu": section.show_in_menu,
                    "order_index": section.order_index,
                    "created_at": section.created_at.isoformat()
                }
        except Exception as e:
            logger.error(f"Error creating section: {e}")
            return None
    
    async def update_section(self, section_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        """Обновление раздела"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Section).where(Section.id == section_id)
                )
                section = result.scalar_one_or_none()
                
                if not section:
                    return None
                
                # Проверка уникальности названия при обновлении
                if 'title' in kwargs and kwargs['title'] != section.title:
                    existing = await session.scalar(
                        select(Section.id).where(
                            and_(
                                Section.title == kwargs['title'],
                                Section.id != section_id
                            )
                        )
                    )
                    if existing:
                        return {"error": f"Раздел с таким названием '{kwargs['title']}' уже существует"}
                
                # Обновление полей (разрешаем очистку: пишем даже None/пустое)
                for key, value in kwargs.items():
                    if hasattr(section, key):
                        setattr(section, key, value)
                
                await session.commit()
                await session.refresh(section)
                
                return {
                    "id": section.id,
                    "title": section.title,
                    "description": section.description,
                    "emoji": section.emoji,
                    "button_text": section.button_text,
                    "button_emoji": section.button_emoji,
                    "show_in_menu": section.show_in_menu,
                    "is_active": section.is_active,
                    "order_index": section.order_index,
                    "updated_at": section.updated_at.isoformat() if section.updated_at else None
                }
        except Exception as e:
            logger.error(f"Error updating section: {e}")
            return None
    
    async def delete_section(self, section_id: int, delete_related: bool = True) -> Dict[str, Any]:
        """Удаление раздела
        
        Args:
            section_id: ID раздела для удаления
            delete_related: Если True - удаляет все связанные категории и контент.
                          Если False - помечает их как is_orphaned=True и is_active=False
        
        Returns:
            Dict с результатом операции
        """
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Section).where(Section.id == section_id)
                )
                section = result.scalar_one_or_none()
                
                if not section:
                    return {"success": False, "error": "Раздел не найден"}
                
                # Получаем все категории и контент раздела
                categories_result = await session.execute(
                    select(Category).where(Category.section_id == section_id)
                )
                categories = categories_result.scalars().all()
                
                contents_result = await session.execute(
                    select(Content).where(Content.section_id == section_id)
                )
                contents = contents_result.scalars().all()
                
                if delete_related:
                    # Удаляем все связанное
                    for content in contents:
                        await session.delete(content)
                    for category in categories:
                        # Удаляем контент категорий
                        category_contents_result = await session.execute(
                            select(Content).where(Content.category_id == category.id)
                        )
                        category_contents = category_contents_result.scalars().all()
                        for cat_content in category_contents:
                            await session.delete(cat_content)
                        await session.delete(category)
                else:
                    # Помечаем как "без структуры" и деактивируем
                    for category in categories:
                        category.is_active = False
                        category.is_orphaned = True
                        category.section_id = None  # Убираем привязку к разделу
                        # Также помечаем дочерние категории
                        children_result = await session.execute(
                            select(Category).where(Category.parent_id == category.id)
                        )
                        children = children_result.scalars().all()
                        for child in children:
                            child.is_active = False
                            child.is_orphaned = True
                            child.section_id = None  # Убираем привязку к разделу
                    
                    for content in contents:
                        content.is_active = False
                        content.is_orphaned = True
                        content.section_id = None  # Убираем привязку к разделу
                    
                    # Помечаем контент категорий
                    for category in categories:
                        category_contents_result = await session.execute(
                            select(Content).where(Content.category_id == category.id)
                        )
                        category_contents = category_contents_result.scalars().all()
                        for cat_content in category_contents:
                            cat_content.is_active = False
                            cat_content.is_orphaned = True
                            cat_content.section_id = None  # Убираем привязку к разделу
                            cat_content.category_id = None  # Убираем привязку к категории
                
                # Удаляем сам раздел
                await session.delete(section)
                await session.commit()
                
                return {
                    "success": True,
                    "deleted": delete_related,
                    "categories_count": len(categories),
                    "contents_count": len(contents)
                }
        except Exception as e:
            logger.error(f"Error deleting section: {e}")
            return {"success": False, "error": str(e)}
    
    async def toggle_section_status(self, section_id: int) -> Optional[Dict[str, Any]]:
        """Переключение статуса активности раздела"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Section).where(Section.id == section_id)
                )
                section = result.scalar_one_or_none()
                
                if not section:
                    return None
                
                # Переключаем статус
                section.is_active = not section.is_active
                await session.commit()
                await session.refresh(section)
                
                return {
                    "id": section.id,
                    "title": section.title,
                    "is_active": section.is_active,
                    "updated_at": section.updated_at.isoformat()
                }
        except Exception as e:
            logger.error(f"Error toggling section status: {e}")
            return None
    
    async def reorder_sections(self, section_orders: List[Dict[str, int]]) -> bool:
        """Изменение порядка разделов"""
        try:
            async with self.db_service.get_session() as session:
                for section_data in section_orders:
                    section_id = section_data.get('id')
                    new_order = section_data.get('order_index')
                    
                    if section_id and new_order is not None:
                        result = await session.execute(
                            select(Section).where(Section.id == section_id)
                        )
                        section = result.scalar_one_or_none()
                        
                        if section:
                            section.order_index = new_order
                
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error reordering sections: {e}")
            return False
    
    async def get_all_sections_for_reorder(self) -> List[Dict[str, Any]]:
        """Получение всех разделов для перетаскивания"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Section).order_by(Section.order_index, Section.created_at)
                )
                sections = result.scalars().all()
                
                sections_data = []
                for section in sections:
                    sections_data.append({
                        "id": section.id,
                        "title": section.title,
                        "emoji": section.emoji,
                        "is_active": section.is_active,
                        "order_index": section.order_index
                    })
                
                return sections_data
        except Exception as e:
            logger.error(f"Error getting sections for reorder: {e}")
            return []
    
    async def get_content_by_section(self, section_id: int) -> List[Dict[str, Any]]:
        """Получение контента раздела"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Content).where(Content.section_id == section_id)
                    .order_by(Content.order_index, Content.created_at)
                )
                contents = result.scalars().all()
                
                contents_data = []
                for content in contents:
                    contents_data.append({
                        "id": content.id,
                        "title": content.title,
                        "text": content.text,
                        "photo_file_id": content.photo_file_id,
                        "video_file_id": content.video_file_id,
                        "document_file_id": content.document_file_id,
                        "button_text": content.button_text,
                        "button_url": content.button_url,
                        "button_callback": content.button_callback,
                        "is_active": content.is_active,
                        "order_index": content.order_index,
                        "created_at": content.created_at.isoformat(),
                        "updated_at": content.updated_at.isoformat()
                    })
                
                return contents_data
        except Exception as e:
            logger.error(f"Error getting content by section: {e}")
            return []
    
    async def get_users(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Получение списка пользователей"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(User).order_by(desc(User.created_at)).limit(limit)
                )
                users = result.scalars().all()
                
                users_data = []
                for user in users:
                    users_data.append({
                        "id": user.id,
                        "telegram_id": user.telegram_id,
                        "username": user.username,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "is_premium": user.is_premium,
                        "is_active": user.is_active,
                        "created_at": user.created_at.isoformat(),
                        "updated_at": user.updated_at.isoformat() if user.updated_at else user.created_at.isoformat(),
                        "last_activity": user.last_activity.isoformat() if user.last_activity else None
                    })
                
                return users_data
        except Exception as e:
            logger.error(f"Error getting users: {e}")
            return []

    async def update_user_status(self, user_id: int, is_active: bool) -> bool:
        """Обновление статуса пользователя (активен/заблокирован)"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(User).where(User.id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    user.is_active = is_active
                    user.updated_at = datetime.utcnow()
                    await session.commit()
                    logger.info(f"User {user_id} status updated to {'active' if is_active else 'inactive'}")
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Error updating user status: {e}")
            return False

    # Методы для категорий
    async def get_categories(self, page: int = 1, per_page: int = 10, include_inactive: bool = False, section_id: Optional[int] = None, parent_id: Optional[int] = None) -> Dict[str, Any]:
        """Получение списка категорий с пагинацией и поддержкой вложенности"""
        try:
            async with self.db_service.get_session() as session:
                # Базовый запрос
                query = select(Category)
                
                # Фильтры
                if not include_inactive:
                    query = query.where(Category.is_active == True)
                
                if section_id:
                    query = query.where(Category.section_id == section_id)
                
                if parent_id is not None:
                    query = query.where(Category.parent_id == parent_id)
                
                # Подсчет общего количества
                count_query = select(func.count(Category.id))
                if not include_inactive:
                    count_query = count_query.where(Category.is_active == True)
                if section_id:
                    count_query = count_query.where(Category.section_id == section_id)
                if parent_id is not None:
                    count_query = count_query.where(Category.parent_id == parent_id)
                
                total_result = await session.execute(count_query)
                total = total_result.scalar()
                
                # Пагинация
                offset = (page - 1) * per_page
                query = query.order_by(Category.order_index).offset(offset).limit(per_page)
                
                try:
                    result = await session.execute(query)
                    categories = result.scalars().all()
                except Exception as e:
                    logger.error(f"Error executing categories query: {e}", exc_info=True)
                    return {
                        "categories": [],
                        "pagination": {
                            "page": page,
                            "per_page": per_page,
                            "total": 0,
                            "total_pages": 0,
                            "has_prev": False,
                            "has_next": False
                        }
                    }
                
                # Преобразование в словари
                categories_data = []
                logger.debug(f"Processing {len(categories)} categories")
                for category in categories:
                    try:
                        # Получаем информацию о разделе (может быть None для orphaned категорий)
                        section_title = "Без структуры"
                        if category.section_id:
                            section_result = await session.execute(
                                select(Section).where(Section.id == category.section_id)
                            )
                            section = section_result.scalar_one_or_none()
                            section_title = section.title if section else "Без структуры"
                        else:
                            section_title = "Без структуры"
                        
                        # Подсчитываем количество постов в категории
                        content_count_result = await session.execute(
                            select(func.count(Content.id)).where(Content.category_id == category.id)
                        )
                        content_count = content_count_result.scalar()
                        
                        # Безопасная обработка datetime
                        created_at_str = None
                        updated_at_str = None
                        try:
                            if category.created_at:
                                if isinstance(category.created_at, str):
                                    created_at_str = category.created_at
                                else:
                                    created_at_str = category.created_at.isoformat()
                        except Exception as e:
                            logger.warning(f"Error converting created_at for category {category.id}: {e}")
                        
                        try:
                            if category.updated_at:
                                if isinstance(category.updated_at, str):
                                    updated_at_str = category.updated_at
                                else:
                                    updated_at_str = category.updated_at.isoformat()
                        except Exception as e:
                            logger.warning(f"Error converting updated_at for category {category.id}: {e}")
                        
                        categories_data.append({
                            "id": category.id,
                            "section_id": category.section_id,
                            "section_title": section_title,
                            "parent_id": category.parent_id,
                            "title": category.title,
                            "description": category.description,
                            "emoji": category.emoji,
                            "button_text": category.button_text,
                            "button_emoji": category.button_emoji,
                            "order_index": category.order_index,
                            "is_active": category.is_active,
                            "is_orphaned": category.is_orphaned,
                            "show_in_menu": category.show_in_menu,
                            "contents_count": content_count,
                            "created_at": created_at_str,
                            "updated_at": updated_at_str
                        })
                    except Exception as e:
                        logger.error(f"Error processing category {category.id}: {e}", exc_info=True)
                        continue
                
                # Расчет пагинации
                total_pages = (total + per_page - 1) // per_page
                has_prev = page > 1
                has_next = page < total_pages
                
                logger.debug(f"Returning {len(categories_data)} categories, total: {total}")
                
                return {
                    "categories": categories_data,
                    "pagination": {
                        "page": page,
                        "per_page": per_page,
                        "total": total,
                        "total_pages": total_pages,
                        "has_prev": has_prev,
                        "has_next": has_next
                    }
                }
        except Exception as e:
            logger.error(f"Error getting categories: {e}", exc_info=True)
            return {"categories": [], "pagination": {"page": 1, "per_page": per_page, "total": 0, "total_pages": 0, "has_prev": False, "has_next": False}}
    
    async def get_categories_tree(self, section_id: Optional[int] = None, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """Получение категорий в виде дерева"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем все категории
                query = select(Category)
                
                if not include_inactive:
                    query = query.where(Category.is_active == True)
                
                if section_id:
                    query = query.where(Category.section_id == section_id)
                
                query = query.order_by(Category.order_index)
                
                try:
                    result = await session.execute(query)
                    categories = result.scalars().all()
                except Exception as e:
                    logger.error(f"Error executing categories tree query: {e}", exc_info=True)
                    return []
                
                # Преобразуем в словари
                categories_data = []
                for category in categories:
                    try:
                        # Получаем информацию о разделе (может быть None для orphaned категорий)
                        section_title = "Без структуры"
                        if category.section_id:
                            section = await session.get(Section, category.section_id)
                            section_title = section.title if section else "Без структуры"
                        else:
                            section_title = "Без структуры"
                        
                        # Получаем информацию о родительской категории
                        parent_title = None
                        if category.parent_id:
                            parent = await session.get(Category, category.parent_id)
                            parent_title = parent.title if parent else "Неизвестная категория"
                        
                        # Подсчитываем количество дочерних категорий
                        children_count = await session.scalar(
                            select(func.count(Category.id)).where(Category.parent_id == category.id)
                        ) or 0
                    
                        # Подсчитываем количество постов
                        contents_count = await session.scalar(
                            select(func.count(Content.id)).where(Content.category_id == category.id)
                        ) or 0
                        
                        # Безопасная обработка datetime
                        created_at_str = None
                        updated_at_str = None
                        try:
                            if category.created_at:
                                if isinstance(category.created_at, str):
                                    created_at_str = category.created_at
                                else:
                                    created_at_str = category.created_at.isoformat()
                        except Exception as e:
                            logger.warning(f"Error converting created_at for category {category.id}: {e}")
                        
                        try:
                            if category.updated_at:
                                if isinstance(category.updated_at, str):
                                    updated_at_str = category.updated_at
                                else:
                                    updated_at_str = category.updated_at.isoformat()
                        except Exception as e:
                            logger.warning(f"Error converting updated_at for category {category.id}: {e}")
                        
                        categories_data.append({
                            "id": category.id,
                            "section_id": category.section_id,
                            "section_title": section_title,
                            "parent_id": category.parent_id,
                            "parent_title": parent_title,
                            "title": category.title,
                            "description": category.description,
                            "emoji": category.emoji,
                            "button_text": category.button_text,
                            "button_emoji": category.button_emoji,
                            "order_index": category.order_index,
                            "is_active": category.is_active,
                            "is_orphaned": category.is_orphaned,
                            "show_in_menu": category.show_in_menu,
                            "children_count": children_count,
                            "contents_count": contents_count,
                            "created_at": created_at_str,
                            "updated_at": updated_at_str
                        })
                    except Exception as e:
                        logger.error(f"Error processing category {category.id} in tree: {e}", exc_info=True)
                        continue
                
                # Строим дерево
                return self._build_category_tree(categories_data)
                
        except Exception as e:
            logger.error(f"Error getting categories tree: {e}", exc_info=True)
            return []
    
    def _build_category_tree(self, categories: List[Dict[str, Any]], parent_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Построение дерева категорий"""
        tree = []
        for category in categories:
            if category["parent_id"] == parent_id:
                children = self._build_category_tree(categories, category["id"])
                if children:
                    category["children"] = children
                tree.append(category)
        return tree

    async def get_category(self, category_id: int) -> Optional[Dict[str, Any]]:
        """Получение категории по ID"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Category).where(Category.id == category_id)
                )
                category = result.scalar_one_or_none()
                
                if not category:
                    return None
                
                # Получаем информацию о разделе (может быть None для orphaned категорий)
                section_title = "Без структуры"
                if category.section_id:
                    section_result = await session.execute(
                        select(Section).where(Section.id == category.section_id)
                    )
                    section = section_result.scalar_one_or_none()
                    section_title = section.title if section else "Без структуры"
                else:
                    section_title = "Без структуры"
                
                # Безопасная обработка datetime
                created_at_str = None
                updated_at_str = None
                try:
                    if category.created_at:
                        if isinstance(category.created_at, str):
                            created_at_str = category.created_at
                        else:
                            created_at_str = category.created_at.isoformat()
                except Exception as e:
                    logger.warning(f"Error converting created_at for category {category.id}: {e}")
                
                try:
                    if category.updated_at:
                        if isinstance(category.updated_at, str):
                            updated_at_str = category.updated_at
                        else:
                            updated_at_str = category.updated_at.isoformat()
                except Exception as e:
                    logger.warning(f"Error converting updated_at for category {category.id}: {e}")
                
                return {
                    "id": category.id,
                    "section_id": category.section_id,
                    "section_title": section_title,
                    "is_orphaned": category.is_orphaned,
                    "parent_id": category.parent_id,
                    "title": category.title,
                    "description": category.description,
                    "emoji": category.emoji,
                    "button_text": category.button_text,
                    "button_emoji": category.button_emoji,
                    "order_index": category.order_index,
                    "is_active": category.is_active,
                    "show_in_menu": category.show_in_menu,
                    "created_at": created_at_str,
                    "updated_at": updated_at_str
                }
        except Exception as e:
            logger.error(f"Error getting category {category_id}: {e}")
            return None

    async def create_category(self, section_id: int, title: str, parent_id: Optional[int] = None, 
                            description: Optional[str] = None, emoji: Optional[str] = None,
                            button_text: Optional[str] = None, button_emoji: Optional[str] = None,
                            order_index: Optional[int] = None, is_active: bool = True) -> Dict[str, Any]:
        """
        Создание новой категории с защитой от race condition.
        
        При одновременном создании категорий несколькими пользователями используется
        timestamp-based order_index для предотвращения конфликтов.
        """
        import time
        
        try:
            async with self.db_service.get_session() as session:
                # Проверка на дубликат по названию в рамках раздела и родительской категории
                conditions = [
                    Category.section_id == section_id,
                    Category.title == title
                ]
                if parent_id:
                    conditions.append(Category.parent_id == parent_id)
                else:
                    conditions.append(Category.parent_id.is_(None))
                
                existing = await session.scalar(
                    select(Category.id).where(and_(*conditions))
                )
                if existing:
                    parent_text = f" в родительской категории {parent_id}" if parent_id else " в корне раздела"
                    return {"error": f"Категория с таким названием '{title}' уже существует{parent_text}"}
                
                # Если order_index не указан или равен 0, получаем следующий с защитой от race condition
                if order_index is None or order_index == 0:
                    result = await session.execute(
                        select(func.max(Category.order_index))
                        .where(Category.section_id == section_id)
                    )
                    max_order = result.scalar() or 0
                    
                    # Добавляем микросекунды к order_index для уникальности при одновременных запросах
                    timestamp_suffix = int(time.time() * 1000) % 1000
                    order_index = (max_order + 1) * 1000 + timestamp_suffix
                
                # Устанавливаем значения по умолчанию для кнопок
                if not button_text:
                    button_text = title
                if not button_emoji:
                    button_emoji = emoji or "📁"
                
                category = Category(
                    section_id=section_id,
                    parent_id=parent_id,
                    title=title,
                    description=description,
                    emoji=emoji,
                    button_text=button_text,
                    button_emoji=button_emoji,
                    order_index=order_index,
                    is_active=is_active
                )
                
                session.add(category)
                await session.commit()
                await session.refresh(category)
                
                logger.info(f"Created category '{title}' in section {section_id} with order_index={order_index}")
                
                return {
                    "id": category.id,
                    "section_id": category.section_id,
                    "parent_id": category.parent_id,
                    "title": category.title,
                    "description": category.description,
                    "emoji": category.emoji,
                    "button_text": category.button_text,
                    "button_emoji": category.button_emoji,
                    "order_index": category.order_index,
                    "is_active": category.is_active,
                    "show_in_menu": category.show_in_menu,
                    "created_at": category.created_at.isoformat() if category.created_at else None,
                    "updated_at": category.updated_at.isoformat() if category.updated_at else None
                }
        except Exception as e:
            logger.error(f"Error creating category: {e}")
            raise

    async def update_category(self, category_id: int, **kwargs) -> bool:
        """Обновление категории"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Category).where(Category.id == category_id)
                )
                category = result.scalar_one_or_none()
                
                if not category:
                    return None
                
                # Проверка уникальности названия при обновлении
                if 'title' in kwargs or 'section_id' in kwargs or 'parent_id' in kwargs:
                    new_title = kwargs.get('title', category.title)
                    new_section_id = kwargs.get('section_id', category.section_id)
                    new_parent_id = kwargs.get('parent_id', category.parent_id)
                    
                    conditions = [
                        Category.section_id == new_section_id,
                        Category.title == new_title,
                        Category.id != category_id
                    ]
                    if new_parent_id:
                        conditions.append(Category.parent_id == new_parent_id)
                    else:
                        conditions.append(Category.parent_id.is_(None))
                    
                    existing = await session.scalar(
                        select(Category.id).where(and_(*conditions))
                    )
                    if existing:
                        parent_text = f" в родительской категории {new_parent_id}" if new_parent_id else " в корне раздела"
                        return {"error": f"Категория с таким названием '{new_title}' уже существует{parent_text}"}
                
                # Обновляем поля
                for key, value in kwargs.items():
                    if hasattr(category, key):
                        setattr(category, key, value)
                
                await session.commit()
                await session.refresh(category)
                
                return {
                    "id": category.id,
                    "section_id": category.section_id,
                    "parent_id": category.parent_id,
                    "title": category.title,
                    "description": category.description,
                    "emoji": category.emoji,
                    "button_text": category.button_text,
                    "button_emoji": category.button_emoji,
                    "order_index": category.order_index,
                    "is_active": category.is_active,
                    "show_in_menu": category.show_in_menu,
                    "updated_at": category.updated_at.isoformat() if category.updated_at else None
                }
        except Exception as e:
            logger.error(f"Error updating category {category_id}: {e}")
            raise

    async def delete_category(self, category_id: int, delete_related: bool = True) -> Dict[str, Any]:
        """Удаление категории
        
        Args:
            category_id: ID категории для удаления
            delete_related: Если True - удаляет все связанные дочерние категории и контент.
                          Если False - помечает их как is_orphaned=True и is_active=False
        
        Returns:
            Dict с результатом операции
        """
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Category).where(Category.id == category_id)
                )
                category = result.scalar_one_or_none()
                
                if not category:
                    return {"success": False, "error": "Категория не найдена"}
                
                # Получаем дочерние категории и контент
                children_result = await session.execute(
                    select(Category).where(Category.parent_id == category_id)
                )
                children = children_result.scalars().all()
                
                contents_result = await session.execute(
                    select(Content).where(Content.category_id == category_id)
                )
                contents = contents_result.scalars().all()
                
                if delete_related:
                    # Удаляем все связанное
                    for content in contents:
                        await session.delete(content)
                    # Рекурсивно удаляем дочерние категории
                    for child in children:
                        await self._delete_category_recursive(session, child.id)
                else:
                    # Помечаем как "без структуры" и деактивируем
                    for content in contents:
                        content.is_active = False
                        content.is_orphaned = True
                    # Рекурсивно помечаем дочерние категории
                    for child in children:
                        await self._mark_category_orphaned_recursive(session, child.id)
                
                # Удаляем саму категорию
                await session.delete(category)
                await session.commit()
                
                return {
                    "success": True,
                    "deleted": delete_related,
                    "children_count": len(children),
                    "contents_count": len(contents)
                }
        except Exception as e:
            logger.error(f"Error deleting category {category_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def _delete_category_recursive(self, session: AsyncSession, category_id: int):
        """Рекурсивное удаление категории и всех дочерних"""
        # Получаем дочерние категории
        children_result = await session.execute(
            select(Category).where(Category.parent_id == category_id)
        )
        children = children_result.scalars().all()
        
        # Получаем контент категории
        contents_result = await session.execute(
            select(Content).where(Content.category_id == category_id)
        )
        contents = contents_result.scalars().all()
        
        # Удаляем контент
        for content in contents:
            await session.delete(content)
        
        # Рекурсивно удаляем дочерние категории
        for child in children:
            await self._delete_category_recursive(session, child.id)
        
        # Удаляем саму категорию
        category_result = await session.execute(
            select(Category).where(Category.id == category_id)
        )
        category = category_result.scalar_one_or_none()
        if category:
            await session.delete(category)
    
    async def _mark_category_orphaned_recursive(self, session: AsyncSession, category_id: int):
        """Рекурсивная пометка категории и всех дочерних как orphaned"""
        # Получаем дочерние категории
        children_result = await session.execute(
            select(Category).where(Category.parent_id == category_id)
        )
        children = children_result.scalars().all()
        
        # Получаем контент категории
        contents_result = await session.execute(
            select(Content).where(Content.category_id == category_id)
        )
        contents = contents_result.scalars().all()
        
        # Помечаем контент
        for content in contents:
            content.is_active = False
            content.is_orphaned = True
        
        # Рекурсивно помечаем дочерние категории
        for child in children:
            await self._mark_category_orphaned_recursive(session, child.id)
        
        # Помечаем саму категорию
        category_result = await session.execute(
            select(Category).where(Category.id == category_id)
        )
        category = category_result.scalar_one_or_none()
        if category:
            category.is_active = False
            category.is_orphaned = True

    async def toggle_category_status(self, category_id: int) -> bool:
        """Переключение статуса категории"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Category).where(Category.id == category_id)
                )
                category = result.scalar_one_or_none()
                
                if not category:
                    return False
                
                category.is_active = not category.is_active
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error toggling category status {category_id}: {e}")
            return False

    # Методы для постов (контента)
    async def get_contents(self, page: int = 1, per_page: int = 10, section_id: Optional[int] = None, category_id: Optional[int] = None, no_category: bool = False, include_inactive: bool = True) -> Dict[str, Any]:
        """Получение списка постов с пагинацией"""
        try:
            async with self.db_service.get_session() as session:
                # Базовый запрос
                query = select(Content)
                
                # Фильтры
                if section_id:
                    query = query.where(Content.section_id == section_id)
                if category_id:
                    query = query.where(Content.category_id == category_id)
                if no_category:
                    query = query.where(Content.category_id.is_(None))
                if not include_inactive:
                    query = query.where(Content.is_active == True)
                
                # Подсчет общего количества
                count_query = select(func.count(Content.id))
                if section_id:
                    count_query = count_query.where(Content.section_id == section_id)
                if category_id:
                    count_query = count_query.where(Content.category_id == category_id)
                if no_category:
                    count_query = count_query.where(Content.category_id.is_(None))
                if not include_inactive:
                    count_query = count_query.where(Content.is_active == True)
                
                total_result = await session.execute(count_query)
                total = total_result.scalar()
                
                # Пагинация
                offset = (page - 1) * per_page
                query = query.order_by(Content.order_index).offset(offset).limit(per_page)
                
                result = await session.execute(query)
                contents = result.scalars().all()
                
                # Преобразование в словари
                contents_data = []
                for content in contents:
                    # Получаем информацию о разделе
                    section_result = await session.execute(
                        select(Section).where(Section.id == content.section_id)
                    )
                    section = section_result.scalar_one_or_none()
                    
                    # Получаем информацию о категории
                    category_title = None
                    if content.category_id:
                        category_result = await session.execute(
                            select(Category).where(Category.id == content.category_id)
                        )
                        category = category_result.scalar_one_or_none()
                        if category:
                            category_title = category.title
                    
                    contents_data.append({
                        "id": content.id,
                        "section_id": content.section_id,
                        "section_title": section.title if section else "Неизвестный раздел",
                        "category_id": content.category_id,
                        "category_title": category_title,
                        "title": content.title,
                        "text": content.text,
                        "photo_file_id": content.photo_file_id,
                        "video_file_id": content.video_file_id,
                        "document_file_id": content.document_file_id,
                        "audio_file_id": content.audio_file_id,
                        "voice_file_id": content.voice_file_id,
                        "video_note_file_id": content.video_note_file_id,
                        "button_text": content.button_text,
                        "button_url": content.button_url,
                        "button_callback": content.button_callback,
                        "order_index": content.order_index,
                        "is_active": content.is_active,
                        "is_pinned": content.is_pinned,
                        "show_favorites_button": content.show_favorites_button,
                        "show_order_button": content.show_order_button,
                        "order_button_text": content.order_button_text,
                        "order_type": content.order_type,
                        "order_confirmation_message": content.order_confirmation_message,
                        "order_thank_you_message": content.order_thank_you_message,
                        "show_contact_button": content.show_contact_button,
                        "contact_button_text": content.contact_button_text,
                        "is_media_only": content.is_media_only,
                        "contact_type": content.contact_type,
                        "contact_info": content.contact_info,
                        "contact_request_name": content.contact_request_name,
                        "contact_request_phone": content.contact_request_phone,
                        "contact_request_message": content.contact_request_message,
                        "created_at": content.created_at.isoformat() if content.created_at else None,
                        "updated_at": content.updated_at.isoformat() if content.updated_at else None
                    })
                
                # Расчет пагинации
                total_pages = (total + per_page - 1) // per_page
                has_prev = page > 1
                has_next = page < total_pages
                
                return {
                    "contents": contents_data,
                    "pagination": {
                        "page": page,
                        "per_page": per_page,
                        "total": total,
                        "total_pages": total_pages,
                        "has_prev": has_prev,
                        "has_next": has_next
                    }
                }
        except Exception as e:
            logger.error(f"Error getting contents: {e}")
            return {"contents": [], "pagination": {"page": 1, "per_page": per_page, "total": 0, "total_pages": 0, "has_prev": False, "has_next": False}}

    async def get_content(self, content_id: int) -> Optional[Dict[str, Any]]:
        """Получение поста по ID"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Content).where(Content.id == content_id)
                )
                content = result.scalar_one_or_none()
                
                if not content:
                    return None
                
                # Получаем информацию о разделе
                section_result = await session.execute(
                    select(Section).where(Section.id == content.section_id)
                )
                section = section_result.scalar_one_or_none()
                
                # Получаем информацию о категории
                category_title = None
                if content.category_id:
                    category_result = await session.execute(
                        select(Category).where(Category.id == content.category_id)
                    )
                    category = category_result.scalar_one_or_none()
                    if category:
                        category_title = category.title
                
                return {
                    "id": content.id,
                    "section_id": content.section_id,
                    "section_title": section.title if section else "Неизвестный раздел",
                    "category_id": content.category_id,
                    "category_title": category_title,
                    "title": content.title,
                    "text": content.text,
                    "photo_file_id": content.photo_file_id,
                    "video_file_id": content.video_file_id,
                    "document_file_id": content.document_file_id,
                    "audio_file_id": content.audio_file_id,
                    "voice_file_id": content.voice_file_id,
                    "video_note_file_id": content.video_note_file_id,
                    "button_text": content.button_text,
                    "button_url": content.button_url,
                    "button_callback": content.button_callback,
                    "order_index": content.order_index,
                    "is_active": content.is_active,
                    "is_pinned": content.is_pinned,
                    "show_favorites_button": content.show_favorites_button,
                    "show_order_button": content.show_order_button,
                    "order_button_text": content.order_button_text,
                    "order_type": content.order_type,
                    "order_confirmation_message": content.order_confirmation_message,
                    "order_thank_you_message": content.order_thank_you_message,
                    "show_contact_button": content.show_contact_button,
                    "contact_button_text": content.contact_button_text,
                    "contact_type": content.contact_type,
                    "contact_info": content.contact_info,
                    "contact_request_name": content.contact_request_name,
                    "contact_request_phone": content.contact_request_phone,
                    "contact_request_message": content.contact_request_message,
                    "is_media_only": content.is_media_only,
                    "created_at": content.created_at.isoformat() if content.created_at else None,
                    "updated_at": content.updated_at.isoformat() if content.updated_at else None
                }
        except Exception as e:
            logger.error(f"Error getting content {content_id}: {e}")
            return None

    async def create_content(self, section_id: int, title: Optional[str] = None, category_id: Optional[int] = None,
                           text: Optional[str] = None, photo_file_id: Optional[str] = None,
                           video_file_id: Optional[str] = None, document_file_id: Optional[str] = None,
                           audio_file_id: Optional[str] = None, voice_file_id: Optional[str] = None,
                           video_note_file_id: Optional[str] = None,
                           button_text: Optional[str] = None, button_url: Optional[str] = None,
                           button_callback: Optional[str] = None, order_index: Optional[int] = None,
                           is_active: bool = True, show_favorites_button: bool = True, 
                           show_contact_button: bool = False,
                           contact_button_text: Optional[str] = None, contact_type: Optional[str] = None,
                           contact_info: Optional[str] = None, contact_request_name: bool = True,
                           contact_request_phone: bool = True, contact_request_message: bool = True,
                           parse_mode: Optional[str] = None, disable_web_page_preview: bool = False,
                           is_media_only: bool = False, show_order_button: bool = False,
                           order_button_text: Optional[str] = None, order_type: Optional[str] = None,
                           order_confirmation_message: Optional[str] = None, order_thank_you_message: Optional[str] = None) -> Dict[str, Any]:
        """
        Создание нового поста с защитой от race condition.
        
        При одновременном создании контента несколькими пользователями используется
        timestamp-based order_index для предотвращения конфликтов.
        """
        import time
        
        try:
            async with self.db_service.get_session() as session:
                # Если order_index не указан или равен 0, получаем следующий с защитой от race condition
                if order_index is None or order_index == 0:
                    result = await session.execute(
                        select(func.max(Content.order_index))
                        .where(Content.section_id == section_id)
                    )
                    max_order = result.scalar() or 0
                    
                    # Добавляем микросекунды к order_index для уникальности при одновременных запросах
                    timestamp_suffix = int(time.time() * 1000) % 1000
                    order_index = (max_order + 1) * 1000 + timestamp_suffix
                
                content = Content(
                    section_id=section_id,
                    category_id=category_id,
                    title=title or '',  # Используем пустую строку если title не указан
                    text=text,
                    photo_file_id=photo_file_id,
                    video_file_id=video_file_id,
                    document_file_id=document_file_id,
                    audio_file_id=audio_file_id,
                    voice_file_id=voice_file_id,
                    video_note_file_id=video_note_file_id,
                    button_text=button_text,
                    button_url=button_url,
                    button_callback=button_callback,
                    order_index=order_index,
                    is_active=is_active,
                    show_favorites_button=show_favorites_button,
                    show_contact_button=show_contact_button,
                    contact_button_text=contact_button_text,
                    contact_type=contact_type,
                    contact_info=contact_info,
                    contact_request_name=contact_request_name,
                    contact_request_phone=contact_request_phone,
                    contact_request_message=contact_request_message,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_web_page_preview,
                    is_media_only=is_media_only,
                    show_order_button=show_order_button,
                    order_button_text=order_button_text,
                    order_type=order_type,
                    order_confirmation_message=order_confirmation_message,
                    order_thank_you_message=order_thank_you_message,
                )
                
                session.add(content)
                await session.commit()
                await session.refresh(content)
                
                return {
                    "id": content.id,
                    "section_id": content.section_id,
                    "category_id": content.category_id,
                    "title": content.title,
                    "text": content.text,
                    "photo_file_id": content.photo_file_id,
                    "video_file_id": content.video_file_id,
                    "document_file_id": content.document_file_id,
                    "audio_file_id": content.audio_file_id,
                    "voice_file_id": content.voice_file_id,
                    "video_note_file_id": content.video_note_file_id,
                    "button_text": content.button_text,
                    "button_url": content.button_url,
                    "button_callback": content.button_callback,
                    "order_index": content.order_index,
                    "is_active": content.is_active,
                    "is_pinned": content.is_pinned,
                    "show_favorites_button": content.show_favorites_button,
                    "show_order_button": content.show_order_button,
                    "order_button_text": content.order_button_text,
                    "order_type": content.order_type,
                    "order_confirmation_message": content.order_confirmation_message,
                    "order_thank_you_message": content.order_thank_you_message,
                    "show_contact_button": content.show_contact_button,
                    "contact_button_text": content.contact_button_text,
                    "contact_type": content.contact_type,
                    "contact_info": content.contact_info,
                    "contact_request_name": content.contact_request_name,
                    "contact_request_phone": content.contact_request_phone,
                    "contact_request_message": content.contact_request_message,
                    "created_at": content.created_at.isoformat() if content.created_at else None,
                    "updated_at": content.updated_at.isoformat() if content.updated_at else None
                }
        except Exception as e:
            logger.error(f"Error creating content: {e}")
            raise

    async def update_content(self, content_id: int, **kwargs) -> bool:
        """Обновление поста"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Content).where(Content.id == content_id)
                )
                content = result.scalar_one_or_none()
                
                if not content:
                    return False
                
                # Обновляем поля
                for key, value in kwargs.items():
                    if hasattr(content, key):
                        setattr(content, key, value)
                
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error updating content {content_id}: {e}")
            return False

    async def delete_content(self, content_id: int) -> bool:
        """Удаление поста"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Content).where(Content.id == content_id)
                )
                content = result.scalar_one_or_none()
                
                if not content:
                    return False
                
                await session.delete(content)
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error deleting content {content_id}: {e}")
            return False

    async def toggle_content_status(self, content_id: int) -> bool:
        """Переключение статуса поста"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(Content).where(Content.id == content_id)
                )
                content = result.scalar_one_or_none()
                
                if not content:
                    return False
                
                content.is_active = not content.is_active
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error toggling content status {content_id}: {e}")
            return False

    async def reorder_categories(self, category_orders: List[Dict[str, int]]) -> bool:
        """Переупорядочивание категорий"""
        try:
            async with self.db_service.get_session() as session:
                for order_data in category_orders:
                    category_id = order_data.get('id')
                    order_index = order_data.get('order_index')
                    
                    if category_id and order_index is not None:
                        result = await session.execute(
                            select(Category).where(Category.id == category_id)
                        )
                        category = result.scalar_one_or_none()
                        
                        if category:
                            category.order_index = order_index
                
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error reordering categories: {e}")
            return False

    async def reorder_contents(self, content_orders: List[Dict[str, int]]) -> bool:
        """Переупорядочивание постов"""
        try:
            async with self.db_service.get_session() as session:
                for order_data in content_orders:
                    content_id = order_data.get('id')
                    order_index = order_data.get('order_index')
                    
                    if content_id and order_index is not None:
                        result = await session.execute(
                            select(Content).where(Content.id == content_id)
                        )
                        content = result.scalar_one_or_none()
                        
                        if content:
                            content.order_index = order_index
                
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error reordering contents: {e}")
            return False

    async def get_favorites_with_users(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """Получение избранного всех пользователей с информацией о постах"""
        try:
            async with self.db_service.get_session() as session:
                # Сначала получаем уникальных пользователей, у которых есть избранное
                users_with_favorites_query = select(
                    Favorite.user_id
                ).distinct()
                
                if not include_inactive:
                    users_with_favorites_query = users_with_favorites_query.join(
                        Content, Favorite.content_id == Content.id
                    ).where(Content.is_active == True)
                
                users_with_favorites_result = await session.execute(users_with_favorites_query)
                user_ids = [row[0] for row in users_with_favorites_result.fetchall()]
                
                logger.info(f"Found {len(user_ids)} users with favorites")
                
                if not user_ids:
                    return []
                
                # Получаем информацию о пользователях
                users_query = select(User).where(User.id.in_(user_ids))
                users_result = await session.execute(users_query)
                user_objects = users_result.scalars().all()
                
                users = []
                for user_obj in user_objects:
                    user_id = user_obj.id
                    
                    # Получаем избранные посты пользователя
                    favorites_query = select(
                        Favorite.id,
                        Favorite.created_at,
                        Content.id.label('content_id'),
                        Content.title.label('content_title'),
                        Content.text.label('content_text'),
                        Section.title.label('section_title'),
                        Category.title.label('category_title')
                    ).select_from(
                        Favorite
                    ).join(
                        Content, Favorite.content_id == Content.id
                    ).join(
                        Section, Content.section_id == Section.id
                    ).outerjoin(
                        Category, Content.category_id == Category.id
                    ).where(
                        Favorite.user_id == user_id
                    )
                    
                    if not include_inactive:
                        favorites_query = favorites_query.where(Content.is_active == True)
                    
                    favorites_query = favorites_query.order_by(Favorite.created_at.desc())
                    
                    favorites_result = await session.execute(favorites_query)
                    favorites_data = favorites_result.fetchall()
                    
                    favorites = []
                    for fav_data in favorites_data:
                        # Обрезаем текст контента для отображения (первые 200 символов)
                        content_text = fav_data.content_text
                        if content_text and len(content_text) > 200:
                            content_text = content_text[:200] + "..."
                        
                        favorites.append({
                            "id": fav_data.id,
                            "content_id": fav_data.content_id,
                            "content_title": fav_data.content_title,
                            "content_text": content_text,
                            "section_title": fav_data.section_title,
                            "category_title": fav_data.category_title,
                            "created_at": fav_data.created_at.isoformat() if fav_data.created_at else None
                        })
                    
                    users.append({
                        "id": user_id,
                        "username": user_obj.username,
                        "first_name": user_obj.first_name,
                        "telegram_id": user_obj.telegram_id,
                        "created_at": user_obj.created_at.isoformat() if user_obj.created_at else None,
                        "favorites_count": len(favorites),
                        "favorites": favorites
                    })
                    
                    logger.debug(f"User {user_id} ({user_obj.first_name}): {len(favorites)} favorites")
                
                # Сортируем по количеству избранного (от большего к меньшему)
                users.sort(key=lambda x: x['favorites_count'], reverse=True)
                
                logger.info(f"Returning {len(users)} users with favorites (total {sum(u['favorites_count'] for u in users)} favorites)")
                return users
                
        except Exception as e:
            logger.error(f"Error getting favorites with users: {e}", exc_info=True)
            return []
    
    async def get_users_with_favorites_telegram_ids(self) -> List[int]:
        """
        Получение списка telegram_id пользователей, у которых есть избранное
        
        ВАЖНО: В таблице favorites поле user_id хранит telegram_id, а не id пользователя!
        Поэтому используем User.telegram_id == Favorite.user_id для правильного сопоставления.
        """
        try:
            async with self.db_service.get_session() as session:
                # Получаем уникальные telegram_id пользователей с избранным
                # ВАЖНО: favorites.user_id содержит telegram_id, а не users.id!
                # Используем только активный контент
                query = select(
                    User.telegram_id
                ).distinct().select_from(
                    User
                ).join(
                    Favorite, User.telegram_id == Favorite.user_id  # ИСПРАВЛЕНО: было User.id
                ).join(
                    Content, Favorite.content_id == Content.id
                ).where(
                    Content.is_active == True
                )
                
                result = await session.execute(query)
                telegram_ids = [row[0] for row in result.fetchall()]
                
                logger.info(f"Found {len(telegram_ids)} users with favorites (active content only) for mailing")
                
                # Если нет пользователей с активным контентом, проверяем всех
                if not telegram_ids:
                    logger.info("No users with active favorites, checking all favorites...")
                    query_all = select(
                        User.telegram_id
                    ).distinct().select_from(
                        User
                    ).join(
                        Favorite, User.telegram_id == Favorite.user_id  # ИСПРАВЛЕНО: было User.id
                    )
                    result_all = await session.execute(query_all)
                    telegram_ids = [row[0] for row in result_all.fetchall()]
                    logger.info(f"Found {len(telegram_ids)} users with any favorites")
                
                return telegram_ids
                
        except Exception as e:
            logger.error(f"Error getting users with favorites telegram IDs: {e}", exc_info=True)
            return []
    
    async def get_all_users_telegram_ids(self, only_active: bool = False) -> List[int]:
        """Получение списка telegram_id всех пользователей"""
        try:
            async with self.db_service.get_session() as session:
                query = select(User.telegram_id)
                
                if only_active:
                    query = query.where(User.is_active == True)
                
                result = await session.execute(query)
                telegram_ids = [row[0] for row in result.fetchall()]
                
                logger.info(f"Found {len(telegram_ids)} users for mailing (active_only={only_active})")
                return telegram_ids
                
        except Exception as e:
            logger.error(f"Error getting all users telegram IDs: {e}", exc_info=True)
            return []
    
    async def get_users_telegram_ids_by_target(self, target_type: str) -> List[int]:
        """
        Получение списка telegram_id пользователей по типу целевой аудитории
        
        Args:
            target_type: Тип целевой аудитории
                - 'all': Все пользователи
                - 'active': Активные пользователи
                - 'new': Новые пользователи (за последние 30 дней)
                - 'favorites': Пользователи с избранным
        
        Returns:
            Список telegram_id
        """
        try:
            if target_type == 'all':
                return await self.get_all_users_telegram_ids(only_active=False)
            elif target_type == 'active':
                return await self.get_all_users_telegram_ids(only_active=True)
            elif target_type == 'favorites':
                return await self.get_users_with_favorites_telegram_ids()
            elif target_type == 'new':
                # Новые пользователи за последние 30 дней
                from datetime import datetime, timedelta
                async with self.db_service.get_session() as session:
                    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
                    query = select(User.telegram_id).where(
                        User.created_at >= thirty_days_ago
                    )
                    result = await session.execute(query)
                    telegram_ids = [row[0] for row in result.fetchall()]
                    logger.info(f"Found {len(telegram_ids)} new users (last 30 days) for mailing")
                    return telegram_ids
            else:
                logger.warning(f"Unknown target_type: {target_type}, using 'all'")
                return await self.get_all_users_telegram_ids(only_active=False)
                
        except Exception as e:
            logger.error(f"Error getting users telegram IDs by target: {e}", exc_info=True)
            return []
    
    async def get_user_favorites(self, user_id: int, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """Получение избранного конкретного пользователя"""
        try:
            async with self.db_service.get_session() as session:
                favorites_query = select(
                    Favorite.id,
                    Favorite.created_at,
                    Content.id.label('content_id'),
                    Content.title.label('content_title'),
                    Content.text.label('content_text'),
                    Section.title.label('section_title'),
                    Category.title.label('category_title')
                ).select_from(
                    Favorite
                ).join(
                    Content, Favorite.content_id == Content.id
                ).join(
                    Section, Content.section_id == Section.id
                ).outerjoin(
                    Category, Content.category_id == Category.id
                ).where(
                    Favorite.user_id == user_id
                )
                
                if not include_inactive:
                    favorites_query = favorites_query.where(Content.is_active == True)
                
                favorites_query = favorites_query.order_by(Favorite.created_at.desc())
                
                favorites_result = await session.execute(favorites_query)
                favorites_data = favorites_result.fetchall()
                
                favorites = []
                for fav_data in favorites_data:
                    favorites.append({
                        "id": fav_data.id,
                        "content_id": fav_data.content_id,
                        "content_title": fav_data.content_title,
                        "content_text": fav_data.content_text,
                        "section_title": fav_data.section_title,
                        "category_title": fav_data.category_title,
                        "created_at": fav_data.created_at.isoformat() if fav_data.created_at else None
                    })
                
                return favorites
                
        except Exception as e:
            logger.error(f"Error getting user favorites: {e}")
            return []

    async def get_analytics_overview(self) -> Dict[str, Any]:
        """Получение общей статистики для аналитики"""
        try:
            async with self.db_service.get_session() as session:
                total_users = await session.scalar(select(func.count(User.id))) or 0
                total_content = await session.scalar(select(func.count(Content.id))) or 0
                total_favorites = await session.scalar(select(func.count(Favorite.id))) or 0
                total_views = await session.scalar(
                    select(func.coalesce(func.sum(ContentAnalytics.views_count), 0))
                ) or 0
                total_clicks = await session.scalar(
                    select(func.coalesce(func.sum(ContentAnalytics.clicks_count), 0))
                ) or 0
                staff_total = await session.scalar(select(func.count(Admin.id))) or 0
                staff_active = await session.scalar(
                    select(func.count(Admin.id)).where(Admin.is_active == True)
                ) or 0

                total_interactions = total_views + total_favorites + total_clicks

                return {
                    "total_users": total_users,
                    "total_content": total_content,
                    "total_views": total_views,
                    "total_interactions": total_interactions,
                    "staff_total": staff_total,
                    "staff_active": staff_active,
                    "period": "all_time"
                }
                
        except Exception as e:
            logger.error(f"Error getting analytics overview: {e}")
            return {
                "total_users": 0,
                "total_content": 0,
                "total_views": 0,
                "total_interactions": 0,
                "staff_total": 0,
                "staff_active": 0,
                "period": "all_time"
            }

    async def get_analytics_users(self) -> Dict[str, Any]:
        """Получение аналитики пользователей"""
        try:
            async with self.db_service.get_session() as session:
                now = datetime.utcnow()
                day_ago = now - timedelta(days=1)
                week_ago = now - timedelta(days=7)

                total_users = await session.scalar(select(func.count(User.id))) or 0
                new_users_today = await session.scalar(
                    select(func.count(User.id)).where(User.created_at >= day_ago)
                ) or 0
                new_users_week = await session.scalar(
                    select(func.count(User.id)).where(User.created_at >= week_ago)
                ) or 0
                active_users_today = await session.scalar(
                    select(func.count(User.id)).where(User.last_activity >= day_ago)
                ) or 0
                active_users_week = await session.scalar(
                    select(func.count(User.id)).where(User.last_activity >= week_ago)
                ) or 0

                return {
                    "total_users": total_users,
                    "new_users_today": new_users_today,
                    "new_users_week": new_users_week,
                    "active_users_today": active_users_today,
                    "active_users_week": active_users_week
                }
                
        except Exception as e:
            logger.error(f"Error getting analytics users: {e}")
            return {
                "total_users": 0,
                "new_users_today": 0,
                "new_users_week": 0,
                "active_users_today": 0,
                "active_users_week": 0
            }

    async def get_analytics_content(self) -> Dict[str, Any]:
        """Получение аналитики контента"""
        try:
            async with self.db_service.get_session() as session:
                now = datetime.utcnow()
                day_ago = now - timedelta(days=1)
                week_ago = now - timedelta(days=7)

                total_content = await session.scalar(select(func.count(Content.id))) or 0
                total_views = await session.scalar(
                    select(func.coalesce(func.sum(ContentAnalytics.views_count), 0))
                ) or 0
                views_today = await session.scalar(
                    select(func.coalesce(func.sum(ContentAnalytics.views_count), 0))
                    .where(ContentAnalytics.date >= day_ago)
                ) or 0
                views_week = await session.scalar(
                    select(func.coalesce(func.sum(ContentAnalytics.views_count), 0))
                    .where(ContentAnalytics.date >= week_ago)
                ) or 0

                # Популярный контент
                query = select(
                    Content.id,
                    Content.title,
                    Section.title.label("section_title"),
                    func.coalesce(func.sum(ContentAnalytics.views_count), 0).label("views_count"),
                    func.coalesce(func.sum(ContentAnalytics.favorites_count), 0).label("favorites_count"),
                ).select_from(
                    Content
                ).join(
                    Section, Content.section_id == Section.id
                ).outerjoin(
                    ContentAnalytics, Content.id == ContentAnalytics.content_id
                ).group_by(
                    Content.id, Content.title, Section.title
                ).order_by(
                    desc("views_count")
                ).limit(10)

                result = await session.execute(query)
                popular_items = [
                    {
                        "id": item.id,
                        "title": item.title,
                        "section_title": item.section_title,
                        "views_count": item.views_count or 0,
                        "favorites_count": item.favorites_count or 0,
                    }
                    for item in result.fetchall()
                ]

                return {
                    "total_content": total_content,
                    "total_views": total_views,
                    "views_today": views_today,
                    "views_week": views_week,
                    "popular_content": popular_items
                }
                
        except Exception as e:
            logger.error(f"Error getting analytics content: {e}")
            return {
                "total_content": 0,
                "total_views": 0,
                "views_today": 0,
                "views_week": 0,
                "popular_content": []
            }

    async def get_analytics_navigation(self) -> List[Dict[str, Any]]:
        """Получение аналитики навигации"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем пути навигации пользователей
                query = select(
                    User.id,
                    User.username,
                    Content.title.label('content_title'),
                    Favorite.created_at.label('action_date')
                ).select_from(
                    User
                ).join(
                    Favorite, User.id == Favorite.user_id
                ).outerjoin(
                    Content, Favorite.content_id == Content.id
                ).order_by(
                    User.id, Favorite.created_at
                ).limit(100)  # Ограничиваем для производительности
                
                result = await session.execute(query)
                navigation_data = result.fetchall()
                
                # Группируем по пользователям
                user_paths = {}
                for item in navigation_data:
                    user_id = item.id
                    if user_id not in user_paths:
                        user_paths[user_id] = {
                            "user_name": f"@{item.username}" if item.username else f"Пользователь #{user_id}",
                            "sessions_count": 1,
                            "steps": []
                        }
                    
                    user_paths[user_id]["steps"].append({
                        "action": "Избранное",
                        "content_title": item.content_title,
                        "is_current": False
                    })
                
                # Преобразуем в список
                paths = []
                for user_id, path_data in user_paths.items():
                    paths.append(path_data)
                
                return paths
                
        except Exception as e:
            logger.error(f"Error getting analytics navigation: {e}")
            return []

    async def get_analytics_sessions(self) -> List[Dict[str, Any]]:
        """Получение аналитики сессий"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем сессии пользователей
                query = select(
                    User.id,
                    User.username,
                    func.count(Favorite.id).label('actions_count'),
                    func.min(Favorite.created_at).label('session_start'),
                    func.max(Favorite.created_at).label('session_end')
                ).select_from(
                    User
                ).join(
                    Favorite, User.id == Favorite.user_id
                ).group_by(
                    User.id, User.username
                ).order_by(
                    func.max(Favorite.created_at).desc()
                ).limit(50)  # Ограничиваем для производительности
                
                result = await session.execute(query)
                sessions_data = result.fetchall()
                
                sessions = []
                for session_data in sessions_data:
                    # Вычисляем продолжительность сессии
                    if session_data.session_start and session_data.session_end:
                        duration = session_data.session_end - session_data.session_start
                        duration_str = f"{duration.seconds // 60}м {duration.seconds % 60}с"
                    else:
                        duration_str = "Неизвестно"
                    
                    sessions.append({
                        "user_name": f"@{session_data.username}" if session_data.username else f"Пользователь #{session_data.id}",
                        "duration": duration_str,
                        "actions": [
                            "Просмотр контента",
                            "Добавление в избранное",
                            "Навигация по разделам"
                        ]  # Заглушка
                    })
                
                return sessions
                
        except Exception as e:
            logger.error(f"Error getting analytics sessions: {e}")
            return []

    async def get_admins(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """Получение списка администраторов"""
        try:
            async with self.db_service.get_session() as session:
                if include_inactive:
                    query = select(Admin).order_by(Admin.created_at.desc())
                else:
                    query = select(Admin).where(Admin.is_active == True).order_by(Admin.created_at.desc())
                result = await session.execute(query)
                admins = result.scalars().all()
                
                return [
                    {
                        "id": admin.id,
                        "username": admin.username,
                        "first_name": admin.first_name,
                        "last_name": admin.last_name,
                        "telegram_id": admin.telegram_id,
                        "is_bot": admin.is_bot,
                        "language_code": admin.language_code,
                        "is_premium": admin.is_premium,
                        "role": admin.role,
                        "permissions": admin.permissions,
                        "is_active": admin.is_active,
                        "created_at": admin.created_at.isoformat() if admin.created_at else None,
                        "updated_at": admin.updated_at.isoformat() if admin.updated_at else None,
                        "last_login": admin.last_login.isoformat() if admin.last_login else None
                    }
                    for admin in admins
                ]
                
        except Exception as e:
            logger.error(f"Error getting admins: {e}")
            return []

    async def get_editors(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """Получение списка редакторов (администраторов)"""
        try:
            async with self.db_service.get_session() as session:
                # Редакторы - это администраторы из таблицы admins
                # Получаем только администраторов, НЕ обычных пользователей
                if include_inactive:
                    query = select(Admin).order_by(Admin.created_at.desc())
                else:
                    query = select(Admin).where(Admin.is_active == True).order_by(Admin.created_at.desc())
                result = await session.execute(query)
                admins = result.scalars().all()
                
                return [
                    {
                        "id": admin.id,
                        "username": admin.username,
                        "first_name": admin.first_name,
                        "last_name": admin.last_name,
                        "telegram_id": admin.telegram_id,
                        "is_bot": admin.is_bot,
                        "language_code": admin.language_code,
                        "is_premium": admin.is_premium,
                        "role": admin.role,
                        "permissions": admin.permissions,
                        "is_active": admin.is_active,
                        "created_at": admin.created_at.isoformat() if admin.created_at else None,
                        "updated_at": admin.updated_at.isoformat() if admin.updated_at else None,
                        "last_login": admin.last_login.isoformat() if admin.last_login else None
                    }
                    for admin in admins
                ]
                
        except Exception as e:
            logger.error(f"Error getting editors: {e}")
            return []
    
    # ========================== Notification Preferences ==========================
    
    async def get_notification_preferences(self) -> List[Dict[str, Any]]:
        """Получение всех настроек уведомлений"""
        try:
            async with self.db_service.get_session() as session:
                from ..database.models import NotificationPreferences
                
                stmt = select(NotificationPreferences)
                result = await session.execute(stmt)
                preferences = result.scalars().all()
                
                return [
                    {
                        "id": pref.id,
                        "telegram_id": pref.telegram_id,
                        "receive_in_bot": pref.receive_in_bot,
                        "receive_in_channel": pref.receive_in_channel,
                        "created_at": pref.created_at.isoformat() if pref.created_at else None,
                        "updated_at": pref.updated_at.isoformat() if pref.updated_at else None
                    }
                    for pref in preferences
                ]
                
        except Exception as e:
            logger.error(f"Error getting notification preferences: {e}")
            return []
    
    async def get_notification_preference(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Получение настроек уведомлений конкретного пользователя"""
        try:
            async with self.db_service.get_session() as session:
                from ..database.models import NotificationPreferences
                
                stmt = select(NotificationPreferences).where(
                    NotificationPreferences.telegram_id == telegram_id
                )
                result = await session.execute(stmt)
                pref = result.scalar_one_or_none()
                
                if pref:
                    return {
                        "id": pref.id,
                        "telegram_id": pref.telegram_id,
                        "receive_in_bot": pref.receive_in_bot,
                        "receive_in_channel": pref.receive_in_channel,
                        "created_at": pref.created_at.isoformat() if pref.created_at else None,
                        "updated_at": pref.updated_at.isoformat() if pref.updated_at else None
                    }
                
                # Если настройки не найдены, возвращаем значения по умолчанию
                return {
                    "telegram_id": telegram_id,
                    "receive_in_bot": True,
                    "receive_in_channel": False
                }
                
        except Exception as e:
            logger.error(f"Error getting notification preference for {telegram_id}: {e}")
            return None
    
    async def update_notification_preference(
        self, 
        telegram_id: int, 
        receive_in_bot: bool, 
        receive_in_channel: bool
    ) -> bool:
        """Обновление настроек уведомлений пользователя"""
        try:
            async with self.db_service.get_session() as session:
                from ..database.models import NotificationPreferences
                
                # Ищем существующие настройки
                stmt = select(NotificationPreferences).where(
                    NotificationPreferences.telegram_id == telegram_id
                )
                result = await session.execute(stmt)
                pref = result.scalar_one_or_none()
                
                if pref:
                    # Обновляем существующие настройки
                    pref.receive_in_bot = receive_in_bot
                    pref.receive_in_channel = receive_in_channel
                    pref.updated_at = datetime.utcnow()
                else:
                    # Создаем новые настройки
                    pref = NotificationPreferences(
                        telegram_id=telegram_id,
                        receive_in_bot=receive_in_bot,
                        receive_in_channel=receive_in_channel,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(pref)
                
                await session.commit()
                logger.info(f"Updated notification preferences for {telegram_id}: bot={receive_in_bot}, channel={receive_in_channel}")
                return True
                
        except Exception as e:
            logger.error(f"Error updating notification preference for {telegram_id}: {e}")
            return False
    
    async def get_notification_recipients(self, notification_type: str = "common") -> List[Dict[str, Any]]:
        """
        Получение списка получателей уведомлений с учетом их настроек.
        
        Args:
            notification_type: Тип уведомления ("common" - общее, "individual" - индивидуальное)
        
        Returns:
            Список получателей с информацией о способах доставки
        """
        try:
            # Получаем всех активных админов и редакторов
            admins = await self.get_admins(include_inactive=False)
            editors = await self.get_editors(include_inactive=False)
            
            # Объединяем списки, избегая дубликатов
            all_users = {}
            for admin in admins:
                telegram_id = admin.get("telegram_id")
                if telegram_id:
                    all_users[telegram_id] = admin
            
            for editor in editors:
                telegram_id = editor.get("telegram_id")
                if telegram_id and telegram_id not in all_users:
                    all_users[telegram_id] = editor
            
            # Получаем настройки уведомлений для всех пользователей
            recipients = []
            for telegram_id, user_data in all_users.items():
                preference = await self.get_notification_preference(telegram_id)
                
                if preference:
                    recipients.append({
                        "telegram_id": telegram_id,
                        "username": user_data.get("username"),
                        "first_name": user_data.get("first_name"),
                        "last_name": user_data.get("last_name"),
                        "role": user_data.get("role", "admin"),
                        "receive_in_bot": preference.get("receive_in_bot", True),
                        "receive_in_channel": preference.get("receive_in_channel", False)
                    })
            
            return recipients
            
        except Exception as e:
            logger.error(f"Error getting notification recipients: {e}")
            return []

    async def create_admin(self, telegram_id: int, username: str = "", first_name: str = "", last_name: str = "", is_bot: bool = False, language_code: str = "", is_premium: bool = False, is_active: bool = True, role: str = "admin") -> bool:
        """Создание администратора"""
        try:
            async with self.db_service.get_session() as session:
                from sqlalchemy import select
                
                # Проверяем, существует ли уже администратор с таким telegram_id
                result = await session.execute(
                    select(Admin).where(Admin.telegram_id == telegram_id)
                )
                existing_admin = result.scalar_one_or_none()
                
                if existing_admin:
                    # Если администратор существует, обновляем его роль и данные
                    existing_admin.role = role
                    existing_admin.username = username
                    existing_admin.first_name = first_name
                    existing_admin.last_name = last_name
                    existing_admin.is_bot = is_bot
                    existing_admin.language_code = language_code
                    existing_admin.is_premium = is_premium
                    existing_admin.is_active = is_active
                    existing_admin.updated_at = datetime.utcnow()
                    logger.info(f"Updated existing admin {telegram_id} to role {role}")
                else:
                    # Если администратор не существует, создаем нового
                    admin = Admin(
                        telegram_id=telegram_id,
                        username=username,
                        first_name=first_name,
                        last_name=last_name,
                        is_bot=is_bot,
                        language_code=language_code,
                        is_premium=is_premium,
                        role=role,
                        is_active=is_active,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(admin)
                    logger.info(f"Created new admin {telegram_id} with role {role}")
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error creating/updating admin: {e}")
            return False

    async def toggle_admin_status(self, admin_id: int) -> bool:
        """Переключение статуса администратора"""
        try:
            async with self.db_service.get_session() as session:
                query = select(Admin).where(Admin.id == admin_id)
                result = await session.execute(query)
                admin = result.scalar_one_or_none()
                
                if admin:
                    admin.is_active = not admin.is_active
                    admin.updated_at = datetime.utcnow()
                    await session.commit()
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Error toggling admin status: {e}")
            return False

    async def delete_admin(self, admin_id: int) -> bool:
        """Удаление администратора"""
        try:
            async with self.db_service.get_session() as session:
                query = select(Admin).where(Admin.id == admin_id)
                result = await session.execute(query)
                admin = result.scalar_one_or_none()
                
                if admin:
                    await session.delete(admin)
                    await session.commit()
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Error deleting admin: {e}")
            return False

    async def create_editor(self, telegram_id: int, username: str = "", is_active: bool = True) -> bool:
        """Создание редактора (создаем пользователя с правами редактора)"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, существует ли уже пользователь с таким telegram_id
                query = select(User).where(User.telegram_id == telegram_id)
                result = await session.execute(query)
                existing_user = result.scalar_one_or_none()
                
                if existing_user:
                    # Обновляем существующего пользователя
                    existing_user.username = username
                    existing_user.is_active = is_active
                    existing_user.updated_at = datetime.utcnow()
                else:
                    # Создаем нового пользователя
                    user = User(
                        telegram_id=telegram_id,
                        username=username,
                        first_name=username or f"User_{telegram_id}",
                        is_active=is_active,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(user)
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error creating editor: {e}")
            return False

    async def toggle_editor_status(self, editor_id: int) -> bool:
        """Переключение статуса редактора"""
        try:
            async with self.db_service.get_session() as session:
                query = select(User).where(User.id == editor_id)
                result = await session.execute(query)
                user = result.scalar_one_or_none()
                
                if user:
                    user.is_active = not user.is_active
                    user.updated_at = datetime.utcnow()
                    await session.commit()
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Error toggling editor status: {e}")
            return False

    async def delete_user(self, user_id: int) -> bool:
        """Удаление пользователя (с каскадным удалением связанных данных)"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, что пользователь существует
                query = select(User).where(User.id == user_id)
                result = await session.execute(query)
                user = result.scalar_one_or_none()
                
                if not user:
                    logger.warning(f"User {user_id} not found")
                    return False
                
                # Проверяем, не является ли пользователь администратором
                admin_query = select(Admin).where(Admin.telegram_id == user.telegram_id)
                admin_result = await session.execute(admin_query)
                admin = admin_result.scalar_one_or_none()
                
                if admin:
                    logger.warning(f"Cannot delete user {user_id} - user is an admin")
                    return False
                
                # Каскадное удаление происходит автоматически благодаря relationships
                # User имеет favorites и analytics с cascade="all, delete-orphan"
                await session.delete(user)
                await session.commit()
                logger.info(f"User {user_id} deleted successfully")
                return True
                
        except Exception as e:
            logger.error(f"Error deleting user {user_id}: {e}")
            return False

    async def delete_editor(self, editor_id: int) -> bool:
        """Удаление редактора"""
        try:
            async with self.db_service.get_session() as session:
                query = select(User).where(User.id == editor_id)
                result = await session.execute(query)
                user = result.scalar_one_or_none()
                
                if user:
                    await session.delete(user)
                    await session.commit()
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Error deleting editor: {e}")
            return False

    async def get_pagination_settings(self) -> Dict[str, Optional[int]]:
        """Получение настроек пагинации"""
        try:
            from ..services.config_service import ConfigService
            config_service = ConfigService(self.db_service)
            return await config_service.get_pagination_settings()
        except Exception as e:
            logger.error(f"Error getting pagination settings: {e}")
            return {
                "categories_per_page": 10,
                "content_per_page": 5,
                "favorites_per_page": 5
            }
    
    async def update_pagination_settings(
        self,
        categories_per_page: Optional[int] = None,
        content_per_page: Optional[int] = None,
        favorites_per_page: Optional[int] = None
    ) -> bool:
        """Обновление настроек пагинации"""
        try:
            from ..services.config_service import ConfigService
            config_service = ConfigService(self.db_service)
            return await config_service.update_pagination_settings(
                categories_per_page=categories_per_page,
                content_per_page=content_per_page,
                favorites_per_page=favorites_per_page
            )
        except Exception as e:
            logger.error(f"Error updating pagination settings: {e}")
            return False
    
    async def get_bot_settings(self) -> Dict[str, Any]:
        """Получение настроек бота"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем все настройки бота
                query = select(BotSettings)
                result = await session.execute(query)
                settings_list = result.scalars().all()
                
                # Преобразуем в словарь
                settings_dict = {setting.key: setting.value for setting in settings_list}
                
                # Получаем статус
                status = settings_dict.get("bot_status", "inactive")
                
                # Получаем время запуска
                start_time_str = settings_dict.get("start_time")
                start_time = None
                if start_time_str:
                    try:
                        from datetime import datetime
                        start_time = datetime.fromisoformat(start_time_str)
                    except:
                        start_time = None
                
                return {
                    "success": True,
                    "status": status,
                    "start_time": start_time.isoformat() if start_time else None,
                    "uptime": "5м 30с",  # Заглушка
                    "messages_processed": int(settings_dict.get("messages_processed", 0)),
                    "settings": settings_dict  # Добавляем все настройки
                }
                
        except Exception as e:
            logger.error(f"Error getting bot settings: {e}")
            return {
                "success": False,
                "status": "unknown",
                "start_time": None,
                "uptime": "0с",
                "messages_processed": 0,
                "settings": {}
            }

    async def save_bot_token(self, token: str) -> bool:
        """Сохранение токена бота"""
        try:
            async with self.db_service.get_session() as session:
                # Ищем существующую настройку токена
                query = select(BotSettings).where(BotSettings.key == "bot_token")
                result = await session.execute(query)
                settings = result.scalar_one_or_none()
                
                if settings:
                    # Обновляем существующую настройку
                    settings.value = token
                    settings.updated_at = datetime.utcnow()
                else:
                    # Создаем новую настройку
                    settings = BotSettings(
                        key="bot_token",
                        value=token,
                        description="Токен Telegram бота",
                        is_public=False,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(settings)
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving bot token: {e}")
            return False

    async def delete_bot_token(self) -> bool:
        """Удаление токена бота"""
        try:
            async with self.db_service.get_session() as session:
                # Ищем существующую настройку токена
                query = select(BotSettings).where(BotSettings.key == "bot_token")
                result = await session.execute(query)
                settings = result.scalar_one_or_none()
                
                if settings:
                    # Удаляем настройку токена
                    await session.delete(settings)
                    await session.commit()
                    logger.info("Bot token deleted successfully")
                    return True
                else:
                    logger.warning("Bot token not found in database")
                    return True  # Уже удален
                
        except Exception as e:
            logger.error(f"Error deleting bot token: {e}")
            return False

    async def start_bot(self) -> bool:
        """Запуск бота"""
        try:
            async with self.db_service.get_session() as session:
                # Ищем настройку статуса бота
                query = select(BotSettings).where(BotSettings.key == "bot_status")
                result = await session.execute(query)
                settings = result.scalar_one_or_none()
                
                if settings:
                    settings.value = "active"
                    settings.updated_at = datetime.utcnow()
                else:
                    settings = BotSettings(
                        key="bot_status",
                        value="active",
                        description="Статус бота (active/inactive)",
                        is_public=False,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(settings)
                
                # Ищем настройку времени запуска
                query = select(BotSettings).where(BotSettings.key == "start_time")
                result = await session.execute(query)
                start_time_settings = result.scalar_one_or_none()
                
                if start_time_settings:
                    start_time_settings.value = datetime.utcnow().isoformat()
                    start_time_settings.updated_at = datetime.utcnow()
                else:
                    start_time_settings = BotSettings(
                        key="start_time",
                        value=datetime.utcnow().isoformat(),
                        description="Время запуска бота",
                        is_public=False,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(start_time_settings)
                
                # Создаем файл-флаг для управления ботом
                try:
                    import os
                    flag_file = os.path.join(os.getcwd(), '.bot_control', 'start.flag')
                    os.makedirs(os.path.dirname(flag_file), exist_ok=True)
                    with open(flag_file, 'w') as f:
                        f.write(datetime.utcnow().isoformat())
                    logger.info(f"✅ Bot start flag created: {flag_file}")
                except Exception as flag_err:
                    logger.warning(f"⚠️ Could not create bot control flag: {flag_err}")
                
                await session.commit()
                logger.info("✅ Bot status set to 'active' in database")
                return True
                
        except Exception as e:
            logger.error(f"Error starting bot: {e}")
            return False

    async def stop_bot(self) -> bool:
        """Остановка бота"""
        try:
            async with self.db_service.get_session() as session:
                # Ищем настройку статуса бота
                query = select(BotSettings).where(BotSettings.key == "bot_status")
                result = await session.execute(query)
                settings = result.scalar_one_or_none()
                
                if settings:
                    settings.value = "inactive"
                    settings.updated_at = datetime.utcnow()
                else:
                    settings = BotSettings(
                        key="bot_status",
                        value="inactive",
                        description="Статус бота (active/inactive)",
                        is_public=False,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(settings)
                
                # Создаем файл-флаг для остановки бота
                try:
                    import os
                    flag_file = os.path.join(os.getcwd(), '.bot_control', 'stop.flag')
                    os.makedirs(os.path.dirname(flag_file), exist_ok=True)
                    with open(flag_file, 'w') as f:
                        f.write(datetime.utcnow().isoformat())
                    logger.info(f"✅ Bot stop flag created: {flag_file}")
                except Exception as flag_err:
                    logger.warning(f"⚠️ Could not create bot control flag: {flag_err}")
                
                await session.commit()
                logger.info("✅ Bot status set to 'inactive' in database")
                return True
                
        except Exception as e:
            logger.error(f"Error stopping bot: {e}")
            return False

    async def restart_bot(self) -> bool:
        """Перезапуск бота"""
        try:
            # Сначала останавливаем
            await self.stop_bot()
            # Затем запускаем
            return await self.start_bot()
                
        except Exception as e:
            logger.error(f"Error restarting bot: {e}")
            return False

    async def get_system_settings(self) -> Dict[str, Any]:
        """Получение системных настроек"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем все настройки системы
                query = select(BotSettings).where(BotSettings.key.in_([
                    "auto_update_stats", "development_mode", "user_action_logging",
                    "error_notifications", "new_user_notifications", "email_notifications",
                    "notification_email", "content_sort_order",
                    # Старые поля для совместимости
                    "max_file_size", "session_timeout", "max_users_per_page", "enable_logging"
                ]))
                result = await session.execute(query)
                settings_list = result.scalars().all()
                
                # Преобразуем в словарь
                settings_dict = {setting.key: setting.value for setting in settings_list}
                
                return {
                    "auto_update_stats": settings_dict.get("auto_update_stats", "true").lower() == "true",
                    "development_mode": settings_dict.get("development_mode", "false").lower() == "true",
                    "user_action_logging": settings_dict.get("user_action_logging", "true").lower() == "true",
                    "error_notifications": settings_dict.get("error_notifications", "true").lower() == "true",
                    "new_user_notifications": settings_dict.get("new_user_notifications", "true").lower() == "true",
                    "email_notifications": settings_dict.get("email_notifications", "false").lower() == "true",
                    "notification_email": settings_dict.get("notification_email", ""),
                    "content_sort_order": settings_dict.get("content_sort_order", "order"),
                    # Старые поля для совместимости
                    "max_file_size": int(settings_dict.get("max_file_size", 10)),
                    "session_timeout": int(settings_dict.get("session_timeout", 30)),
                    "max_users_per_page": int(settings_dict.get("max_users_per_page", 20)),
                    "enable_logging": settings_dict.get("enable_logging", "true").lower() == "true"
                }
                
        except Exception as e:
            logger.error(f"Error getting system settings: {e}")
            return {
                "auto_update_stats": True,
                "development_mode": False,
                "user_action_logging": True,
                "error_notifications": True,
                "new_user_notifications": True,
                "email_notifications": False,
                "notification_email": "",
                "content_sort_order": "order",
                # Старые поля для совместимости
                "max_file_size": 10,
                "session_timeout": 30,
                "max_users_per_page": 20,
                "enable_logging": True
            }

    async def save_system_settings(self, settings: Dict[str, Any]) -> bool:
        """Сохранение системных настроек"""
        try:
            async with self.db_service.get_session() as session:
                # Сохраняем каждую настройку отдельно
                for key, value in settings.items():
                    query = select(BotSettings).where(BotSettings.key == key)
                    result = await session.execute(query)
                    setting = result.scalar_one_or_none()
                    
                    if setting:
                        # Обновляем существующую настройку
                        setting.value = str(value)
                        setting.updated_at = datetime.utcnow()
                    else:
                        # Создаем новую настройку
                        setting = BotSettings(
                            key=key,
                            value=str(value),
                            description=f"Системная настройка: {key}",
                            is_public=False,
                            created_at=datetime.utcnow(),
                            updated_at=datetime.utcnow()
                        )
                        session.add(setting)
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving system settings: {e}")
            return False

    async def clear_cache(self) -> bool:
        """Очистка кэша"""
        try:
            # Здесь можно добавить логику очистки кэша
            # Пока возвращаем True как заглушку
            return True
                
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False

    async def export_data(self) -> Dict[str, Any]:
        """Экспорт данных"""
        try:
            async with self.db_service.get_session() as session:
                # Экспортируем основные данные
                sections_query = select(Section)
                sections_result = await session.execute(sections_query)
                sections = sections_result.scalars().all()
                
                categories_query = select(Category)
                categories_result = await session.execute(categories_query)
                categories = categories_result.scalars().all()
                
                contents_query = select(Content)
                contents_result = await session.execute(contents_query)
                contents = contents_result.scalars().all()
                
                users_query = select(User)
                users_result = await session.execute(users_query)
                users = users_result.scalars().all()
                
                return {
                    "export_date": datetime.utcnow().isoformat(),
                    "sections": [
                        {
                            "id": section.id,
                            "title": section.title,
                            "description": section.description,
                            "emoji": section.emoji,
                            "order": section.order,
                            "is_active": section.is_active,
                            "created_at": section.created_at.isoformat() if section.created_at else None
                        }
                        for section in sections
                    ],
                    "categories": [
                        {
                            "id": category.id,
                            "title": category.title,
                            "description": category.description,
                            "emoji": category.emoji,
                            "order": category.order,
                            "is_active": category.is_active,
                            "section_id": category.section_id,
                            "parent_id": category.parent_id,
                            "created_at": category.created_at.isoformat() if category.created_at else None
                        }
                        for category in categories
                    ],
                    "contents": [
                        {
                            "id": content.id,
                            "title": content.title,
                            "text": content.text,
                            "media_files": content.media_files,
                            "buttons": content.buttons,
                            "is_favorite": content.is_favorite,
                            "order": content.order,
                            "is_active": content.is_active,
                            "section_id": content.section_id,
                            "category_id": content.category_id,
                            "created_at": content.created_at.isoformat() if content.created_at else None
                        }
                        for content in contents
                    ],
                    "users": [
                        {
                            "id": user.id,
                            "username": user.username,
                            "telegram_id": user.telegram_id,
                            "is_active": user.is_active,
                            "created_at": user.created_at.isoformat() if user.created_at else None
                        }
                        for user in users
                    ]
                }
                
        except Exception as e:
            logger.error(f"Error exporting data: {e}")
            return {"error": str(e)}

    async def reset_system(self) -> bool:
        """Сброс системы"""
        try:
            async with self.db_service.get_session() as session:
                # Удаляем все данные (кроме админов)
                await session.execute(delete(Favorite))
                await session.execute(delete(ContentAnalytics))
                await session.execute(delete(UserAnalytics))
                await session.execute(delete(Content))
                await session.execute(delete(Category))
                await session.execute(delete(Section))
                await session.execute(delete(User))
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error resetting system: {e}")
            return False
    
    async def clear_database_completely(self) -> bool:
        """Полная очистка базы данных (включая админов)"""
        try:
            async with self.db_service.get_session() as session:
                # Удаляем ВСЕ данные включая админов
                await session.execute(delete(Favorite))
                await session.execute(delete(ContentAnalytics))
                await session.execute(delete(UserAnalytics))
                await session.execute(delete(Content))
                await session.execute(delete(Category))
                await session.execute(delete(Section))
                await session.execute(delete(User))
                await session.execute(delete(Admin))
                await session.execute(delete(BotSettings))
                
                await session.commit()
                logger.info("Database completely cleared")
                return True
                
        except Exception as e:
            logger.error(f"Error clearing database completely: {e}")
            return False

    # Методы для работы с приватным каналом
    async def get_private_channel_settings(self) -> Dict[str, Any]:
        """Получение настроек приватного канала"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем настройки приватного канала
                channel_id_query = select(BotSettings.value).where(BotSettings.key == 'private_channel_id')
                channel_link_query = select(BotSettings.value).where(BotSettings.key == 'private_channel_invite_link')
                
                channel_id_result = await session.execute(channel_id_query)
                channel_link_result = await session.execute(channel_link_query)
                
                channel_id = channel_id_result.scalar_one_or_none()
                channel_invite_link = channel_link_result.scalar_one_or_none()
                
                return {
                    "success": True,
                    "channel_id": channel_id,
                    "channel_invite_link": channel_invite_link
                }
                
        except Exception as e:
            logger.error(f"Error getting private channel settings: {e}")
            return {"success": False, "error": str(e)}

    async def save_private_channel_settings(self, channel_id: Optional[str], channel_invite_link: Optional[str]) -> bool:
        """Сохранение настроек приватного канала"""
        try:
            async with self.db_service.get_session() as session:
                # Сохраняем ID канала
                if channel_id:
                    # Используем merge для обновления существующей записи или создания новой
                    existing_id = await session.execute(
                        select(BotSettings).where(BotSettings.key == 'private_channel_id')
                    )
                    existing_id_record = existing_id.scalar_one_or_none()
                    
                    if existing_id_record:
                        existing_id_record.value = channel_id
                        existing_id_record.updated_at = datetime.utcnow()
                    else:
                        new_id_record = BotSettings(
                            key='private_channel_id',
                            value=channel_id,
                            description='ID приватного канала для медиафайлов',
                            is_public=False
                        )
                        session.add(new_id_record)
                else:
                    # Удаляем настройку, если ID не указан
                    await session.execute(
                        delete(BotSettings).where(BotSettings.key == 'private_channel_id')
                    )
                
                # Сохраняем пригласительную ссылку
                if channel_invite_link:
                    # Используем merge для обновления существующей записи или создания новой
                    existing_link = await session.execute(
                        select(BotSettings).where(BotSettings.key == 'private_channel_invite_link')
                    )
                    existing_link_record = existing_link.scalar_one_or_none()
                    
                    if existing_link_record:
                        existing_link_record.value = channel_invite_link
                        existing_link_record.updated_at = datetime.utcnow()
                    else:
                        new_link_record = BotSettings(
                            key='private_channel_invite_link',
                            value=channel_invite_link,
                            description='Пригласительная ссылка приватного канала для медиафайлов',
                            is_public=False
                        )
                        session.add(new_link_record)
                else:
                    # Удаляем настройку, если ссылка не указана
                    await session.execute(
                        delete(BotSettings).where(BotSettings.key == 'private_channel_invite_link')
                    )
                
                await session.commit()
                logger.info(f"Private channel settings saved: channel_id={channel_id}, invite_link={channel_invite_link}")
                return True
                
        except Exception as e:
            logger.error(f"Error saving private channel settings: {e}")
            return False

    async def get_channel_id_from_invite_link(self, invite_link: str) -> Optional[str]:
        """Получение ID канала из пригласительной ссылки"""
        try:
            # Получаем токен бота
            bot_token = await self.get_bot_token()
            if not bot_token:
                logger.error("Bot token not found for getting channel ID")
                return None
            
            # Импортируем aiogram
            try:
                from aiogram import Bot
                from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
                
                # Создаем экземпляр бота
                bot = Bot(token=bot_token)
                
                # Пытаемся получить информацию о канале через пригласительную ссылку
                try:
                    # Используем метод get_chat с пригласительной ссылкой
                    chat = await bot.get_chat(invite_link)
                    channel_id = str(chat.id)
                    logger.info(f"Successfully got channel ID from invite link: {channel_id}")
                    return channel_id
                except TelegramBadRequest as e:
                    logger.error(f"Failed to get channel ID from invite link: {e}")
                    logger.warning("This usually means:")
                    logger.warning("1. Bot is not added to the channel")
                    logger.warning("2. Invite link is invalid or expired")
                    logger.warning("3. Bot doesn't have permission to access the channel")
                    return None
                except TelegramForbiddenError as e:
                    logger.error(f"Access forbidden to channel via invite link: {e}")
                    logger.warning("Bot needs to be added to the channel as an admin")
                    return None
                finally:
                    # Закрываем сессию бота
                    await bot.session.close()
                
            except ImportError:
                logger.warning("Aiogram not available for getting channel ID")
                return None
            
        except Exception as e:
            logger.error(f"Error getting channel ID from invite link: {e}")
            return None

    async def get_channel_id_from_username(self, username: str) -> Optional[str]:
        """Получение ID канала из username (например, @channel_name)"""
        try:
            # Получаем токен бота
            bot_token = await self.get_bot_token()
            if not bot_token:
                logger.error("Bot token not found for getting channel ID")
                return None
            
            # Импортируем aiogram
            try:
                from aiogram import Bot
                from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
                
                # Создаем экземпляр бота
                bot = Bot(token=bot_token)
                
                # Пытаемся получить информацию о канале через username
                try:
                    # Используем метод get_chat с username
                    chat = await bot.get_chat(f"@{username}")
                    channel_id = str(chat.id)
                    logger.info(f"Successfully got channel ID from username @{username}: {channel_id}")
                    return channel_id
                except TelegramBadRequest as e:
                    logger.error(f"Failed to get channel ID from username @{username}: {e}")
                    logger.warning("This usually means:")
                    logger.warning("1. Channel username is incorrect")
                    logger.warning("2. Channel is private and bot is not added")
                    logger.warning("3. Channel doesn't exist")
                    return None
                except TelegramForbiddenError as e:
                    logger.error(f"Access forbidden to channel @{username}: {e}")
                    logger.warning("Bot needs to be added to the channel as an admin")
                    return None
                finally:
                    # Закрываем сессию бота
                    await bot.session.close()
                
            except ImportError:
                logger.warning("Aiogram not available for getting channel ID")
                return None
            
        except Exception as e:
            logger.error(f"Error getting channel ID from username: {e}")
            return None

    async def test_private_channel(self, channel_id: Optional[str], channel_invite_link: Optional[str]) -> bool:
        """Тестирование приватного канала"""
        try:
            # Проверяем, что хотя бы одно поле заполнено
            if not channel_id and not channel_invite_link:
                logger.error("No channel data provided for testing")
                return False
            
            # Проверяем формат данных
            if channel_id:
                if not channel_id.startswith('-100') or len(channel_id) < 10:
                    logger.error(f"Invalid channel ID format: {channel_id}")
                    return False
            
            if channel_invite_link:
                if not channel_invite_link.startswith('https://t.me/+'):
                    logger.error(f"Invalid invite link format: {channel_invite_link}")
                    return False
            
            # Получаем токен бота для тестирования
            bot_token = await self.get_bot_token()
            if not bot_token:
                logger.error("Bot token not found for testing")
                return False
            
            # Импортируем aiogram для тестирования
            try:
                from aiogram import Bot
                from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
                
                # Создаем экземпляр бота для тестирования
                bot = Bot(token=bot_token)
                
                # Тестируем доступ к каналу
                if channel_id:
                    try:
                        # Пытаемся получить информацию о канале
                        chat = await bot.get_chat(channel_id)
                        logger.info(f"Channel access test successful: {chat.title} (ID: {channel_id})")
                        return True
                    except TelegramBadRequest as e:
                        logger.error(f"Channel ID test failed: {e}")
                        return False
                    except TelegramForbiddenError as e:
                        logger.error(f"Channel access forbidden: {e}")
                        return False
                
                elif channel_invite_link:
                    try:
                        # Пытаемся получить ID канала из пригласительной ссылки
                        resolved_channel_id = await self.get_channel_id_from_invite_link(channel_invite_link)
                        if resolved_channel_id:
                            logger.info(f"Invite link test successful, resolved channel ID: {resolved_channel_id}")
                            return True
                        else:
                            logger.error(f"Failed to resolve channel ID from invite link: {channel_invite_link}")
                            return False
                    except Exception as e:
                        logger.error(f"Invite link test failed: {e}")
                        return False
                
            except ImportError:
                logger.warning("Aiogram not available for testing, using basic validation")
                # Если aiogram недоступен, используем базовую валидацию
                logger.info(f"Basic channel test passed: channel_id={channel_id}, invite_link={channel_invite_link}")
                return True
            
        except Exception as e:
            logger.error(f"Error testing private channel: {e}")
            return False

    async def get_bot_token(self) -> Optional[str]:
        """Получение токена бота из базы данных"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(BotSettings.value).where(BotSettings.key == 'bot_token')
                )
                token = result.scalar_one_or_none()
                return token
        except Exception as e:
            logger.error(f"Error getting bot token: {e}")
            return None

    async def get_bot_status(self) -> Dict[str, Any]:
        """Получение статуса бота"""
        try:
            # Здесь должна быть логика проверки статуса бота
            # Пока что возвращаем базовую информацию
            return {
                "is_running": False,  # TODO: Реализовать проверку статуса бота
                "status": "stopped",
                "start_time": None,
                "uptime": None,
                "messages_processed": 0
            }
            
        except Exception as e:
            logger.error(f"Error getting bot status: {e}")
            return {"is_running": False, "status": "error"}

    async def get_database_overview(self) -> Dict[str, Any]:
        """Получение обзора базы данных"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем список всех таблиц
                tables_result = await session.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                )
                table_names = [row[0] for row in tables_result.fetchall()]
                
                tables = []
                total_records = 0
                
                # Описания таблиц
                table_descriptions = {
                    'users': 'Пользователи бота',
                    'sections': 'Разделы контента',
                    'categories': 'Категории контента',
                    'content': 'Контент (посты, медиа)',
                    'bot_settings': 'Настройки бота',
                    'user_favorites': 'Избранное пользователей',
                    'user_applications': 'Заявки пользователей',
                    'analytics': 'Аналитика и статистика',
                    'admins': 'Администраторы',
                    'editors': 'Редакторы'
                }
                
                for table_name in table_names:
                    try:
                        # Получаем количество записей в таблице
                        count_result = await session.execute(
                            text(f"SELECT COUNT(*) FROM {table_name}")
                        )
                        count = count_result.scalar()
                        
                        tables.append({
                            'name': table_name,
                            'count': count,
                            'description': table_descriptions.get(table_name, 'Описание отсутствует')
                        })
                        
                        total_records += count
                    except Exception as e:
                        logger.warning(f"Error getting count for table {table_name}: {e}")
                        tables.append({
                            'name': table_name,
                            'count': 0,
                            'description': table_descriptions.get(table_name, 'Описание отсутствует')
                        })
                
                return {
                    'success': True,
                    'total_tables': len(tables),
                    'total_records': total_records,
                    'tables': tables
                }
                
        except Exception as e:
            logger.error(f"Error getting database overview: {e}")
            return {
                'success': False,
                'error': str(e),
                'total_tables': 0,
                'total_records': 0,
                'tables': []
            }

    async def get_table_data(self, table_name: str, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """Получение данных из таблицы"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем существование таблицы
                table_check = await session.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table' AND name=:table_name"),
                    {"table_name": table_name}
                )
                if not table_check.fetchone():
                    return {
                        'success': False,
                        'error': f'Table {table_name} does not exist',
                        'columns': [],
                        'rows': [],
                        'total_count': 0
                    }
                
                # Получаем общее количество записей
                count_result = await session.execute(
                    text(f"SELECT COUNT(*) FROM {table_name}")
                )
                total_count = count_result.scalar()
                
                # Получаем структуру таблицы
                columns_result = await session.execute(
                    text(f"PRAGMA table_info({table_name})")
                )
                columns = [row[1] for row in columns_result.fetchall()]
                
                # Получаем данные с пагинацией
                data_result = await session.execute(
                    text(f"SELECT * FROM {table_name} LIMIT :limit OFFSET :offset"),
                    {"limit": limit, "offset": offset}
                )
                rows = [dict(row._mapping) for row in data_result.fetchall()]
                
                return {
                    'success': True,
                    'columns': columns,
                    'rows': rows,
                    'total_count': total_count,
                    'limit': limit,
                    'offset': offset
                }
                
        except Exception as e:
            logger.error(f"Error getting table data for {table_name}: {e}")
            return {
                'success': False,
                'error': str(e),
                'columns': [],
                'rows': [],
                'total_count': 0
            }

    async def get_database_relationships(self) -> Dict[str, Any]:
        """Получение связей между таблицами"""
        try:
            # Предопределенные связи для нашей базы данных
            relationships = [
                {
                    'name': 'Пользователи → Избранное',
                    'description': 'Связь между пользователями и их избранным контентом',
                    'table': 'users',
                    'related_table': 'user_favorites',
                    'type': 'One-to-Many'
                },
                {
                    'name': 'Пользователи → Заявки',
                    'description': 'Связь между пользователями и их заявками',
                    'table': 'users',
                    'related_table': 'user_applications',
                    'type': 'One-to-Many'
                },
                {
                    'name': 'Разделы → Категории',
                    'description': 'Связь между разделами и категориями',
                    'table': 'sections',
                    'related_table': 'categories',
                    'type': 'One-to-Many'
                },
                {
                    'name': 'Категории → Контент',
                    'description': 'Связь между категориями и контентом',
                    'table': 'categories',
                    'related_table': 'content',
                    'type': 'One-to-Many'
                },
                {
                    'name': 'Контент → Избранное',
                    'description': 'Связь между контентом и избранным пользователей',
                    'table': 'content',
                    'related_table': 'user_favorites',
                    'type': 'One-to-Many'
                },
                {
                    'name': 'Пользователи → Аналитика',
                    'description': 'Связь между пользователями и их аналитикой',
                    'table': 'users',
                    'related_table': 'analytics',
                    'type': 'One-to-Many'
                }
            ]
            
            return {
                'success': True,
                'relationships': relationships
            }
            
        except Exception as e:
            logger.error(f"Error getting database relationships: {e}")
            return {
                'success': False,
                'error': str(e),
                'relationships': []
            }

    # === МЕТОДЫ ДЛЯ РАБОТЫ С ПРИВЕТСТВИЯМИ ===

    async def get_welcome_messages(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """Получение списка приветственных сообщений"""
        try:
            async with self.db_service.get_session() as session:
                if include_inactive:
                    query = select(WelcomeMessage).order_by(WelcomeMessage.order_index.asc(), WelcomeMessage.created_at.desc())
                else:
                    query = select(WelcomeMessage).where(WelcomeMessage.is_active == True).order_by(WelcomeMessage.order_index.asc(), WelcomeMessage.created_at.desc())
                
                result = await session.execute(query)
                messages = result.scalars().all()
                
                return [
                    {
                        "id": msg.id,
                        "title": msg.title,
                        "text": msg.text,
                        "photo_file_id": msg.photo_file_id,
                        "photo_order": msg.photo_order,
                        "video_file_id": msg.video_file_id,
                        "video_order": msg.video_order,
                        "document_file_id": msg.document_file_id,
                        "document_order": msg.document_order,
                        "audio_file_id": msg.audio_file_id,
                        "audio_order": msg.audio_order,
                        "voice_file_id": msg.voice_file_id,
                        "voice_order": msg.voice_order,
                        "video_note_file_id": msg.video_note_file_id,
                        "video_note_order": msg.video_note_order,
                        "parse_mode": msg.parse_mode,
                        "disable_web_page_preview": msg.disable_web_page_preview,
                        "show_contact_button": msg.show_contact_button,
                        "contact_button_text": msg.contact_button_text,
                        "contact_type": msg.contact_type,
                        "contact_info": msg.contact_info,
                        "contact_request_name": msg.contact_request_name,
                        "contact_request_phone": msg.contact_request_phone,
                        "contact_request_message": msg.contact_request_message,
                        "button_text": msg.button_text,
                        "button_url": msg.button_url,
                        "button_callback": msg.button_callback,
                        "is_active": msg.is_active,
                        "order_index": msg.order_index,
                        "created_at": msg.created_at.isoformat() if msg.created_at else None,
                        "updated_at": msg.updated_at.isoformat() if msg.updated_at else None
                    }
                    for msg in messages
                ]
                
        except Exception as e:
            logger.error(f"Error getting welcome messages: {e}")
            return []

    async def get_welcome_message(self, message_id: int) -> Optional[Dict[str, Any]]:
        """Получение конкретного приветственного сообщения"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(WelcomeMessage).where(WelcomeMessage.id == message_id)
                )
                msg = result.scalar_one_or_none()
                
                if not msg:
                    return None
                
                return {
                    "id": msg.id,
                    "title": msg.title,
                    "text": msg.text,
                    "photo_file_id": msg.photo_file_id,
                    "photo_order": msg.photo_order,
                    "video_file_id": msg.video_file_id,
                    "video_order": msg.video_order,
                    "document_file_id": msg.document_file_id,
                    "document_order": msg.document_order,
                    "audio_file_id": msg.audio_file_id,
                    "audio_order": msg.audio_order,
                    "voice_file_id": msg.voice_file_id,
                    "voice_order": msg.voice_order,
                    "video_note_file_id": msg.video_note_file_id,
                    "video_note_order": msg.video_note_order,
                    "parse_mode": msg.parse_mode,
                    "disable_web_page_preview": msg.disable_web_page_preview,
                    "button_text": msg.button_text,
                    "button_url": msg.button_url,
                    "button_callback": msg.button_callback,
                    "show_contact_button": msg.show_contact_button,
                    "contact_button_text": msg.contact_button_text,
                    "contact_type": msg.contact_type,
                    "contact_info": msg.contact_info,
                    "contact_request_name": msg.contact_request_name,
                    "contact_request_phone": msg.contact_request_phone,
                    "contact_request_message": msg.contact_request_message,
                    "is_active": msg.is_active,
                    "order_index": msg.order_index,
                    "created_at": msg.created_at.isoformat() if msg.created_at else None,
                    "updated_at": msg.updated_at.isoformat() if msg.updated_at else None
                }
                
        except Exception as e:
            logger.error(f"Error getting welcome message {message_id}: {e}")
            return None

    async def get_active_welcome_message(self) -> Optional[Dict[str, Any]]:
        """Получение активного приветственного сообщения"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(WelcomeMessage).where(WelcomeMessage.is_active == True)
                )
                msg = result.scalar_one_or_none()
                
                if not msg:
                    return None
                
                return {
                    "id": msg.id,
                    "title": msg.title,
                    "text": msg.text,
                    "photo_file_id": msg.photo_file_id,
                    "photo_order": msg.photo_order,
                    "video_file_id": msg.video_file_id,
                    "video_order": msg.video_order,
                    "document_file_id": msg.document_file_id,
                    "document_order": msg.document_order,
                    "audio_file_id": msg.audio_file_id,
                    "audio_order": msg.audio_order,
                    "voice_file_id": msg.voice_file_id,
                    "voice_order": msg.voice_order,
                    "video_note_file_id": msg.video_note_file_id,
                    "video_note_order": msg.video_note_order,
                    "parse_mode": msg.parse_mode,
                    "disable_web_page_preview": msg.disable_web_page_preview,
                    "button_text": msg.button_text,
                    "button_url": msg.button_url,
                    "button_callback": msg.button_callback,
                    "show_contact_button": msg.show_contact_button,
                    "contact_button_text": msg.contact_button_text,
                    "contact_type": msg.contact_type,
                    "contact_info": msg.contact_info,
                    "contact_request_name": msg.contact_request_name,
                    "contact_request_phone": msg.contact_request_phone,
                    "contact_request_message": msg.contact_request_message,
                    "is_active": msg.is_active,
                    "order_index": msg.order_index,
                    "created_at": msg.created_at.isoformat() if msg.created_at else None,
                    "updated_at": msg.updated_at.isoformat() if msg.updated_at else None
                }
                
        except Exception as e:
            logger.error(f"Error getting active welcome message: {e}")
            return None

    async def create_welcome_message(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Создание нового приветственного сообщения"""
        try:
            async with self.db_service.get_session() as session:
                # Если новое сообщение должно быть активным, деактивируем все остальные
                # Убрали автоматическую деактивацию других приветствий
                # Теперь можно активировать несколько приветствий одновременно
                
                new_message = WelcomeMessage(
                    title=data['title'],
                    text=data.get('text'),
                    photo_file_id=data.get('photo_file_id'),
                    photo_order=data.get('photo_order', 1),
                    video_file_id=data.get('video_file_id'),
                    video_order=data.get('video_order', 2),
                    document_file_id=data.get('document_file_id'),
                    document_order=data.get('document_order', 3),
                    audio_file_id=data.get('audio_file_id'),
                    audio_order=data.get('audio_order', 4),
                    voice_file_id=data.get('voice_file_id'),
                    voice_order=data.get('voice_order', 5),
                    video_note_file_id=data.get('video_note_file_id'),
                    video_note_order=data.get('video_note_order', 6),
                    parse_mode=data.get('parse_mode'),
                    disable_web_page_preview=data.get('disable_web_page_preview', False),
                    button_text=data.get('button_text'),
                    button_url=data.get('button_url'),
                    button_callback=data.get('button_callback'),
                    show_contact_button=data.get('show_contact_button', False),
                    contact_button_text=data.get('contact_button_text'),
                    contact_type=data.get('contact_type'),
                    contact_info=data.get('contact_info'),
                    contact_request_name=data.get('contact_request_name', True),
                    contact_request_phone=data.get('contact_request_phone', True),
                    contact_request_message=data.get('contact_request_message', True),
                    is_active=data.get('is_active', False),
                    order_index=data.get('order_index', 0)
                )
                
                session.add(new_message)
                await session.commit()
                await session.refresh(new_message)
                
                return {
                    "id": new_message.id,
                    "title": new_message.title,
                    "text": new_message.text,
                    "photo_file_id": new_message.photo_file_id,
                    "photo_order": new_message.photo_order,
                    "video_file_id": new_message.video_file_id,
                    "video_order": new_message.video_order,
                    "document_file_id": new_message.document_file_id,
                    "document_order": new_message.document_order,
                    "audio_file_id": new_message.audio_file_id,
                    "audio_order": new_message.audio_order,
                    "voice_file_id": new_message.voice_file_id,
                    "voice_order": new_message.voice_order,
                    "video_note_file_id": new_message.video_note_file_id,
                    "video_note_order": new_message.video_note_order,
                    "parse_mode": new_message.parse_mode,
                    "disable_web_page_preview": new_message.disable_web_page_preview,
                    "button_text": new_message.button_text,
                    "button_url": new_message.button_url,
                    "button_callback": new_message.button_callback,
                    "is_active": new_message.is_active,
                    "order_index": new_message.order_index,
                    "created_at": new_message.created_at.isoformat() if new_message.created_at else None,
                    "updated_at": new_message.updated_at.isoformat() if new_message.updated_at else None
                }
                
        except Exception as e:
            logger.error(f"Error creating welcome message: {e}")
            return None

    async def update_welcome_message(self, message_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Обновление приветственного сообщения"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем существующее сообщение
                result = await session.execute(
                    select(WelcomeMessage).where(WelcomeMessage.id == message_id)
                )
                message = result.scalar_one_or_none()
                
                if not message:
                    return None
                
                # Убрали автоматическую деактивацию других приветствий
                # Теперь можно активировать несколько приветствий одновременно
                
                # Обновляем поля
                for key, value in data.items():
                    if hasattr(message, key) and key != 'id':
                        setattr(message, key, value)
                
                message.updated_at = datetime.utcnow()
                
                await session.commit()
                await session.refresh(message)
                
                return {
                    "id": message.id,
                    "title": message.title,
                    "text": message.text,
                    "photo_file_id": message.photo_file_id,
                    "photo_order": message.photo_order,
                    "video_file_id": message.video_file_id,
                    "video_order": message.video_order,
                    "document_file_id": message.document_file_id,
                    "document_order": message.document_order,
                    "audio_file_id": message.audio_file_id,
                    "audio_order": message.audio_order,
                    "voice_file_id": message.voice_file_id,
                    "voice_order": message.voice_order,
                    "video_note_file_id": message.video_note_file_id,
                    "video_note_order": message.video_note_order,
                    "parse_mode": message.parse_mode,
                    "disable_web_page_preview": message.disable_web_page_preview,
                    "button_text": message.button_text,
                    "button_url": message.button_url,
                    "button_callback": message.button_callback,
                    "show_contact_button": message.show_contact_button,
                    "contact_button_text": message.contact_button_text,
                    "contact_type": message.contact_type,
                    "contact_info": message.contact_info,
                    "contact_request_name": message.contact_request_name,
                    "contact_request_phone": message.contact_request_phone,
                    "contact_request_message": message.contact_request_message,
                    "is_active": message.is_active,
                    "order_index": message.order_index,
                    "created_at": message.created_at.isoformat() if message.created_at else None,
                    "updated_at": message.updated_at.isoformat() if message.updated_at else None
                }
                
        except Exception as e:
            logger.error(f"Error updating welcome message {message_id}: {e}")
            return None

    async def delete_welcome_message(self, message_id: int) -> bool:
        """Удаление приветственного сообщения"""
        try:
            async with self.db_service.get_session() as session:
                result = await session.execute(
                    select(WelcomeMessage).where(WelcomeMessage.id == message_id)
                )
                message = result.scalar_one_or_none()
                
                if not message:
                    return False
                
                await session.delete(message)
                await session.commit()
                
                return True
                
        except Exception as e:
            logger.error(f"Error deleting welcome message {message_id}: {e}")
            return False

    async def activate_welcome_message(self, message_id: int) -> bool:
        """Активация приветственного сообщения (теперь можно активировать несколько одновременно)"""
        try:
            async with self.db_service.get_session() as session:
                # Активируем выбранное сообщение (не деактивируем остальные)
                await session.execute(
                    WelcomeMessage.__table__.update()
                    .where(WelcomeMessage.id == message_id)
                    .values(is_active=True)
                )
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error activating welcome message {message_id}: {e}")
            return False

    async def deactivate_welcome_message(self, message_id: int) -> bool:
        """Деактивация приветственного сообщения"""
        try:
            async with self.db_service.get_session() as session:
                await session.execute(
                    WelcomeMessage.__table__.update()
                    .where(WelcomeMessage.id == message_id)
                    .values(is_active=False)
                )
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error deactivating welcome message {message_id}: {e}")
            return False

    async def is_admin(self, telegram_id: int) -> bool:
        """Проверка, является ли пользователь администратором"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(Admin).where(Admin.telegram_id == telegram_id)
                result = await session.execute(stmt)
                admin = result.scalar_one_or_none()
                
                return admin is not None
                
        except Exception as e:
            logger.error(f"Error checking admin status for {telegram_id}: {e}")
            return False
    
    async def get_admin_by_telegram_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Получение информации об администраторе по Telegram ID"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(Admin).where(Admin.telegram_id == telegram_id)
                result = await session.execute(stmt)
                admin = result.scalar_one_or_none()
                
                if admin:
                    return {
                        "id": admin.id,
                        "telegram_id": admin.telegram_id,
                        "username": admin.username,
                        "first_name": admin.first_name,
                        "last_name": admin.last_name,
                        "role": "super_admin" if admin.is_super_admin else "admin",
                        "is_super_admin": admin.is_super_admin,
                        "is_active": admin.is_active,
                        "created_at": admin.created_at.isoformat() if admin.created_at else None,
                        "updated_at": admin.updated_at.isoformat() if admin.updated_at else None,
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting admin info for {telegram_id}: {e}")
            return None
    
    async def get_admin_by_id(self, admin_id: int) -> Optional[Dict[str, Any]]:
        """Получение информации об администраторе по ID"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(Admin).where(Admin.id == admin_id)
                result = await session.execute(stmt)
                admin = result.scalar_one_or_none()
                
                if admin:
                    return {
                        "id": admin.id,
                        "telegram_id": admin.telegram_id,
                        "username": admin.username,
                        "first_name": admin.first_name,
                        "last_name": admin.last_name,
                        "role": "super_admin" if admin.is_super_admin else "admin",
                        "is_super_admin": admin.is_super_admin,
                        "is_active": admin.is_active,
                        "created_at": admin.created_at.isoformat() if admin.created_at else None,
                        "updated_at": admin.updated_at.isoformat() if admin.updated_at else None,
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting admin info for {admin_id}: {e}")
            return None

    # Методы для работы с ожидающими File ID
    async def create_pending_file_id(self, telegram_id: int, media_type: str, session_id: Optional[str] = None) -> Optional[str]:
        """
        Создать ожидающий File ID для пользователя с уникальным session_id.
        
        Args:
            telegram_id: Telegram ID пользователя
            media_type: Тип медиафайла (voice, video_note, photo, video, document, audio)
            session_id: Уникальный идентификатор сессии для изоляции данных.
                       Если не указан, генерируется автоматически.
        
        Returns:
            str: session_id для отслеживания запроса, или None при ошибке
        """
        try:
            import time
            
            # Генерируем session_id если не указан
            if not session_id:
                session_id = f"{telegram_id}_{media_type}_{int(time.time() * 1000)}"
            
            async with self.db_service.get_session() as session:
                # Отменяем все предыдущие ожидающие запросы этого пользователя для этого типа
                # (только те, которые старше 5 минут, чтобы не мешать параллельным загрузкам)
                cutoff_time = datetime.utcnow() - timedelta(minutes=5)
                await session.execute(
                    PendingFileId.__table__.update()
                    .where(and_(
                        PendingFileId.telegram_id == telegram_id,
                        PendingFileId.media_type == media_type,
                        PendingFileId.is_pending == True,
                        PendingFileId.created_at < cutoff_time
                    ))
                    .values(is_pending=False, completed_at=datetime.utcnow())
                )
                
                # Создаем новый ожидающий запрос с session_id
                pending_file_id = PendingFileId(
                    telegram_id=telegram_id,
                    media_type=media_type,
                    session_id=session_id,
                    is_pending=True,
                    request_timestamp=datetime.utcnow()
                )
                session.add(pending_file_id)
                await session.commit()
                
                logger.info(f"Created pending {media_type} file ID for user {telegram_id} with session {session_id}")
                return session_id
                
        except Exception as e:
            logger.error(f"Error creating pending file ID: {e}")
            return None

    async def complete_pending_file_id(self, telegram_id: int, media_type: str, file_id: str, session_id: Optional[str] = None) -> bool:
        """
        Завершить ожидающий File ID.
        
        Args:
            telegram_id: Telegram ID пользователя
            media_type: Тип медиафайла
            file_id: Полученный File ID
            session_id: Уникальный идентификатор сессии для точного соответствия.
                       Если не указан, используется последний ожидающий запрос.
        
        Returns:
            bool: True если успешно, False в противном случае
        """
        try:
            async with self.db_service.get_session() as session:
                # Строим запрос с учетом session_id если он указан
                conditions = [
                    PendingFileId.telegram_id == telegram_id,
                    PendingFileId.media_type == media_type,
                    PendingFileId.is_pending == True
                ]
                
                if session_id:
                    conditions.append(PendingFileId.session_id == session_id)
                
                stmt = select(PendingFileId).where(and_(*conditions))
                
                # Если session_id не указан, берем самый последний по времени
                if not session_id:
                    stmt = stmt.order_by(PendingFileId.request_timestamp.desc())
                
                result = await session.execute(stmt)
                pending = result.scalar_one_or_none()
                
                if pending:
                    # Обновляем запись
                    pending.is_pending = False
                    pending.file_id = file_id
                    pending.completed_at = datetime.utcnow()
                    
                    await session.commit()
                    logger.info(f"Completed pending {media_type} file ID for user {telegram_id} (session: {pending.session_id}): {file_id}")
                    return True
                else:
                    logger.warning(f"No pending {media_type} file ID found for user {telegram_id} (session: {session_id})")
                    return False
                    
        except Exception as e:
            logger.error(f"Error completing pending file ID: {e}")
            return False

    async def get_pending_file_id(self, telegram_id: int, media_type: str, session_id: Optional[str] = None) -> Optional[str]:
        """
        Получить завершенный File ID для пользователя.
        
        Args:
            telegram_id: Telegram ID пользователя
            media_type: Тип медиафайла
            session_id: Уникальный идентификатор сессии для точного соответствия.
                       Если не указан, возвращается последний завершенный запрос.
        
        Returns:
            str: File ID или None если не найден
        """
        try:
            async with self.db_service.get_session() as session:
                # Строим запрос с учетом session_id если он указан
                conditions = [
                    PendingFileId.telegram_id == telegram_id,
                    PendingFileId.media_type == media_type,
                    PendingFileId.is_pending == False,
                    PendingFileId.file_id.isnot(None)
                ]
                
                if session_id:
                    conditions.append(PendingFileId.session_id == session_id)
                
                stmt = select(PendingFileId).where(and_(*conditions)).order_by(PendingFileId.completed_at.desc())
                
                result = await session.execute(stmt)
                pending = result.scalar_one_or_none()
                
                if pending:
                    # Удаляем запись после получения
                    file_id_result = pending.file_id
                    retrieved_session_id = pending.session_id
                    await session.delete(pending)
                    await session.commit()
                    
                    logger.info(f"Retrieved and removed {media_type} file ID for user {telegram_id} (session: {retrieved_session_id}): {file_id_result}")
                    return file_id_result
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting pending file ID: {e}")
            return None

    async def get_pending_file_id_by_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Получить информацию о запросе File ID по session_id.
        
        Args:
            session_id: Уникальный идентификатор сессии
        
        Returns:
            dict: Информация о запросе или None если не найден
        """
        try:
            async with self.db_service.get_session() as session:
                stmt = select(PendingFileId).where(PendingFileId.session_id == session_id)
                result = await session.execute(stmt)
                pending = result.scalar_one_or_none()
                
                if pending:
                    return {
                        "id": pending.id,
                        "telegram_id": pending.telegram_id,
                        "media_type": pending.media_type,
                        "session_id": pending.session_id,
                        "is_pending": pending.is_pending,
                        "file_id": pending.file_id,
                        "created_at": pending.created_at.isoformat() if pending.created_at else None,
                        "completed_at": pending.completed_at.isoformat() if pending.completed_at else None,
                        "request_timestamp": pending.request_timestamp.isoformat() if pending.request_timestamp else None
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting pending file ID by session: {e}")
            return None

    async def cleanup_old_pending_requests(self, hours: int = 1) -> int:
        """Очистить старые ожидающие запросы"""
        try:
            async with self.db_service.get_session() as session:
                cutoff_time = datetime.utcnow() - timedelta(hours=hours)
                
                # Удаляем старые ожидающие запросы
                stmt = delete(PendingFileId).where(and_(
                    PendingFileId.created_at < cutoff_time,
                    PendingFileId.is_pending == True
                ))
                
                result = await session.execute(stmt)
                await session.commit()
                
                deleted_count = result.rowcount
                if deleted_count > 0:
                    logger.info(f"Cleaned up {deleted_count} old pending file ID requests")
                
                return deleted_count
                
        except Exception as e:
            logger.error(f"Error cleaning up old pending requests: {e}")
            return 0
    
    # ========================== Custom Tags ==========================
    
    async def get_all_tags(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """Получить все пользовательские теги"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(CustomTag).order_by(CustomTag.order_index)
                
                if not include_inactive:
                    stmt = stmt.where(CustomTag.is_active == True)
                
                result = await session.execute(stmt)
                tags = result.scalars().all()
                
                return [{
                    "id": tag.id,
                    "tag_name": tag.tag_name,
                    "tag_value": tag.tag_value,
                    "display_name": tag.display_name,
                    "description": tag.description,
                    "parse_mode": tag.parse_mode,
                    "is_active": tag.is_active,
                    "order_index": tag.order_index,
                    "created_at": tag.created_at.isoformat() if tag.created_at else None,
                    "updated_at": tag.updated_at.isoformat() if tag.updated_at else None
                } for tag in tags]
                
        except Exception as e:
            logger.error(f"Error getting tags: {e}")
            return []
    
    async def get_tag(self, tag_id: int) -> Optional[Dict[str, Any]]:
        """Получить тег по ID"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(CustomTag).where(CustomTag.id == tag_id)
                result = await session.execute(stmt)
                tag = result.scalar_one_or_none()
                
                if tag:
                    return {
                        "id": tag.id,
                        "tag_name": tag.tag_name,
                        "tag_value": tag.tag_value,
                        "display_name": tag.display_name,
                        "description": tag.description,
                        "parse_mode": tag.parse_mode,
                        "is_active": tag.is_active,
                        "order_index": tag.order_index,
                        "created_at": tag.created_at.isoformat() if tag.created_at else None,
                        "updated_at": tag.updated_at.isoformat() if tag.updated_at else None
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting tag {tag_id}: {e}")
            return None
    
    async def create_tag(
        self,
        tag_name: str,
        tag_value: str,
        display_name: str,
        description: Optional[str] = None,
        parse_mode: Optional[str] = "HTML",
        is_active: bool = True,
        order_index: int = 0
    ) -> Dict[str, Any]:
        """Создать новый тег"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем уникальность tag_name
                existing_stmt = select(CustomTag).where(CustomTag.tag_name == tag_name)
                existing_result = await session.execute(existing_stmt)
                existing_tag = existing_result.scalar_one_or_none()
                
                if existing_tag:
                    raise ValueError(f"Tag with name '{tag_name}' already exists")
                
                tag = CustomTag(
                    tag_name=tag_name,
                    tag_value=tag_value,
                    display_name=display_name,
                    description=description,
                    parse_mode=parse_mode or "HTML",
                    is_active=is_active,
                    order_index=order_index
                )
                
                session.add(tag)
                await session.commit()
                await session.refresh(tag)
                
                logger.info(f"Created tag: {tag_name}")
                
                return {
                    "id": tag.id,
                    "tag_name": tag.tag_name,
                    "tag_value": tag.tag_value,
                    "display_name": tag.display_name,
                    "description": tag.description,
                    "parse_mode": tag.parse_mode,
                    "is_active": tag.is_active,
                    "order_index": tag.order_index,
                    "created_at": tag.created_at.isoformat() if tag.created_at else None,
                    "updated_at": tag.updated_at.isoformat() if tag.updated_at else None
                }
                
        except Exception as e:
            logger.error(f"Error creating tag: {e}")
            raise
    
    async def update_tag(
        self,
        tag_id: int,
        tag_name: Optional[str] = None,
        tag_value: Optional[str] = None,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        parse_mode: Optional[str] = None,
        is_active: Optional[bool] = None,
        order_index: Optional[int] = None
    ) -> Dict[str, Any]:
        """Обновить тег"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(CustomTag).where(CustomTag.id == tag_id)
                result = await session.execute(stmt)
                tag = result.scalar_one_or_none()
                
                if not tag:
                    raise ValueError(f"Tag {tag_id} not found")
                
                # Проверяем уникальность tag_name, если он изменяется
                if tag_name and tag_name != tag.tag_name:
                    existing_stmt = select(CustomTag).where(CustomTag.tag_name == tag_name)
                    existing_result = await session.execute(existing_stmt)
                    existing_tag = existing_result.scalar_one_or_none()
                    
                    if existing_tag:
                        raise ValueError(f"Tag with name '{tag_name}' already exists")
                    
                    tag.tag_name = tag_name
                
                if tag_value is not None:
                    tag.tag_value = tag_value
                
                if display_name is not None:
                    tag.display_name = display_name
                
                if description is not None:
                    tag.description = description
                
                if parse_mode is not None:
                    tag.parse_mode = parse_mode
                
                if is_active is not None:
                    tag.is_active = is_active
                
                if order_index is not None:
                    tag.order_index = order_index
                
                tag.updated_at = datetime.utcnow()
                
                await session.commit()
                await session.refresh(tag)
                
                logger.info(f"Updated tag: {tag.tag_name}")
                
                return {
                    "id": tag.id,
                    "tag_name": tag.tag_name,
                    "tag_value": tag.tag_value,
                    "display_name": tag.display_name,
                    "description": tag.description,
                    "parse_mode": tag.parse_mode,
                    "is_active": tag.is_active,
                    "order_index": tag.order_index,
                    "created_at": tag.created_at.isoformat() if tag.created_at else None,
                    "updated_at": tag.updated_at.isoformat() if tag.updated_at else None
                }
                
        except Exception as e:
            logger.error(f"Error updating tag {tag_id}: {e}")
            raise
    
    async def delete_tag(self, tag_id: int) -> bool:
        """Удалить тег"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(CustomTag).where(CustomTag.id == tag_id)
                result = await session.execute(stmt)
                tag = result.scalar_one_or_none()
                
                if not tag:
                    raise ValueError(f"Tag {tag_id} not found")
                
                await session.delete(tag)
                await session.commit()
                
                logger.info(f"Deleted tag: {tag.tag_name}")
                
                return True
                
        except Exception as e:
            logger.error(f"Error deleting tag {tag_id}: {e}")
            raise
    
    async def get_tag_by_name(self, tag_name: str) -> Optional[Dict[str, Any]]:
        """Получить тег по имени"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(CustomTag).where(CustomTag.tag_name == tag_name)
                result = await session.execute(stmt)
                tag = result.scalar_one_or_none()
                
                if tag:
                    return {
                        "id": tag.id,
                        "tag_name": tag.tag_name,
                        "tag_value": tag.tag_value,
                        "display_name": tag.display_name,
                        "description": tag.description,
                        "parse_mode": tag.parse_mode,
                        "is_active": tag.is_active,
                        "order_index": tag.order_index,
                        "created_at": tag.created_at.isoformat() if tag.created_at else None,
                        "updated_at": tag.updated_at.isoformat() if tag.updated_at else None
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting tag by name '{tag_name}': {e}")
            return None
    
    # ==================== Migration Methods ====================
    
    async def get_migration_status(self) -> Dict[str, Any]:
        """Получить статус миграций"""
        try:
            if not self.migration_service:
                return {
                    "applied_count": 0,
                    "pending_count": 0,
                    "pending_migrations": [],
                    "applied_migrations": [],
                    "error": "Migration service not initialized"
                }
            
            return await self.migration_service.get_migration_status()
        except Exception as e:
            logger.error(f"Error getting migration status: {e}")
            return {
                "applied_count": 0,
                "pending_count": 0,
                "pending_migrations": [],
                "applied_migrations": [],
                "error": str(e)
            }
    
    async def apply_all_migrations(self, applied_by: Optional[str] = None) -> List[Dict[str, Any]]:
        """Применить все ожидающие миграции"""
        try:
            if not self.migration_service:
                return [{
                    "success": False,
                    "error": "Migration service not initialized"
                }]
            
            return await self.migration_service.apply_all_pending_migrations(applied_by)
        except Exception as e:
            logger.error(f"Error applying migrations: {e}")
            return [{
                "success": False,
                "error": str(e)
            }]
    
    # ==================== Campaigns (Рассылки) ====================
    
    async def get_campaigns(self) -> List[Dict[str, Any]]:
        """Получение списка всех рассылок"""
        try:
            from ..database.models import Campaign
            async with self.db_service.get_session() as session:
                stmt = select(Campaign).order_by(desc(Campaign.created_at))
                result = await session.execute(stmt)
                campaigns = result.scalars().all()
                
                campaigns_data = []
                for campaign in campaigns:
                    campaigns_data.append({
                        "id": campaign.id,
                        "title": campaign.title,
                        "message": campaign.message,
                        "target_type": campaign.target_type,
                        "parse_mode": campaign.parse_mode,
                        "status": campaign.status,
                        "sent_count": campaign.sent_count,
                        "failed_count": campaign.failed_count,
                        "total_users": campaign.total_users,
                        "scheduled_at": campaign.scheduled_at.isoformat() if campaign.scheduled_at else None,
                        "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
                        "is_active": campaign.is_active,
                        "created_at": campaign.created_at.isoformat(),
                        "updated_at": campaign.updated_at.isoformat(),
                        "created_by": campaign.created_by
                    })
                
                return campaigns_data
        except Exception as e:
            logger.error(f"Error getting campaigns: {e}", exc_info=True)
            return []
    
    async def create_campaign(
        self,
        title: str,
        message: str,
        target_type: str = 'favorites',
        parse_mode: str = 'HTML',
        scheduled_at: Optional[datetime] = None,
        created_by: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Создание новой рассылки"""
        try:
            from ..database.models import Campaign
            async with self.db_service.get_session() as session:
                campaign = Campaign(
                    title=title,
                    message=message,
                    target_type=target_type,
                    parse_mode=parse_mode,
                    scheduled_at=scheduled_at,
                    created_by=created_by,
                    status='draft',
                    is_active=True
                )
                session.add(campaign)
                await session.commit()
                await session.refresh(campaign)
                
                return {
                    "id": campaign.id,
                    "title": campaign.title,
                    "message": campaign.message,
                    "target_type": campaign.target_type,
                    "parse_mode": campaign.parse_mode,
                    "status": campaign.status,
                    "sent_count": campaign.sent_count,
                    "failed_count": campaign.failed_count,
                    "total_users": campaign.total_users,
                    "scheduled_at": campaign.scheduled_at.isoformat() if campaign.scheduled_at else None,
                    "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
                    "is_active": campaign.is_active,
                    "created_at": campaign.created_at.isoformat(),
                    "updated_at": campaign.updated_at.isoformat(),
                    "created_by": campaign.created_by
                }
        except Exception as e:
            logger.error(f"Error creating campaign: {e}", exc_info=True)
            return None
    
    async def update_campaign(
        self,
        campaign_id: int,
        title: Optional[str] = None,
        message: Optional[str] = None,
        target_type: Optional[str] = None,
        parse_mode: Optional[str] = None,
        scheduled_at: Optional[datetime] = None,
        is_active: Optional[bool] = None,
        status: Optional[str] = None,
        sent_count: Optional[int] = None,
        failed_count: Optional[int] = None,
        total_users: Optional[int] = None,
        sent_at: Optional[datetime] = None
    ) -> Optional[Dict[str, Any]]:
        """Обновление рассылки"""
        try:
            from ..database.models import Campaign
            async with self.db_service.get_session() as session:
                stmt = select(Campaign).where(Campaign.id == campaign_id)
                result = await session.execute(stmt)
                campaign = result.scalar_one_or_none()
                
                if not campaign:
                    return None
                
                if title is not None:
                    campaign.title = title
                if message is not None:
                    campaign.message = message
                if target_type is not None:
                    campaign.target_type = target_type
                if parse_mode is not None:
                    campaign.parse_mode = parse_mode
                if scheduled_at is not None:
                    campaign.scheduled_at = scheduled_at
                if is_active is not None:
                    campaign.is_active = is_active
                if status is not None:
                    campaign.status = status
                if sent_count is not None:
                    campaign.sent_count = sent_count
                if failed_count is not None:
                    campaign.failed_count = failed_count
                if total_users is not None:
                    campaign.total_users = total_users
                if sent_at is not None:
                    campaign.sent_at = sent_at
                
                await session.commit()
                await session.refresh(campaign)
                
                return {
                    "id": campaign.id,
                    "title": campaign.title,
                    "message": campaign.message,
                    "target_type": campaign.target_type,
                    "parse_mode": campaign.parse_mode,
                    "status": campaign.status,
                    "sent_count": campaign.sent_count,
                    "failed_count": campaign.failed_count,
                    "total_users": campaign.total_users,
                    "scheduled_at": campaign.scheduled_at.isoformat() if campaign.scheduled_at else None,
                    "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
                    "is_active": campaign.is_active,
                    "created_at": campaign.created_at.isoformat(),
                    "updated_at": campaign.updated_at.isoformat(),
                    "created_by": campaign.created_by
                }
        except Exception as e:
            logger.error(f"Error updating campaign: {e}", exc_info=True)
            return None
    
    async def delete_campaign(self, campaign_id: int) -> bool:
        """Удаление рассылки"""
        try:
            from ..database.models import Campaign
            async with self.db_service.get_session() as session:
                stmt = select(Campaign).where(Campaign.id == campaign_id)
                result = await session.execute(stmt)
                campaign = result.scalar_one_or_none()
                
                if not campaign:
                    return False
                
                await session.delete(campaign)
                await session.commit()
                return True
        except Exception as e:
            logger.error(f"Error deleting campaign: {e}", exc_info=True)
            return False
    
    async def apply_single_migration(
        self, 
        migration_version: str, 
        applied_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """Применить конкретную миграцию"""
        try:
            if not self.migration_service:
                return {
                    "success": False,
                    "error": "Migration service not initialized"
                }
            
            # Получаем список доступных миграций
            available = await self.migration_service.get_available_migrations()
            migration = next(
                (m for m in available if m["version"] == migration_version),
                None
            )
            
            if not migration:
                return {
                    "success": False,
                    "error": f"Migration {migration_version} not found"
                }
            
            return await self.migration_service.apply_migration(migration, applied_by)
        except Exception as e:
            logger.error(f"Error applying migration {migration_version}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    # ==================== BotInstance Methods ====================
    
    async def get_all_bots(self) -> List[Dict[str, Any]]:
        """Получение списка всех ботов"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(BotInstance).order_by(desc(BotInstance.is_active), BotInstance.created_at)
                result = await session.execute(stmt)
                bots = result.scalars().all()
                
                return [{
                    "id": bot.id,
                    "bot_token": bot.bot_token,
                    "bot_name": bot.bot_name,
                    "bot_username": bot.bot_username,
                    "is_active": bot.is_active,
                    "created_at": bot.created_at.isoformat(),
                    "updated_at": bot.updated_at.isoformat()
                } for bot in bots]
        except Exception as e:
            logger.error(f"Error getting all bots: {e}", exc_info=True)
            return []
    
    async def get_bot_by_id(self, bot_id: int) -> Optional[Dict[str, Any]]:
        """Получение бота по ID"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(BotInstance).where(BotInstance.id == bot_id)
                result = await session.execute(stmt)
                bot = result.scalar_one_or_none()
                
                if not bot:
                    return None
                
                return {
                    "id": bot.id,
                    "bot_token": bot.bot_token,
                    "bot_name": bot.bot_name,
                    "bot_username": bot.bot_username,
                    "is_active": bot.is_active,
                    "created_at": bot.created_at.isoformat(),
                    "updated_at": bot.updated_at.isoformat()
                }
        except Exception as e:
            logger.error(f"Error getting bot {bot_id}: {e}", exc_info=True)
            return None
    
    async def get_active_bot(self) -> Optional[Dict[str, Any]]:
        """Получение активного бота"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(BotInstance).where(BotInstance.is_active == True)
                result = await session.execute(stmt)
                bot = result.scalar_one_or_none()
                
                if not bot:
                    return None
                
                return {
                    "id": bot.id,
                    "bot_token": bot.bot_token,
                    "bot_name": bot.bot_name,
                    "bot_username": bot.bot_username,
                    "is_active": bot.is_active,
                    "created_at": bot.created_at.isoformat(),
                    "updated_at": bot.updated_at.isoformat()
                }
        except Exception as e:
            logger.error(f"Error getting active bot: {e}", exc_info=True)
            return None
    
    async def create_bot(self, bot_token: str, bot_name: str, bot_username: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Создание нового бота"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, существует ли уже бот с таким токеном
                stmt = select(BotInstance).where(BotInstance.bot_token == bot_token)
                result = await session.execute(stmt)
                existing_bot = result.scalar_one_or_none()
                
                if existing_bot:
                    logger.warning(f"Bot with token already exists: {bot_token[:10]}...")
                    return None
                
                # Создаём нового бота
                new_bot = BotInstance(
                    bot_token=bot_token,
                    bot_name=bot_name,
                    bot_username=bot_username,
                    is_active=False
                )
                
                session.add(new_bot)
                await session.commit()
                await session.refresh(new_bot)
                
                logger.info(f"Bot created: {bot_name}")
                
                return {
                    "id": new_bot.id,
                    "bot_token": new_bot.bot_token,
                    "bot_name": new_bot.bot_name,
                    "bot_username": new_bot.bot_username,
                    "is_active": new_bot.is_active,
                    "created_at": new_bot.created_at.isoformat(),
                    "updated_at": new_bot.updated_at.isoformat()
                }
        except Exception as e:
            logger.error(f"Error creating bot: {e}", exc_info=True)
            return None
    
    async def update_bot(self, bot_id: int, bot_name: Optional[str] = None, bot_username: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Обновление бота"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(BotInstance).where(BotInstance.id == bot_id)
                result = await session.execute(stmt)
                bot = result.scalar_one_or_none()
                
                if not bot:
                    return None
                
                if bot_name is not None:
                    bot.bot_name = bot_name
                if bot_username is not None:
                    bot.bot_username = bot_username
                
                bot.updated_at = datetime.utcnow()
                
                await session.commit()
                await session.refresh(bot)
                
                logger.info(f"Bot updated: {bot.bot_name}")
                
                return {
                    "id": bot.id,
                    "bot_token": bot.bot_token,
                    "bot_name": bot.bot_name,
                    "bot_username": bot.bot_username,
                    "is_active": bot.is_active,
                    "created_at": bot.created_at.isoformat(),
                    "updated_at": bot.updated_at.isoformat()
                }
        except Exception as e:
            logger.error(f"Error updating bot {bot_id}: {e}", exc_info=True)
            return None
    
    async def activate_bot(self, bot_id: int) -> bool:
        """Активация бота (деактивирует всех остальных)"""
        try:
            async with self.db_service.get_session() as session:
                # Деактивируем все боты
                deactivate_stmt = (
                    BotInstance.__table__.update()
                    .values(is_active=False, updated_at=datetime.utcnow())
                )
                await session.execute(deactivate_stmt)
                
                # Активируем выбранного бота
                activate_stmt = (
                    BotInstance.__table__.update()
                    .where(BotInstance.id == bot_id)
                    .values(is_active=True, updated_at=datetime.utcnow())
                )
                result = await session.execute(activate_stmt)
                
                await session.commit()
                
                if result.rowcount > 0:
                    logger.info(f"Bot {bot_id} activated successfully")
                    return True
                else:
                    logger.warning(f"Bot {bot_id} not found for activation")
                    return False
        except Exception as e:
            logger.error(f"Error activating bot {bot_id}: {e}", exc_info=True)
            return False
    
    async def delete_bot(self, bot_id: int) -> bool:
        """Удаление бота"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(BotInstance).where(BotInstance.id == bot_id)
                result = await session.execute(stmt)
                bot = result.scalar_one_or_none()
                
                if not bot:
                    return False
                
                # Проверяем, не является ли бот активным
                if bot.is_active:
                    logger.warning(f"Cannot delete active bot {bot_id}")
                    return False
                
                await session.delete(bot)
                await session.commit()
                
                logger.info(f"Bot {bot_id} deleted successfully")
                return True
        except Exception as e:
            logger.error(f"Error deleting bot {bot_id}: {e}", exc_info=True)
            return False
    
    async def clear_all_database(
        self, 
        keep_super_admin: bool = True,
        keep_admins: bool = True,
        keep_editors: bool = True
    ) -> dict:
        """
        Полная очистка базы данных с сохранением выбранных ролей
        
        Args:
            keep_super_admin: Сохранить супер-админа после очистки
            keep_admins: Сохранить администраторов (работает только если keep_super_admin=True)
            keep_editors: Сохранить редакторов (работает только если keep_super_admin=True)
        
        Returns:
            dict: Результат очистки с количеством удалённых записей
        """
        try:
            async with self.db_service.get_session() as session:
                from ..database.models import (
                    User, Admin, Section, Category, Content, 
                    WelcomeMessage, Favorite, UserAnalytics, ContentAnalytics,
                    CustomTag, BotInstance, Campaign, PendingFileId,
                    NotificationPreferences, BotSettings, SchemaMigration
                )
                from sqlalchemy import text
                
                # Если супер-админ удаляется, то удаляем всех админов и редакторов
                if not keep_super_admin:
                    keep_admins = False
                    keep_editors = False
                
                logger.info(f"Очистка БД: keep_super_admin={keep_super_admin}, keep_admins={keep_admins}, keep_editors={keep_editors}")
                
                result = {
                    "success": True,
                    "deleted": {},
                    "kept_super_admin": None,
                    "kept_admins": [],
                    "kept_editors": []
                }
                
                # Сохраняем супер-админа перед очисткой
                super_admin_data = None
                if keep_super_admin:
                    stmt = select(Admin).where(Admin.is_super_admin == True)
                    admin_result = await session.execute(stmt)
                    super_admin = admin_result.scalar_one_or_none()
                    
                    if super_admin:
                        super_admin_data = {
                            "telegram_id": super_admin.telegram_id,
                            "username": super_admin.username,
                            "first_name": super_admin.first_name,
                            "last_name": super_admin.last_name,
                            "is_bot": super_admin.is_bot,
                            "role": super_admin.role,
                            "language_code": super_admin.language_code,
                            "is_premium": super_admin.is_premium,
                        }
                        result["kept_super_admin"] = super_admin_data
                
                # Сохраняем администраторов перед очисткой
                admins_data = []
                if keep_admins:
                    stmt = select(Admin).where(
                        (Admin.is_super_admin == False) & 
                        (Admin.role == "admin")
                    )
                    admins_result = await session.execute(stmt)
                    admins = admins_result.scalars().all()
                    
                    for admin in admins:
                        admins_data.append({
                            "telegram_id": admin.telegram_id,
                            "username": admin.username,
                            "first_name": admin.first_name,
                            "last_name": admin.last_name,
                            "is_bot": admin.is_bot,
                            "role": admin.role,
                            "language_code": admin.language_code,
                            "is_premium": admin.is_premium,
                        })
                    result["kept_admins"] = admins_data
                
                # Сохраняем редакторов перед очисткой
                editors_data = []
                if keep_editors:
                    stmt = select(Admin).where(Admin.role == "editor")
                    editors_result = await session.execute(stmt)
                    editors = editors_result.scalars().all()
                    
                    for editor in editors:
                        editors_data.append({
                            "telegram_id": editor.telegram_id,
                            "username": editor.username,
                            "first_name": editor.first_name,
                            "last_name": editor.last_name,
                            "is_bot": editor.is_bot,
                            "role": editor.role,
                            "language_code": editor.language_code,
                            "is_premium": editor.is_premium,
                        })
                    result["kept_editors"] = editors_data
                
                # Очищаем все таблицы
                tables = [
                    (UserAnalytics, "user_analytics"),
                    (ContentAnalytics, "content_analytics"),
                    (PendingFileId, "pending_file_ids"),
                    (Campaign, "campaigns"),
                    (NotificationPreferences, "notification_preferences"),
                    (Favorite, "favorites"),
                    (CustomTag, "custom_tags"),
                    (WelcomeMessage, "welcome_messages"),
                    (Content, "contents"),
                    (Category, "categories"),
                    (Section, "sections"),
                    (User, "users"),
                    (BotInstance, "bot_instances"),
                    (Admin, "admins"),
                ]
                
                for model, table_name in tables:
                    try:
                        count_stmt = select(func.count(model.id))
                        count_result = await session.execute(count_stmt)
                        count = count_result.scalar()
                        
                        # Удаляем все записи
                        delete_stmt = text(f"DELETE FROM {table_name}")
                        await session.execute(delete_stmt)
                        
                        result["deleted"][table_name] = count
                        logger.info(f"Deleted {count} records from {table_name}")
                        
                    except Exception as e:
                        logger.error(f"Error clearing table {table_name}: {e}")
                        result["deleted"][table_name] = f"Error: {str(e)}"
                
                # Восстанавливаем супер-админа
                if keep_super_admin and super_admin_data:
                    new_super_admin = Admin(
                        telegram_id=super_admin_data["telegram_id"],
                        username=super_admin_data.get("username"),
                        first_name=super_admin_data["first_name"],
                        last_name=super_admin_data.get("last_name"),
                        is_bot=super_admin_data.get("is_bot", False),
                        is_super_admin=True,
                        role="super_admin",
                        language_code=super_admin_data.get("language_code"),
                        is_premium=super_admin_data.get("is_premium", False),
                    )
                    session.add(new_super_admin)
                
                # Восстанавливаем администраторов
                if keep_admins and admins_data:
                    for admin_data in admins_data:
                        new_admin = Admin(
                            telegram_id=admin_data["telegram_id"],
                            username=admin_data.get("username"),
                            first_name=admin_data["first_name"],
                            last_name=admin_data.get("last_name"),
                            is_bot=admin_data.get("is_bot", False),
                            is_super_admin=False,
                            role="admin",
                            language_code=admin_data.get("language_code"),
                            is_premium=admin_data.get("is_premium", False),
                        )
                        session.add(new_admin)
                
                # Восстанавливаем редакторов
                if keep_editors and editors_data:
                    for editor_data in editors_data:
                        new_editor = Admin(
                            telegram_id=editor_data["telegram_id"],
                            username=editor_data.get("username"),
                            first_name=editor_data["first_name"],
                            last_name=editor_data.get("last_name"),
                            is_bot=editor_data.get("is_bot", False),
                            is_super_admin=False,
                            role="editor",
                            language_code=editor_data.get("language_code"),
                            is_premium=editor_data.get("is_premium", False),
                        )
                        session.add(new_editor)
                
                await session.commit()
                
                logger.info("Database cleared successfully")
                return result
                
        except Exception as e:
            logger.error(f"Error clearing database: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def export_structure(self, include_media: bool = False) -> Dict[str, Any]:
        """
        Экспорт структуры бота для сохранения/импорта
        
        Args:
            include_media: Скачивать ли медиа-файлы (полный экспорт)
        
        Returns:
            dict: Структура данных для экспорта
        """
        try:
            async with self.db_service.get_session() as session:
                # Получаем все разделы
                sections_result = await session.execute(
                    select(Section).order_by(Section.order_index.asc())
                )
                sections = sections_result.scalars().all()
                sections_data = []
                for section in sections:
                    sections_data.append({
                        "id": section.id,
                        "title": section.title,
                        "description": section.description,
                        "order_index": section.order_index,
                        "is_active": section.is_active,
                        "created_at": section.created_at.isoformat() if section.created_at else None,
                        "updated_at": section.updated_at.isoformat() if section.updated_at else None,
                    })
                
                # Получаем все категории
                categories_result = await session.execute(
                    select(Category).order_by(Category.order_index.asc())
                )
                categories = categories_result.scalars().all()
                categories_data = []
                for category in categories:
                    categories_data.append({
                        "id": category.id,
                        "section_id": category.section_id,
                        "parent_id": category.parent_id,
                        "title": category.title,
                        "description": category.description,
                        "order_index": category.order_index,
                        "is_active": category.is_active,
                        "created_at": category.created_at.isoformat() if category.created_at else None,
                        "updated_at": category.updated_at.isoformat() if category.updated_at else None,
                    })
                
                # Получаем весь контент
                contents_result = await session.execute(
                    select(Content).order_by(Content.order_index.asc())
                )
                contents = contents_result.scalars().all()
                contents_data = []
                for content in contents:
                    contents_data.append({
                        "id": content.id,
                        "section_id": content.section_id,
                        "category_id": content.category_id,
                        "title": content.title,
                        "text": content.text,
                        "photo_file_id": content.photo_file_id,
                        "video_file_id": content.video_file_id,
                        "document_file_id": content.document_file_id,
                        "audio_file_id": content.audio_file_id,
                        "voice_file_id": content.voice_file_id,
                        "video_note_file_id": content.video_note_file_id,
                        "order_index": content.order_index,
                        "is_active": content.is_active,
                        "is_orphaned": content.is_orphaned,
                        "is_media_only": content.is_media_only,
                        "parse_mode": content.parse_mode,
                        "contact_button_text": content.contact_button_text,
                        "contact_request_name": content.contact_request_name,
                        "contact_request_phone": content.contact_request_phone,
                        "contact_request_email": content.contact_request_email,
                        "contact_request_address": content.contact_request_address,
                        "created_at": content.created_at.isoformat() if content.created_at else None,
                        "updated_at": content.updated_at.isoformat() if content.updated_at else None,
                    })
                
                # Получаем приветственные сообщения
                welcome_result = await session.execute(select(WelcomeMessage))
                welcome_messages = welcome_result.scalars().all()
                welcome_data = []
                for welcome in welcome_messages:
                    welcome_data.append({
                        "id": welcome.id,
                        "title": getattr(welcome, 'title', ''),
                        "text": welcome.text,
                        "photo_file_id": welcome.photo_file_id,
                        "video_file_id": welcome.video_file_id,
                        "document_file_id": welcome.document_file_id,
                        "audio_file_id": getattr(welcome, 'audio_file_id', None),
                        "voice_file_id": getattr(welcome, 'voice_file_id', None),
                        "video_note_file_id": getattr(welcome, 'video_note_file_id', None),
                        "parse_mode": welcome.parse_mode,
                        "contact_button_text": welcome.contact_button_text,
                        "contact_request_name": welcome.contact_request_name,
                        "contact_request_phone": welcome.contact_request_phone,
                        "contact_request_message": getattr(welcome, 'contact_request_message', True),
                        "is_active": getattr(welcome, 'is_active', False),
                        "order_index": getattr(welcome, 'order_index', 0),
                        "created_at": welcome.created_at.isoformat() if welcome.created_at else None,
                        "updated_at": welcome.updated_at.isoformat() if welcome.updated_at else None,
                    })
                
                # Получаем кастомные теги
                tags_result = await session.execute(select(CustomTag))
                tags = tags_result.scalars().all()
                tags_data = []
                for tag in tags:
                    tags_data.append({
                        "id": tag.id,
                        "tag_name": tag.tag_name,
                        "tag_value": tag.tag_value,
                        "display_name": tag.display_name,
                        "description": tag.description,
                        "parse_mode": tag.parse_mode,
                        "is_active": tag.is_active,
                        "order_index": tag.order_index,
                        "created_at": tag.created_at.isoformat() if tag.created_at else None,
                        "updated_at": tag.updated_at.isoformat() if tag.updated_at else None,
                    })
                
                # Получаем настройки бота (без токенов)
                settings_result = await session.execute(select(BotSettings))
                settings = settings_result.scalars().all()
                settings_data = {}
                for setting in settings:
                    # Не экспортируем токены и чувствительные данные
                    if setting.key not in ["bot_token"]:
                        settings_data[setting.key] = setting.value
                
                return {
                    "version": "1.0",
                    "export_type": "full" if include_media else "quick",
                    "exported_at": datetime.utcnow().isoformat(),
                    "sections": sections_data,
                    "categories": categories_data,
                    "contents": contents_data,
                    "welcome_messages": welcome_data,
                    "custom_tags": tags_data,
                    "bot_settings": settings_data,
                    "metadata": {
                        "sections_count": len(sections_data),
                        "categories_count": len(categories_data),
                        "contents_count": len(contents_data),
                        "welcome_messages_count": len(welcome_data),
                        "custom_tags_count": len(tags_data),
                    }
                }
                
        except Exception as e:
            logger.error(f"Error exporting structure: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def import_structure(self, structure_data: Dict[str, Any], replace_existing: bool = False) -> Dict[str, Any]:
        """
        Импорт структуры бота
        
        Args:
            structure_data: Данные структуры для импорта
            replace_existing: Заменить существующие данные
        
        Returns:
            dict: Результат импорта
        """
        try:
            async with self.db_service.get_session() as session:
                result = {
                    "success": True,
                    "imported": {},
                    "errors": []
                }
                
                # Если полная замена - очищаем существующие данные
                if replace_existing:
                    await session.execute(delete(Content))
                    await session.execute(delete(Category))
                    await session.execute(delete(Section))
                    await session.execute(delete(WelcomeMessage))
                    await session.execute(delete(CustomTag))
                    logger.info("Cleared existing structure for import")
                
                # Импортируем разделы
                sections_map = {}  # Старый ID -> Новый ID
                sections_data = structure_data.get("sections", [])
                for section_data in sections_data:
                    try:
                        old_id = section_data.get("id")
                        new_section = Section(
                            title=section_data.get("title"),
                            description=section_data.get("description"),
                            order_index=section_data.get("order_index", 0),
                            is_active=section_data.get("is_active", True),
                        )
                        session.add(new_section)
                        await session.flush()  # Получаем новый ID
                        sections_map[old_id] = new_section.id
                        result["imported"].setdefault("sections", []).append(new_section.id)
                    except Exception as e:
                        logger.error(f"Error importing section {section_data.get('id')}: {e}")
                        result["errors"].append(f"Section {section_data.get('id')}: {str(e)}")
                
                # Импортируем категории
                categories_map = {}  # Старый ID -> Новый ID
                categories_data = structure_data.get("categories", [])
                for category_data in categories_data:
                    try:
                        old_id = category_data.get("id")
                        new_section_id = sections_map.get(category_data.get("section_id"))
                        new_parent_id = categories_map.get(category_data.get("parent_id")) if category_data.get("parent_id") else None
                        
                        new_category = Category(
                            section_id=new_section_id,
                            parent_id=new_parent_id,
                            title=category_data.get("title"),
                            description=category_data.get("description"),
                            order_index=category_data.get("order_index", 0),
                            is_active=category_data.get("is_active", True),
                        )
                        session.add(new_category)
                        await session.flush()
                        categories_map[old_id] = new_category.id
                        result["imported"].setdefault("categories", []).append(new_category.id)
                    except Exception as e:
                        logger.error(f"Error importing category {category_data.get('id')}: {e}")
                        result["errors"].append(f"Category {category_data.get('id')}: {str(e)}")
                
                # Импортируем контент
                contents_data = structure_data.get("contents", [])
                for content_data in contents_data:
                    try:
                        new_section_id = sections_map.get(content_data.get("section_id")) if content_data.get("section_id") else None
                        new_category_id = categories_map.get(content_data.get("category_id")) if content_data.get("category_id") else None
                        
                        new_content = Content(
                            section_id=new_section_id,
                            category_id=new_category_id,
                            title=content_data.get("title"),
                            text=content_data.get("text"),
                            photo_file_id=content_data.get("photo_file_id"),
                            video_file_id=content_data.get("video_file_id"),
                            document_file_id=content_data.get("document_file_id"),
                            audio_file_id=content_data.get("audio_file_id"),
                            voice_file_id=content_data.get("voice_file_id"),
                            video_note_file_id=content_data.get("video_note_file_id"),
                            order_index=content_data.get("order_index", 0),
                            is_active=content_data.get("is_active", True),
                            is_orphaned=content_data.get("is_orphaned", False),
                            is_media_only=content_data.get("is_media_only", False),
                            parse_mode=content_data.get("parse_mode"),
                            contact_button_text=content_data.get("contact_button_text"),
                            contact_request_name=content_data.get("contact_request_name"),
                            contact_request_phone=content_data.get("contact_request_phone"),
                            contact_request_email=content_data.get("contact_request_email"),
                            contact_request_address=content_data.get("contact_request_address"),
                        )
                        session.add(new_content)
                        await session.flush()
                        result["imported"].setdefault("contents", []).append(new_content.id)
                    except Exception as e:
                        logger.error(f"Error importing content {content_data.get('id')}: {e}")
                        result["errors"].append(f"Content {content_data.get('id')}: {str(e)}")
                
                # Импортируем приветственные сообщения
                welcome_data = structure_data.get("welcome_messages", [])
                for welcome_msg_data in welcome_data:
                    try:
                        new_welcome = WelcomeMessage(
                            title=welcome_msg_data.get("title", "Welcome Message"),
                            text=welcome_msg_data.get("text"),
                            photo_file_id=welcome_msg_data.get("photo_file_id"),
                            video_file_id=welcome_msg_data.get("video_file_id"),
                            document_file_id=welcome_msg_data.get("document_file_id"),
                            audio_file_id=welcome_msg_data.get("audio_file_id"),
                            voice_file_id=welcome_msg_data.get("voice_file_id"),
                            video_note_file_id=welcome_msg_data.get("video_note_file_id"),
                            parse_mode=welcome_msg_data.get("parse_mode"),
                            contact_button_text=welcome_msg_data.get("contact_button_text"),
                            contact_request_name=welcome_msg_data.get("contact_request_name", True),
                            contact_request_phone=welcome_msg_data.get("contact_request_phone", True),
                            contact_request_message=welcome_msg_data.get("contact_request_message", True),
                            is_active=welcome_msg_data.get("is_active", False),
                            order_index=welcome_msg_data.get("order_index", 0),
                        )
                        session.add(new_welcome)
                        await session.flush()
                        result["imported"].setdefault("welcome_messages", []).append(new_welcome.id)
                    except Exception as e:
                        logger.error(f"Error importing welcome message {welcome_msg_data.get('id')}: {e}")
                        result["errors"].append(f"Welcome message {welcome_msg_data.get('id')}: {str(e)}")
                
                # Импортируем кастомные теги
                tags_data = structure_data.get("custom_tags", [])
                for tag_data in tags_data:
                    try:
                        new_tag = CustomTag(
                            tag_name=tag_data.get("tag_name"),
                            tag_value=tag_data.get("tag_value"),
                            display_name=tag_data.get("display_name", tag_data.get("tag_name")),
                            description=tag_data.get("description"),
                            parse_mode=tag_data.get("parse_mode", "HTML"),
                            is_active=tag_data.get("is_active", True),
                            order_index=tag_data.get("order_index", 0),
                        )
                        session.add(new_tag)
                        await session.flush()
                        result["imported"].setdefault("custom_tags", []).append(new_tag.id)
                    except Exception as e:
                        logger.error(f"Error importing tag {tag_data.get('id')}: {e}")
                        result["errors"].append(f"Tag {tag_data.get('id')}: {str(e)}")
                
                # Импортируем настройки бота (без токенов)
                settings_data = structure_data.get("bot_settings", {})
                for key, value in settings_data.items():
                    if key not in ["bot_token"]:  # Не импортируем токены
                        try:
                            existing_setting = await session.execute(
                                select(BotSettings).where(BotSettings.key == key)
                            )
                            setting = existing_setting.scalar_one_or_none()
                            if setting:
                                setting.value = value
                            else:
                                new_setting = BotSettings(key=key, value=value)
                                session.add(new_setting)
                            result["imported"].setdefault("bot_settings", []).append(key)
                        except Exception as e:
                            logger.error(f"Error importing setting {key}: {e}")
                            result["errors"].append(f"Setting {key}: {str(e)}")
                
                await session.commit()
                logger.info("Structure imported successfully")
                return result
                
        except Exception as e:
            logger.error(f"Error importing structure: {e}", exc_info=True)
            await session.rollback()
            return {
                "success": False,
                "error": str(e)
            }