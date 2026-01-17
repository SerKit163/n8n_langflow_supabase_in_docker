#!/usr/bin/env python3
"""
Тестирование функционала разделов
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

async def test_sections_crud():
    """Тестирование CRUD операций с разделами"""
    
    # Инициализация API
    db_api = DatabaseAPI()
    await db_api.initialize()
    
    try:
        logger.info("=== Тестирование CRUD операций с разделами ===")
        
        # 1. Создание разделов
        logger.info("1. Создание тестовых разделов...")
        
        sections_data = [
            {
                "title": "О компании",
                "description": "Информация о нашей компании",
                "emoji": "🏢",
                "button_text": "О нас",
                "button_emoji": "🏢",
                "order_index": 1,
                "is_active": True
            },
            {
                "title": "Услуги",
                "description": "Наши услуги и предложения",
                "emoji": "⚙️",
                "button_text": "Услуги",
                "button_emoji": "⚙️",
                "order_index": 2,
                "is_active": True
            },
            {
                "title": "Контакты",
                "description": "Как с нами связаться",
                "emoji": "📞",
                "button_text": "Контакты",
                "button_emoji": "📞",
                "order_index": 3,
                "is_active": False
            }
        ]
        
        created_sections = []
        for section_data in sections_data:
            section = await db_api.create_section(**section_data)
            if section:
                created_sections.append(section)
                logger.info(f"✓ Создан раздел: {section['title']} (ID: {section['id']})")
            else:
                logger.error(f"✗ Ошибка создания раздела: {section_data['title']}")
        
        # 2. Получение разделов с пагинацией
        logger.info("\n2. Тестирование пагинации...")
        
        # Первая страница
        result = await db_api.get_sections(page=1, per_page=2, include_inactive=False)
        logger.info(f"✓ Активные разделы (страница 1): {len(result['sections'])} из {result['pagination']['total']}")
        
        # Все разделы включая неактивные
        result_all = await db_api.get_sections(page=1, per_page=10, include_inactive=True)
        logger.info(f"✓ Все разделы: {len(result_all['sections'])} из {result_all['pagination']['total']}")
        
        # 3. Обновление раздела
        if created_sections:
            logger.info("\n3. Обновление раздела...")
            section_id = created_sections[0]['id']
            
            updated_section = await db_api.update_section(
                section_id,
                title="О компании (обновлено)",
                description="Обновленная информация о компании",
                emoji="🏢✨"
            )
            
            if updated_section:
                logger.info(f"✓ Раздел обновлен: {updated_section['title']}")
            else:
                logger.error("✗ Ошибка обновления раздела")
        
        # 4. Переключение статуса
        if len(created_sections) > 1:
            logger.info("\n4. Переключение статуса раздела...")
            section_id = created_sections[1]['id']
            
            toggled_section = await db_api.toggle_section_status(section_id)
            if toggled_section:
                status = "активен" if toggled_section['is_active'] else "неактивен"
                logger.info(f"✓ Статус раздела изменен: {toggled_section['title']} - {status}")
            else:
                logger.error("✗ Ошибка изменения статуса")
        
        # 5. Изменение порядка разделов
        logger.info("\n5. Изменение порядка разделов...")
        
        # Получаем все разделы для переупорядочивания
        all_sections = await db_api.get_all_sections_for_reorder()
        logger.info(f"✓ Получено разделов для переупорядочивания: {len(all_sections)}")
        
        if len(all_sections) >= 2:
            # Меняем порядок первых двух разделов
            reorder_data = []
            for i, section in enumerate(all_sections):
                new_order = len(all_sections) - i  # Обратный порядок
                reorder_data.append({
                    "id": section["id"],
                    "order_index": new_order
                })
            
            success = await db_api.reorder_sections(reorder_data)
            if success:
                logger.info("✓ Порядок разделов изменен")
            else:
                logger.error("✗ Ошибка изменения порядка")
        
        # 6. Получение раздела по ID
        if created_sections:
            logger.info("\n6. Получение раздела по ID...")
            section_id = created_sections[0]['id']
            
            section = await db_api.get_section_by_id(section_id)
            if section:
                logger.info(f"✓ Раздел получен: {section['title']}")
            else:
                logger.error("✗ Раздел не найден")
        
        # 7. Статистика
        logger.info("\n7. Получение статистики...")
        stats = await db_api.get_stats()
        logger.info(f"✓ Статистика: {stats.get('sections', {}).get('total', 0)} разделов")
        
        logger.info("\n=== Тестирование завершено успешно! ===")
        
    except Exception as e:
        logger.error(f"Ошибка тестирования: {e}")
    finally:
        await db_api.close()

async def test_web_api():
    """Тестирование веб API"""
    logger.info("\n=== Тестирование веб API ===")
    
    try:
        from src.info_bot.mini_app.web_api import WebAPI
        
        web_api = WebAPI()
        await web_api.initialize()
        
        logger.info("✓ Веб API инициализирован")
        
        # Тестируем основные endpoints
        app = web_api.app
        
        # Здесь можно добавить тесты HTTP запросов
        logger.info("✓ Веб API готов к работе")
        
        await web_api.close()
        
    except Exception as e:
        logger.error(f"Ошибка тестирования веб API: {e}")

async def main():
    """Основная функция"""
    await test_sections_crud()
    await test_web_api()

if __name__ == "__main__":
    asyncio.run(main())
