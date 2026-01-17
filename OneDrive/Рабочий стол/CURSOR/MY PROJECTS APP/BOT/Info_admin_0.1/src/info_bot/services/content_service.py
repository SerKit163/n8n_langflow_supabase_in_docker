"""
Сервис для работы с контентом
"""

import logging
from datetime import datetime
from typing import Optional, List
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.models import Content, Section, Category
from ..database.database import DatabaseService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class ContentService:
    """Сервис для работы с контентом"""
    
    def __init__(self, database_service: DatabaseService, config: InfoBotConfig):
        self.db = database_service
        self.config = config
        self._sort_order_cache = None
    
    async def get_content_sort_order(self) -> str:
        """Получение настройки сортировки контента из системных настроек"""
        try:
            from ..api.database_api import DatabaseAPI
            db_api = DatabaseAPI(self.db.database_url)
            await db_api.initialize()
            system_settings = await db_api.get_system_settings()
            sort_order = system_settings.get("content_sort_order", "order")
            await db_api.close()
            return sort_order
        except Exception as e:
            logger.warning(f"Error getting content sort order, using default 'order': {e}")
            return "order"
    
    async def get_content_by_section(self, section_id: int, sort_by: str = 'order') -> List[Content]:
        """Получение контента по разделу
        
        Args:
            section_id: ID раздела
            sort_by: Способ сортировки ('order', 'created_desc', 'created_asc', 'updated_desc', 'updated_asc')
        """
        try:
            async with self.db.get_session() as session:
                from sqlalchemy.orm import selectinload
                from sqlalchemy import desc, asc
                
                query = (
                    select(Content)
                    .options(selectinload(Content.category))
                    .where(Content.section_id == section_id)
                    .where(Content.is_active == True)
                )
                
                # Применяем сортировку в зависимости от параметра
                if sort_by == 'order':
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())
                elif sort_by == 'created_desc':
                    query = query.order_by(desc(Content.created_at))
                elif sort_by == 'created_asc':
                    query = query.order_by(asc(Content.created_at))
                elif sort_by == 'updated_desc':
                    query = query.order_by(desc(Content.updated_at), desc(Content.created_at))
                elif sort_by == 'updated_asc':
                    query = query.order_by(asc(Content.updated_at), asc(Content.created_at))
                else:
                    # По умолчанию используем order_index
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())
                
                result = await session.execute(query)
                return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting content by section {section_id}: {e}")
            return []
    
    async def get_content_by_section_paginated(
        self,
        section_id: int,
        page: int = 1,
        per_page: int = 5,
        include_inactive: bool = False,
        no_category: bool = False,
        sort_by: str = 'order',
    ) -> tuple[list[Content], int]:
        """Получение контента по разделу с пагинацией (опция: только без категории)
        
        Args:
            section_id: ID раздела
            page: Номер страницы
            per_page: Количество элементов на странице
            include_inactive: Включать неактивные записи
            no_category: Только контент без категории
            sort_by: Способ сортировки ('order', 'created_desc', 'created_asc', 'updated_desc', 'updated_asc')
        """
        try:
            async with self.db.get_session() as session:
                from sqlalchemy.orm import selectinload
                from sqlalchemy import or_, func, desc, asc
                # Подсчет общего количества
                count_query = select(func.count(Content.id)).where(Content.section_id == section_id)
                if not include_inactive:
                    count_query = count_query.where(Content.is_active == True)
                if no_category:
                    count_query = count_query.where(
                        or_(Content.category_id.is_(None), Content.category_id == 0)
                    )
                total_result = await session.execute(count_query)
                total = total_result.scalar() or 0

                # Пагинация
                offset = (page - 1) * per_page
                query = (
                    select(Content)
                    .options(selectinload(Content.category))
                    .where(Content.section_id == section_id)
                    .offset(offset)
                    .limit(per_page)
                )
                if not include_inactive:
                    query = query.where(Content.is_active == True)
                if no_category:
                    query = query.where(
                        or_(Content.category_id.is_(None), Content.category_id == 0)
                    )
                
                # Применяем сортировку в зависимости от параметра
                if sort_by == 'order':
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())
                elif sort_by == 'created_desc':
                    query = query.order_by(desc(Content.created_at))
                elif sort_by == 'created_asc':
                    query = query.order_by(asc(Content.created_at))
                elif sort_by == 'updated_desc':
                    query = query.order_by(desc(Content.updated_at), desc(Content.created_at))
                elif sort_by == 'updated_asc':
                    query = query.order_by(asc(Content.updated_at), asc(Content.created_at))
                else:
                    # По умолчанию используем order_index
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())

                result = await session.execute(query)
                items = list(result.scalars().all())
                return items, total
        except Exception as e:
            logger.error(f"Error getting paginated content by section {section_id}: {e}")
            return [], 0
    
    async def get_content_by_category(self, category_id: int, sort_by: str = 'order') -> List[Content]:
        """Получение контента по категории
        
        Args:
            category_id: ID категории
            sort_by: Способ сортировки ('order', 'created_desc', 'created_asc', 'updated_desc', 'updated_asc')
        """
        try:
            async with self.db.get_session() as session:
                from sqlalchemy import desc, asc
                
                query = (
                    select(Content)
                    .where(Content.category_id == category_id)
                    .where(Content.is_active == True)
                )
                
                # Применяем сортировку в зависимости от параметра
                if sort_by == 'order':
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())
                elif sort_by == 'created_desc':
                    query = query.order_by(desc(Content.created_at))
                elif sort_by == 'created_asc':
                    query = query.order_by(asc(Content.created_at))
                elif sort_by == 'updated_desc':
                    query = query.order_by(desc(Content.updated_at), desc(Content.created_at))
                elif sort_by == 'updated_asc':
                    query = query.order_by(asc(Content.updated_at), asc(Content.created_at))
                else:
                    # По умолчанию используем order_index
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())
                
                result = await session.execute(query)
                return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting content by category {category_id}: {e}")
            return []
    
    async def get_content_by_category_paginated(
        self,
        category_id: int,
        page: int = 1,
        per_page: int = 5,
        include_inactive: bool = False,
        sort_by: str = 'order',
    ) -> tuple[list[Content], int]:
        """Получение контента по категории с пагинацией
        
        Args:
            category_id: ID категории
            page: Номер страницы
            per_page: Количество элементов на странице
            include_inactive: Включать неактивные записи
            sort_by: Способ сортировки ('order', 'created_desc', 'created_asc', 'updated_desc', 'updated_asc')
        """
        try:
            async with self.db.get_session() as session:
                from sqlalchemy.orm import selectinload
                from sqlalchemy import func, desc, asc
                # Подсчет общего количества
                count_query = select(func.count(Content.id)).where(Content.category_id == category_id)
                if not include_inactive:
                    count_query = count_query.where(Content.is_active == True)
                total_result = await session.execute(count_query)
                total = total_result.scalar() or 0

                # Пагинация
                offset = (page - 1) * per_page
                query = (
                    select(Content)
                    .options(selectinload(Content.category))
                    .where(Content.category_id == category_id)
                    .offset(offset)
                    .limit(per_page)
                )
                if not include_inactive:
                    query = query.where(Content.is_active == True)
                
                # Применяем сортировку в зависимости от параметра
                if sort_by == 'order':
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())
                elif sort_by == 'created_desc':
                    query = query.order_by(desc(Content.created_at))
                elif sort_by == 'created_asc':
                    query = query.order_by(asc(Content.created_at))
                elif sort_by == 'updated_desc':
                    query = query.order_by(desc(Content.updated_at), desc(Content.created_at))
                elif sort_by == 'updated_asc':
                    query = query.order_by(asc(Content.updated_at), asc(Content.created_at))
                else:
                    # По умолчанию используем order_index
                    query = query.order_by(Content.order_index.asc(), Content.created_at.asc())

                result = await session.execute(query)
                items = list(result.scalars().all())
                return items, total
        except Exception as e:
            logger.error(f"Error getting paginated content by category {category_id}: {e}")
            return [], 0
    
    async def get_content_by_id(self, content_id: int) -> Optional[Content]:
        """Получение контента по ID"""
        try:
            async with self.db.get_session() as session:
                from sqlalchemy.orm import selectinload
                result = await session.execute(
                    select(Content)
                    .options(selectinload(Content.category))
                    .where(Content.id == content_id)
                )
                return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting content by id {content_id}: {e}")
            return None
    
    async def create_content(
        self,
        section_id: int,
        title: str,
        text: Optional[str] = None,
        category_id: Optional[int] = None,
        photo_file_id: Optional[str] = None,
        video_file_id: Optional[str] = None,
        document_file_id: Optional[str] = None,
        audio_file_id: Optional[str] = None,
        voice_file_id: Optional[str] = None,
        button_text: Optional[str] = None,
        button_url: Optional[str] = None,
        button_callback: Optional[str] = None
    ) -> Content:
        """Создание нового контента"""
        try:
            async with self.db.get_session() as session:
                # Получение максимального order_index для раздела
                result = await session.execute(
                    select(Content.order_index)
                    .where(Content.section_id == section_id)
                    .order_by(Content.order_index.desc())
                    .limit(1)
                )
                max_order = result.scalar() or 0
                
                content = Content(
                    section_id=section_id,
                    category_id=category_id,
                    title=title,
                    text=text,
                    photo_file_id=photo_file_id,
                    video_file_id=video_file_id,
                    document_file_id=document_file_id,
                    audio_file_id=audio_file_id,
                    voice_file_id=voice_file_id,
                    button_text=button_text,
                    button_url=button_url,
                    button_callback=button_callback,
                    order_index=max_order + 1
                )
                
                session.add(content)
                await session.commit()
                await session.refresh(content)
                
                logger.info(f"Created new content: {title}")
                return content
                
        except Exception as e:
            logger.error(f"Error creating content {title}: {e}")
            raise
    
    async def update_content(
        self,
        content_id: int,
        title: Optional[str] = None,
        text: Optional[str] = None,
        category_id: Optional[int] = None,
        photo_file_id: Optional[str] = None,
        video_file_id: Optional[str] = None,
        document_file_id: Optional[str] = None,
        audio_file_id: Optional[str] = None,
        voice_file_id: Optional[str] = None,
        button_text: Optional[str] = None,
        button_url: Optional[str] = None,
        button_callback: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> Optional[Content]:
        """Обновление контента"""
        try:
            async with self.db.get_session() as session:
                # Получение контента
                result = await session.execute(
                    select(Content).where(Content.id == content_id)
                )
                content = result.scalar_one_or_none()
                
                if not content:
                    return None
                
                # Обновление полей
                if title is not None:
                    content.title = title
                if text is not None:
                    content.text = text
                if category_id is not None:
                    content.category_id = category_id
                if photo_file_id is not None:
                    content.photo_file_id = photo_file_id
                if video_file_id is not None:
                    content.video_file_id = video_file_id
                if document_file_id is not None:
                    content.document_file_id = document_file_id
                if audio_file_id is not None:
                    content.audio_file_id = audio_file_id
                if voice_file_id is not None:
                    content.voice_file_id = voice_file_id
                if button_text is not None:
                    content.button_text = button_text
                if button_url is not None:
                    content.button_url = button_url
                if button_callback is not None:
                    content.button_callback = button_callback
                if is_active is not None:
                    content.is_active = is_active
                
                content.updated_at = datetime.utcnow()
                await session.commit()
                await session.refresh(content)
                
                logger.info(f"Updated content {content_id}")
                return content
                
        except Exception as e:
            logger.error(f"Error updating content {content_id}: {e}")
            raise
    
    async def delete_content(self, content_id: int) -> bool:
        """Удаление контента"""
        try:
            async with self.db.get_session() as session:
                await session.execute(
                    delete(Content).where(Content.id == content_id)
                )
                await session.commit()
                
                logger.info(f"Deleted content {content_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error deleting content {content_id}: {e}")
            return False
