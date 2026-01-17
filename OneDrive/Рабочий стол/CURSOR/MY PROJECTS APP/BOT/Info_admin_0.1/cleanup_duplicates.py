#!/usr/bin/env python3
"""
Очистка дубликатов разделов в базе данных
"""

import asyncio
import logging
from src.info_bot.api.database_api import DatabaseAPI

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def cleanup_duplicates():
    """Очистка дубликатов разделов"""
    
    db_api = DatabaseAPI()
    await db_api.initialize()
    
    try:
        logger.info("=== Очистка дубликатов разделов ===")
        
        # Получаем все разделы
        result = await db_api.get_sections(page=1, per_page=100, include_inactive=True)
        sections = result['sections']
        
        logger.info(f"Найдено разделов: {len(sections)}")
        
        # Группируем по названию
        sections_by_title = {}
        for section in sections:
            title = section['title']
            if title not in sections_by_title:
                sections_by_title[title] = []
            sections_by_title[title].append(section)
        
        # Удаляем дубликаты, оставляя только первый
        duplicates_removed = 0
        for title, section_list in sections_by_title.items():
            if len(section_list) > 1:
                logger.info(f"Найдены дубликаты для '{title}': {len(section_list)} штук")
                
                # Сортируем по ID (оставляем самый старый)
                section_list.sort(key=lambda x: x['id'])
                keep_section = section_list[0]
                duplicates = section_list[1:]
                
                logger.info(f"Оставляем раздел ID {keep_section['id']}, удаляем: {[s['id'] for s in duplicates]}")
                
                # Удаляем дубликаты
                for duplicate in duplicates:
                    success = await db_api.delete_section(duplicate['id'])
                    if success:
                        duplicates_removed += 1
                        logger.info(f"✓ Удален дубликат ID {duplicate['id']}")
                    else:
                        logger.error(f"✗ Ошибка удаления дубликата ID {duplicate['id']}")
        
        logger.info(f"=== Очистка завершена. Удалено дубликатов: {duplicates_removed} ===")
        
        # Показываем финальный список разделов
        result = await db_api.get_sections(page=1, per_page=100, include_inactive=True)
        logger.info(f"Осталось разделов: {len(result['sections'])}")
        
        for section in result['sections']:
            logger.info(f"ID: {section['id']}, Название: '{section['title']}', Активен: {section['is_active']}")
        
    except Exception as e:
        logger.error(f"Ошибка очистки дубликатов: {e}")
    finally:
        await db_api.close()

if __name__ == "__main__":
    asyncio.run(cleanup_duplicates())
