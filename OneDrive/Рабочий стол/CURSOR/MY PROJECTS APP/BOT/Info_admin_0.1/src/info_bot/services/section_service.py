"""
Сервис для работы с разделами
"""

import logging
from datetime import datetime
from typing import Optional, List
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.models import Section, Content
from ..database.database import DatabaseService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


class SectionService:
    """Сервис для работы с разделами"""
    
    def __init__(self, database_service: DatabaseService, config: InfoBotConfig):
        self.db = database_service
        self.config = config
    
    async def get_active_sections(self) -> List[Section]:
        """Получение активных разделов"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Section)
                    .where(Section.is_active == True)
                    .order_by(Section.order_index.asc(), Section.created_at.asc())
                )
                return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting active sections: {e}")
            return []
    
    async def get_section_by_id(self, section_id: int) -> Optional[Section]:
        """Получение раздела по ID"""
        try:
            async with self.db.get_session() as session:
                result = await session.execute(
                    select(Section).where(Section.id == section_id)
                )
                return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting section by id {section_id}: {e}")
            return None
    
    async def create_section(
        self,
        title: str,
        description: Optional[str] = None,
        emoji: Optional[str] = None,
        button_text: Optional[str] = None,
        button_emoji: Optional[str] = None
    ) -> Section:
        """Создание нового раздела"""
        try:
            async with self.db.get_session() as session:
                # Получение максимального order_index
                result = await session.execute(
                    select(Section.order_index)
                    .order_by(Section.order_index.desc())
                    .limit(1)
                )
                max_order = result.scalar() or 0
                
                section = Section(
                    title=title,
                    description=description,
                    emoji=emoji,
                    button_text=button_text,
                    button_emoji=button_emoji,
                    order_index=max_order + 1
                )
                
                session.add(section)
                await session.commit()
                await session.refresh(section)
                
                logger.info(f"Created new section: {title}")
                return section
                
        except Exception as e:
            logger.error(f"Error creating section {title}: {e}")
            raise
    
    async def update_section(
        self,
        section_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        emoji: Optional[str] = None,
        button_text: Optional[str] = None,
        button_emoji: Optional[str] = None,
        is_active: Optional[bool] = None,
        show_in_menu: Optional[bool] = None
    ) -> Optional[Section]:
        """Обновление раздела"""
        try:
            async with self.db.get_session() as session:
                # Получение раздела
                result = await session.execute(
                    select(Section).where(Section.id == section_id)
                )
                section = result.scalar_one_or_none()
                
                if not section:
                    return None
                
                # Обновление полей
                if title is not None:
                    section.title = title
                if description is not None:
                    section.description = description
                if emoji is not None:
                    section.emoji = emoji
                if button_text is not None:
                    section.button_text = button_text
                if button_emoji is not None:
                    section.button_emoji = button_emoji
                if is_active is not None:
                    section.is_active = is_active
                if show_in_menu is not None:
                    section.show_in_menu = show_in_menu
                
                section.updated_at = datetime.utcnow()
                await session.commit()
                await session.refresh(section)
                
                logger.info(f"Updated section {section_id}")
                return section
                
        except Exception as e:
            logger.error(f"Error updating section {section_id}: {e}")
            raise
    
    async def delete_section(self, section_id: int) -> bool:
        """Удаление раздела"""
        try:
            async with self.db.get_session() as session:
                # Проверка наличия контента
                result = await session.execute(
                    select(Content).where(Content.section_id == section_id)
                )
                contents = result.scalars().all()
                
                if contents:
                    logger.warning(f"Cannot delete section {section_id}: has {len(contents)} contents")
                    return False
                
                # Удаление раздела
                await session.execute(
                    delete(Section).where(Section.id == section_id)
                )
                await session.commit()
                
                logger.info(f"Deleted section {section_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error deleting section {section_id}: {e}")
            return False
    
    async def reorder_sections(self, section_orders: List[tuple[int, int]]) -> bool:
        """Изменение порядка разделов"""
        try:
            async with self.db.get_session() as session:
                for section_id, new_order in section_orders:
                    await session.execute(
                        update(Section)
                        .where(Section.id == section_id)
                        .values(order_index=new_order, updated_at=datetime.utcnow())
                    )
                
                await session.commit()
                logger.info(f"Reordered {len(section_orders)} sections")
                return True
                
        except Exception as e:
            logger.error(f"Error reordering sections: {e}")
            return False
    
    async def get_sections_count(self) -> int:
        """Получение количества разделов"""
        try:
            async with self.db.get_session() as session:
                from sqlalchemy import func
                result = await session.execute(
                    select(func.count(Section.id))
                )
                return result.scalar() or 0
        except Exception as e:
            logger.error(f"Error getting sections count: {e}")
            return 0
