"""
Скрипт для добавления примеров контента
"""

import asyncio
import logging
from dotenv import load_dotenv

from src.info_bot.database.database import DatabaseService
from src.info_bot.database.models import Section, Content
from src.info_bot.core.config import DatabaseConfig

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def add_sample_data():
    """Добавление примеров контента"""
    try:
        # Получение URL базы данных
        database_url = "sqlite+aiosqlite:///./info_bot.db"
        
        logger.info("🗄️ Подключение к базе данных...")
        
        # Создание сервиса базы данных
        db_service = DatabaseService(database_url=database_url)
        await db_service.initialize()
        
        async with db_service.get_session() as session:
            # Проверка существующих разделов
            from sqlalchemy import select
            result = await session.execute(select(Section))
            existing_sections = result.scalars().all()
            
            if existing_sections:
                logger.info(f"📂 Найдено {len(existing_sections)} существующих разделов")
                response = input("🔄 Добавить примеры контента к существующим разделам? (y/N): ")
                if response.lower() != 'y':
                    logger.info("⏹️ Отменено")
                    return
            
            # Создание разделов
            sections_data = [
                {
                    "title": "О нас",
                    "description": "Информация о нашей компании",
                    "emoji": "🏢",
                    "button_text": "О нас",
                    "button_emoji": "🏢"
                },
                {
                    "title": "Услуги",
                    "description": "Наши услуги и предложения",
                    "emoji": "⚙️",
                    "button_text": "Услуги",
                    "button_emoji": "⚙️"
                },
                {
                    "title": "Контакты",
                    "description": "Как с нами связаться",
                    "emoji": "📞",
                    "button_text": "Контакты",
                    "button_emoji": "📞"
                },
                {
                    "title": "Портфолио",
                    "description": "Примеры наших работ",
                    "emoji": "🎨",
                    "button_text": "Портфолио",
                    "button_emoji": "🎨"
                }
            ]
            
            created_sections = []
            
            for section_data in sections_data:
                # Проверка существования раздела
                result = await session.execute(
                    select(Section).where(Section.title == section_data["title"])
                )
                existing_section = result.scalar_one_or_none()
                
                if existing_section:
                    logger.info(f"📂 Раздел '{section_data['title']}' уже существует")
                    created_sections.append(existing_section)
                else:
                    section = Section(
                        title=section_data["title"],
                        description=section_data["description"],
                        emoji=section_data["emoji"],
                        button_text=section_data["button_text"],
                        button_emoji=section_data["button_emoji"],
                        order_index=len(created_sections) + 1
                    )
                    session.add(section)
                    await session.flush()  # Получаем ID
                    created_sections.append(section)
                    logger.info(f"✅ Создан раздел: {section_data['title']}")
            
            await session.commit()
            
            # Создание контента для разделов
            content_data = {
                "О нас": [
                    {
                        "title": "Добро пожаловать!",
                        "text": "Мы - современная IT-компания, специализирующаяся на разработке Telegram ботов и веб-приложений.\n\nНаша команда состоит из опытных разработчиков, которые помогут воплотить ваши идеи в жизнь.",
                        "order_index": 1
                    },
                    {
                        "title": "Наша миссия",
                        "text": "Мы стремимся создавать качественные и удобные решения, которые помогают бизнесу развиваться в цифровом мире.\n\nКаждый проект для нас - это возможность сделать что-то особенное.",
                        "order_index": 2
                    },
                    {
                        "title": "Почему выбирают нас",
                        "text": "✅ Опыт более 5 лет\n✅ Современные технологии\n✅ Индивидуальный подход\n✅ Поддержка 24/7\n✅ Гарантия качества",
                        "order_index": 3
                    }
                ],
                "Услуги": [
                    {
                        "title": "Разработка Telegram ботов",
                        "text": "Создаем функциональных ботов для автоматизации бизнес-процессов:\n\n🤖 Информационные боты\n🛒 Боты для продаж\n📊 Боты для аналитики\n⚙️ Боты для управления",
                        "order_index": 1
                    },
                    {
                        "title": "Веб-разработка",
                        "text": "Разрабатываем современные веб-приложения:\n\n🌐 Корпоративные сайты\n🛍️ Интернет-магазины\n📱 Мобильные приложения\n☁️ Облачные решения",
                        "order_index": 2
                    },
                    {
                        "title": "Консультации",
                        "text": "Помогаем выбрать правильные технологии и архитектуру для вашего проекта:\n\n💡 Техническое консультирование\n📋 Аудит существующих решений\n🚀 Планирование развития",
                        "order_index": 3
                    }
                ],
                "Контакты": [
                    {
                        "title": "Связаться с нами",
                        "text": "Готовы обсудить ваш проект? Свяжитесь с нами любым удобным способом!",
                        "button_text": "Написать в Telegram",
                        "button_callback": "contact_telegram",
                        "order_index": 1
                    },
                    {
                        "title": "Наши контакты",
                        "text": "📧 Email: info@example.com\n📱 Телефон: +7 (999) 123-45-67\n🌐 Сайт: www.example.com\n📍 Адрес: г. Москва, ул. Примерная, 123",
                        "order_index": 2
                    }
                ],
                "Портфолио": [
                    {
                        "title": "Наши проекты",
                        "text": "Вот несколько примеров наших работ:",
                        "order_index": 1
                    },
                    {
                        "title": "Информационный бот для ресторана",
                        "text": "Бот с меню, бронированием столиков и доставкой. Обрабатывает до 1000 заказов в день.",
                        "order_index": 2
                    },
                    {
                        "title": "Бот для интернет-магазина",
                        "text": "Полнофункциональный бот с каталогом, корзиной, оплатой и отслеживанием заказов.",
                        "order_index": 3
                    }
                ]
            }
            
            # Добавление контента
            for section in created_sections:
                section_contents = content_data.get(section.title, [])
                
                for content_item in section_contents:
                    # Проверка существования контента
                    result = await session.execute(
                        select(Content).where(
                            Content.section_id == section.id,
                            Content.title == content_item["title"]
                        )
                    )
                    existing_content = result.scalar_one_or_none()
                    
                    if existing_content:
                        logger.info(f"📄 Контент '{content_item['title']}' уже существует")
                    else:
                        content = Content(
                            section_id=section.id,
                            title=content_item["title"],
                            text=content_item["text"],
                            button_text=content_item.get("button_text"),
                            button_callback=content_item.get("button_callback"),
                            order_index=content_item["order_index"]
                        )
                        session.add(content)
                        logger.info(f"✅ Создан контент: {content_item['title']}")
            
            await session.commit()
            
            logger.info("🎉 Примеры контента успешно добавлены!")
            logger.info(f"📂 Создано разделов: {len(created_sections)}")
            
            # Подсчет контента
            total_content = 0
            for section in created_sections:
                result = await session.execute(
                    select(Content).where(Content.section_id == section.id)
                )
                section_content = result.scalars().all()
                total_content += len(section_content)
                logger.info(f"   📄 {section.title}: {len(section_content)} элементов")
            
            logger.info(f"📄 Всего контента: {total_content}")
            
    except Exception as e:
        logger.error(f"❌ Ошибка добавления примеров: {e}")
        raise
    finally:
        if 'db_service' in locals():
            await db_service.close()


async def main():
    """Основная функция"""
    print("🎨 Добавление примеров контента в Info Bot")
    print("=" * 50)
    
    try:
        await add_sample_data()
        print("=" * 50)
        print("✅ Примеры контента добавлены успешно!")
        print("🚀 Теперь вы можете запустить бота и увидеть примеры")
    except Exception as e:
        print("=" * 50)
        print(f"❌ Ошибка: {e}")
        print("🔍 Проверьте, что база данных инициализирована: python init_db.py")


if __name__ == '__main__':
    asyncio.run(main())
