"""
Сервис для работы с категориями
"""

import logging
from datetime import datetime
from typing import Optional, List
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.models import Category, Section, Content
from ..database.database import DatabaseService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class CategoryService:
    """Сервис для работы с категориями"""
    
    def __init__(self, database_service: DatabaseService, config: InfoBotConfig):
        self.db = database_service
        self.config = config
    
    async def get_categories_by_section(self, section_id: int) -> List[Category]:
        """Получение категорий по разделу"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Category)
                    .where(Category.section_id == section_id)
                    .where(Category.is_active == True)
                    .order_by(Category.order_index.asc(), Category.created_at.asc())
                )
                return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting categories by section {section_id}: {e}")
            return []
    
    async def get_category_by_id(self, category_id: int) -> Optional[Category]:
        """Получение категории по ID"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Category).where(Category.id == category_id)
                )
                return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting category by id {category_id}: {e}")
            return None
    
    async def get_root_categories(self, section_id: int) -> List[Category]:
        """Получение корневых категорий (без родителя)"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Category)
                    .where(Category.section_id == section_id)
                    .where(Category.parent_id.is_(None))
                    .where(Category.is_active == True)
                    .order_by(Category.order_index.asc(), Category.created_at.asc())
                )
                return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting root categories for section {section_id}: {e}")
            return []
    
    async def get_root_categories_paginated(
        self,
        section_id: int,
        page: int = 1,
        per_page: int = 10,
        include_inactive: bool = False
    ) -> tuple[list[Category], int]:
        """Получение корневых категорий с пагинацией"""
        try:
            async with self.db.get_session() as session:
                from sqlalchemy import func
                # Подсчет общего количества
                count_query = select(func.count(Category.id)).where(
                    Category.section_id == section_id,
                    Category.parent_id.is_(None)
                )
                if not include_inactive:
                    count_query = count_query.where(Category.is_active == True)
                total_result = await session.execute(count_query)
                total = total_result.scalar() or 0

                # Пагинация
                offset = (page - 1) * per_page
                query = (
                    select(Category)
                    .where(Category.section_id == section_id)
                    .where(Category.parent_id.is_(None))
                    .order_by(Category.order_index.asc(), Category.created_at.asc())
                    .offset(offset)
                    .limit(per_page)
                )
                if not include_inactive:
                    query = query.where(Category.is_active == True)

                result = await session.execute(query)
                items = list(result.scalars().all())
                return items, total
        except Exception as e:
            logger.error(f"Error getting paginated root categories for section {section_id}: {e}")
            return [], 0
    
    async def get_child_categories(self, parent_id: int) -> List[Category]:
        """Получение дочерних категорий"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Category)
                    .where(Category.parent_id == parent_id)
                    .where(Category.is_active == True)
                    .order_by(Category.order_index.asc(), Category.created_at.asc())
                )
                return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting child categories for parent {parent_id}: {e}")
            return []
    
    async def get_child_categories_paginated(
        self,
        parent_id: int,
        page: int = 1,
        per_page: int = 10,
        include_inactive: bool = False
    ) -> tuple[list[Category], int]:
        """Получение дочерних категорий с пагинацией"""
        try:
            async with self.db.get_session() as session:
                from sqlalchemy import func
                # Подсчет общего количества
                count_query = select(func.count(Category.id)).where(Category.parent_id == parent_id)
                if not include_inactive:
                    count_query = count_query.where(Category.is_active == True)
                total_result = await session.execute(count_query)
                total = total_result.scalar() or 0

                # Пагинация
                offset = (page - 1) * per_page
                query = (
                    select(Category)
                    .where(Category.parent_id == parent_id)
                    .order_by(Category.order_index.asc(), Category.created_at.asc())
                    .offset(offset)
                    .limit(per_page)
                )
                if not include_inactive:
                    query = query.where(Category.is_active == True)

                result = await session.execute(query)
                items = list(result.scalars().all())
                return items, total
        except Exception as e:
            logger.error(f"Error getting paginated child categories for parent {parent_id}: {e}")
            return [], 0
    
    async def create_category(
        self,
        section_id: int,
        title: str,
        description: Optional[str] = None,
        emoji: Optional[str] = None,
        parent_id: Optional[int] = None,
        button_text: Optional[str] = None,
        button_emoji: Optional[str] = None
    ) -> Category:
        """Создание новой категории"""
        try:
            async with self.db.get_session() as session:
                # Получение максимального order_index для раздела
                result = await session.execute(
                    select(Category.order_index)
                    .where(Category.section_id == section_id)
                    .order_by(Category.order_index.desc())
                    .limit(1)
                )
                max_order = result.scalar() or 0
                
                category = Category(
                    section_id=section_id,
                    parent_id=parent_id,
                    title=title,
                    description=description,
                    emoji=emoji,
                    button_text=button_text,
                    button_emoji=button_emoji,
                    order_index=max_order + 1
                )
                
                session.add(category)
                await session.commit()
                await session.refresh(category)
                
                logger.info(f"Created new category: {title} in section {section_id}")
                return category
                
        except Exception as e:
            logger.error(f"Error creating category {title}: {e}")
            raise
    
    async def update_category(
        self,
        category_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        emoji: Optional[str] = None,
        parent_id: Optional[int] = None,
        button_text: Optional[str] = None,
        button_emoji: Optional[str] = None,
        is_active: Optional[bool] = None,
        show_in_menu: Optional[bool] = None
    ) -> Optional[Category]:
        """Обновление категории"""
        try:
            async with self.db.get_session() as session:
                # Получение категории
                result = await session.execute(
                    select(Category).where(Category.id == category_id)
                )
                category = result.scalar_one_or_none()
                
                if not category:
                    return None
                
                # Обновление полей
                if title is not None:
                    category.title = title
                if description is not None:
                    category.description = description
                if emoji is not None:
                    category.emoji = emoji
                if parent_id is not None:
                    category.parent_id = parent_id
                if button_text is not None:
                    category.button_text = button_text
                if button_emoji is not None:
                    category.button_emoji = button_emoji
                if is_active is not None:
                    category.is_active = is_active
                if show_in_menu is not None:
                    category.show_in_menu = show_in_menu
                
                category.updated_at = datetime.utcnow()
                await session.commit()
                await session.refresh(category)
                
                logger.info(f"Updated category {category_id}")
                return category
                
        except Exception as e:
            logger.error(f"Error updating category {category_id}: {e}")
            raise
    
    async def delete_category(self, category_id: int) -> bool:
        """Удаление категории"""
        try:
            async with self.db.get_session() as session:
                # Проверка наличия контента
                result = await session.execute(
                    select(Content).where(Content.category_id == category_id)
                )
                contents = result.scalars().all()
                
                if contents:
                    logger.warning(f"Cannot delete category {category_id}: has {len(contents)} contents")
                    return False
                
                # Проверка наличия дочерних категорий
                result = await session.execute(
                    select(Category).where(Category.parent_id == category_id)
                )
                children = result.scalars().all()
                
                if children:
                    logger.warning(f"Cannot delete category {category_id}: has {len(children)} child categories")
                    return False
                
                # Удаление категории
                await session.execute(
                    delete(Category).where(Category.id == category_id)
                )
                await session.commit()
                
                logger.info(f"Deleted category {category_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error deleting category {category_id}: {e}")
            return False
    
    async def reorder_categories(self, category_orders: List[tuple[int, int]]) -> bool:
        """Изменение порядка категорий"""
        try:
            async with self.db.get_session() as session:
                for category_id, new_order in category_orders:
                    await session.execute(
                        update(Category)
                        .where(Category.id == category_id)
                        .values(order_index=new_order, updated_at=datetime.utcnow())
                    )
                
                await session.commit()
                logger.info(f"Reordered {len(category_orders)} categories")
                return True
                
        except Exception as e:
            logger.error(f"Error reordering categories: {e}")
            return False
    
    async def get_categories_count(self, section_id: Optional[int] = None) -> int:
        """Получение количества категорий"""
        try:
            async with self.db.get_session() as session:
                from sqlalchemy import func
                query = select(func.count(Category.id))
                if section_id:
                    query = query.where(Category.section_id == section_id)
                
                result = await session.execute(query)
                return result.scalar() or 0
        except Exception as e:
            logger.error(f"Error getting categories count: {e}")
            return 0
