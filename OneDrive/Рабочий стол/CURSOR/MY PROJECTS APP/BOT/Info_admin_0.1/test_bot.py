"""
Тестовый скрипт для проверки функциональности бота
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


async def test_database_connection():
    """Тест подключения к базе данных"""
    try:
        database_url = "sqlite+aiosqlite:///./info_bot.db"
        
        logger.info("🗄️ Тестирование подключения к базе данных...")
        
        # Создание сервиса базы данных
        db_service = DatabaseService(database_url=database_url)
        await db_service.initialize()
        
        async with db_service.get_session() as session:
            from sqlalchemy import select
            
            # Проверка разделов
            result = await session.execute(select(Section))
            sections = result.scalars().all()
            logger.info(f"✅ Найдено разделов: {len(sections)}")
            
            # Проверка контента
            result = await session.execute(select(Content))
            contents = result.scalars().all()
            logger.info(f"✅ Найдено контента: {len(contents)}")
            
            # Вывод информации о разделах
            for section in sections:
                logger.info(f"📂 {section.emoji or '📂'} {section.title} - {'✅' if section.is_active else '❌'}")
        
        await db_service.close()
        logger.info("✅ Тест базы данных пройден успешно!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка теста базы данных: {e}")
        return False


async def test_services():
    """Тест сервисов"""
    try:
        from src.info_bot.services import UserService, ContentService, SectionService
        from src.info_bot.core.config import InfoBotConfig
        
        logger.info("🔧 Тестирование сервисов...")
        
        # Создание сервисов
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        import os
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]  # Тестовый админ ID
        config = InfoBotConfig(bot_token=bot_token, admin_telegram_ids=admin_ids)
        user_service = UserService(db_service, config)
        content_service = ContentService(db_service, config)
        section_service = SectionService(db_service, config)
        
        # Тест получения разделов
        sections = await section_service.get_active_sections()
        logger.info(f"✅ Сервис разделов работает: {len(sections)} активных разделов")
        
        # Тест получения контента
        if sections:
            contents = await content_service.get_content_by_section(sections[0].id)
            logger.info(f"✅ Сервис контента работает: {len(contents)} элементов в первом разделе")
        
        await db_service.close()
        logger.info("✅ Тест сервисов пройден успешно!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка теста сервисов: {e}")
        return False


async def test_bot_config():
    """Тест конфигурации бота"""
    try:
        from src.info_bot.core.config import InfoBotConfig
        import os
        
        logger.info("⚙️ Тестирование конфигурации...")
        
        # Получение токена из переменных окружения
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]  # Тестовый админ ID
        config = InfoBotConfig(bot_token=bot_token, admin_telegram_ids=admin_ids)
        
        logger.info(f"✅ База данных: {config.database.url}")
        logger.info(f"✅ Логирование: {config.log_level}")
        logger.info(f"✅ Админы: {len(config.admin_telegram_ids)}")
        
        logger.info("✅ Тест конфигурации пройден успешно!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка теста конфигурации: {e}")
        return False


async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование Info Bot")
    print("=" * 50)
    
    tests = [
        ("Конфигурация", test_bot_config),
        ("База данных", test_database_connection),
        ("Сервисы", test_services),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n🔍 Тест: {test_name}")
        print("-" * 30)
        
        try:
            result = await test_func()
            results.append((test_name, result))
            
            if result:
                print(f"✅ {test_name}: ПРОЙДЕН")
            else:
                print(f"❌ {test_name}: ПРОВАЛЕН")
                
        except Exception as e:
            print(f"❌ {test_name}: ОШИБКА - {e}")
            results.append((test_name, False))
    
    print("\n" + "=" * 50)
    print("📊 РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ ПРОЙДЕН" if result else "❌ ПРОВАЛЕН"
        print(f"{test_name}: {status}")
    
    print(f"\n📈 Итого: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("🎉 Все тесты пройдены! Бот готов к работе!")
    else:
        print("⚠️ Некоторые тесты провалены. Проверьте конфигурацию.")
    
    print("\n🚀 Для запуска бота используйте: python main.py")
    print("🌐 Для запуска веб-админки: python start_admin_panel.py")


if __name__ == '__main__':
    asyncio.run(main())
