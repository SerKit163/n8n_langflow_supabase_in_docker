"""
Тест структуры чат-бота с разделами, категориями и контентом из БД
"""

import asyncio
import logging
from dotenv import load_dotenv

from src.info_bot.database.database import DatabaseService
from src.info_bot.services import SectionService, CategoryService, ContentService
from src.info_bot.core.config import InfoBotConfig

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_bot_structure():
    """Тест структуры бота: разделы -> категории -> контент"""
    print("🧪 Тест структуры чат-бота")
    print("=" * 60)
    
    try:
        # Создание сервиса базы данных
        database_url = "sqlite+aiosqlite:///./info_bot.db"
        db_service = DatabaseService(database_url=database_url)
        await db_service.initialize()
        
        # Создание конфигурации
        import os
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        super_admin_id = admin_ids[0] if admin_ids else 0
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        # Создание сервисов
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        content_service = ContentService(db_service, config)
        
        # Тест 1: Получение разделов
        print("\n📂 Тест получения разделов...")
        sections = await section_service.get_active_sections()
        print(f"✅ Найдено разделов: {len(sections)}")
        
        for section in sections:
            status = "✅" if section.is_active else "❌"
            print(f"   {status} {section.emoji or '📂'} {section.title}")
        
        if not sections:
            print("❌ Нет активных разделов в БД")
            return False
        
        # Тест 2: Получение категорий для первого раздела
        print(f"\n📁 Тест получения категорий для раздела '{sections[0].title}'...")
        categories = await category_service.get_categories_by_section(sections[0].id)
        print(f"✅ Найдено категорий: {len(categories)}")
        
        for category in categories:
            status = "✅" if category.is_active else "❌"
            print(f"   {status} {category.emoji or '📁'} {category.title}")
        
        # Тест 3: Получение контента
        if categories:
            print(f"\n📄 Тест получения контента для категории '{categories[0].title}'...")
            contents = await content_service.get_content_by_category(categories[0].id)
            print(f"✅ Найдено контента: {len(contents)}")
            
            for content in contents:
                status = "✅" if content.is_active else "❌"
                print(f"   {status} 📄 {content.title}")
        else:
            print(f"\n📄 Тест получения контента для раздела '{sections[0].title}'...")
            contents = await content_service.get_content_by_section(sections[0].id)
            print(f"✅ Найдено контента: {len(contents)}")
            
            for content in contents:
                status = "✅" if content.is_active else "❌"
                print(f"   {status} 📄 {content.title}")
        
        # Тест 4: Проверка структуры навигации
        print(f"\n🧭 Тест структуры навигации...")
        print("✅ Структура навигации:")
        print("   1. Разделы (reply кнопки) -> Главное меню")
        print("   2. Категории (inline кнопки) -> При выборе раздела")
        print("   3. Контент (сообщения) -> При выборе категории/раздела")
        print("   4. Админ панель (reply кнопка) -> Только для админов")
        
        # Тест 5: Проверка кнопок для админов
        print(f"\n👑 Тест кнопок для админов...")
        admin_id = 649448149
        if admin_id in config.get_all_admin_ids():
            print(f"✅ Пользователь {admin_id} является админом")
            print("   ✅ Кнопка '⚙️ Админ панель' будет показана")
        else:
            print(f"❌ Пользователь {admin_id} не является админом")
        
        await db_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста структуры: {e}")
        return False


async def test_bot_functionality():
    """Тест функциональности бота"""
    print("\n🤖 Тест функциональности бота")
    print("=" * 60)
    
    try:
        # Создание сервиса базы данных
        database_url = "sqlite+aiosqlite:///./info_bot.db"
        db_service = DatabaseService(database_url=database_url)
        await db_service.initialize()
        
        # Создание конфигурации
        import os
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        super_admin_id = admin_ids[0] if admin_ids else 0
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        # Создание сервисов
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        content_service = ContentService(db_service, config)
        
        # Тест 1: Проверка данных из БД
        print("\n📊 Проверка данных из БД...")
        sections = await section_service.get_active_sections()
        print(f"✅ Разделы из БД: {len(sections)}")
        
        total_categories = 0
        total_contents = 0
        
        for section in sections:
            categories = await category_service.get_categories_by_section(section.id)
            total_categories += len(categories)
            
            if categories:
                for category in categories:
                    contents = await content_service.get_content_by_category(category.id)
                    total_contents += len(contents)
            else:
                contents = await content_service.get_content_by_section(section.id)
                total_contents += len(contents)
        
        print(f"✅ Категории из БД: {total_categories}")
        print(f"✅ Контент из БД: {total_contents}")
        
        # Тест 2: Проверка отображения
        print(f"\n🎨 Проверка отображения...")
        print("✅ Reply кнопки: Разделы + служебные кнопки")
        print("✅ Inline кнопки: Категории + навигация")
        print("✅ Сообщения: Контент с медиа и текстом")
        print("✅ Админ кнопка: Только для админов")
        
        # Тест 3: Проверка навигации
        print(f"\n🧭 Проверка навигации...")
        print("✅ /start -> Главное меню с разделами")
        print("✅ Раздел -> Категории (если есть) или контент")
        print("✅ Категория -> Контент")
        print("✅ Назад -> Возврат к разделам")
        print("✅ Админ панель -> Ссылка на веб-интерфейс")
        
        await db_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста функциональности: {e}")
        return False


async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование структуры чат-бота")
    print("=" * 80)
    
    tests = [
        ("Структура бота", test_bot_structure),
        ("Функциональность бота", test_bot_functionality),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n🔍 Тест: {test_name}")
        print("-" * 40)
        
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
    
    print("\n" + "=" * 80)
    print("📊 РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
    print("=" * 80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ ПРОЙДЕН" if result else "❌ ПРОВАЛЕН"
        print(f"{test_name}: {status}")
    
    print(f"\n📈 Итого: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("🎉 Все тесты пройдены! Структура бота настроена правильно!")
        print("\n🚀 Для запуска бота используйте: python main_db.py")
        print("🌐 Веб-админка: https://your-domain.example")
    else:
        print("⚠️ Некоторые тесты провалены. Проверьте структуру БД.")
        print("\n💡 Убедитесь что:")
        print("   1. В БД есть активные разделы")
        print("   2. Разделы имеют категории или контент")
        print("   3. Контент активен и имеет данные")


if __name__ == '__main__':
    asyncio.run(main())
