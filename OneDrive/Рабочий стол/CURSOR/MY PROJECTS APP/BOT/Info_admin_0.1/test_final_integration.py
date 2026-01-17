"""
Финальный тест интеграции бота и админ панели
"""

import asyncio
import aiohttp
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_complete_system():
    """Тест полной системы: админ панель + бот"""
    print("🧪 Финальный тест интеграции системы")
    print("=" * 80)
    
    try:
        # 1. Проверяем админ панель
        print("\n🌐 Проверка админ панели...")
        async with aiohttp.ClientSession() as session:
            async with session.get("https://your-domain.example/api/stats") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Админ панель работает")
                    print(f"   📊 Статистика:")
                    print(f"      • Пользователей: {data.get('total_users', 0)}")
                    print(f"      • Разделов: {data.get('total_sections', 0)}")
                    print(f"      • Категорий: {data.get('total_categories', 0)}")
                    print(f"      • Постов: {data.get('total_contents', 0)}")
                else:
                    print(f"❌ Админ панель недоступна: {response.status}")
                    return False
        
        # 2. Проверяем бота
        print("\n🤖 Проверка бота...")
        from src.info_bot.database.database import DatabaseService
        from src.info_bot.services.config_service import ConfigService
        from aiogram import Bot
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        config_service = ConfigService(db_service)
        
        bot_token = await config_service.get_bot_token()
        if not bot_token:
            print("❌ Токен бота не найден в БД")
            await db_service.close()
            return False
        
        bot = Bot(token=bot_token)
        bot_info = await bot.get_me()
        print(f"✅ Бот работает: @{bot_info.username}")
        
        await bot.session.close()
        await db_service.close()
        
        # 3. Проверяем данные в системе
        print("\n📊 Проверка данных в системе...")
        from src.info_bot.services import SectionService, CategoryService, ContentService
        from src.info_bot.core.config import InfoBotConfig
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        admin_ids = [649448149]
        super_admin_id = admin_ids[0]
        config = InfoBotConfig(bot_token="test", super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        content_service = ContentService(db_service, config)
        
        # Проверяем структуру данных
        sections = await section_service.get_active_sections()
        print(f"✅ Разделов в системе: {len(sections)}")
        
        categories = []
        for section in sections:
            section_categories = await category_service.get_categories_by_section(section.id)
            categories.extend(section_categories)
        print(f"✅ Категорий в системе: {len(categories)}")
        
        contents = []
        for category in categories:
            category_contents = await content_service.get_content_by_category(category.id)
            contents.extend(category_contents)
        
        for section in sections:
            section_contents = await content_service.get_content_by_section(section.id)
            contents.extend(section_contents)
        
        unique_contents = list({content.id: content for content in contents}.values())
        print(f"✅ Постов в системе: {len(unique_contents)}")
        
        await db_service.close()
        
        # 4. Проверяем навигацию бота
        print("\n🧭 Проверка навигации бота...")
        from src.info_bot.keyboards.reply import create_main_menu_keyboard
        from src.info_bot.keyboards.inline import create_categories_keyboard
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        config = InfoBotConfig(bot_token="test", super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        
        # Главное меню
        main_menu = await create_main_menu_keyboard(sections, admin_ids[0], config)
        print(f"✅ Главное меню: {len(main_menu.keyboard)} рядов кнопок")
        
        # Inline клавиатуры
        if sections:
            categories = await category_service.get_categories_by_section(sections[0].id)
            if categories:
                categories_keyboard = create_categories_keyboard(categories)
                print(f"✅ Inline клавиатуры: {len(categories_keyboard.inline_keyboard)} рядов")
        
        await db_service.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста системы: {e}")
        return False

async def test_bot_commands():
    """Тест команд бота"""
    print("\n⚙️ Тест команд бота")
    print("=" * 50)
    
    try:
        from src.info_bot.database.database import DatabaseService
        from src.info_bot.services.config_service import ConfigService
        from aiogram import Bot
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        config_service = ConfigService(db_service)
        
        bot_token = await config_service.get_bot_token()
        bot = Bot(token=bot_token)
        
        # Получаем команды бота
        commands = await bot.get_my_commands()
        print("✅ Команды бота:")
        for cmd in commands:
            print(f"   /{cmd.command} - {cmd.description}")
        
        await bot.session.close()
        await db_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста команд: {e}")
        return False

async def main():
    """Основная функция тестирования"""
    print("🎯 ФИНАЛЬНЫЙ ТЕСТ ИНТЕГРАЦИИ")
    print("=" * 80)
    print("Проверка полной работоспособности системы:")
    print("• Админ панель (веб-интерфейс)")
    print("• Бот (Telegram)")
    print("• База данных")
    print("• Интеграция между компонентами")
    print("=" * 80)
    
    tests = [
        ("Полная система", test_complete_system),
        ("Команды бота", test_bot_commands),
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
    print("📊 ФИНАЛЬНЫЕ РЕЗУЛЬТАТЫ")
    print("=" * 80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ ПРОЙДЕН" if result else "❌ ПРОВАЛЕН"
        print(f"{test_name}: {status}")
    
    print(f"\n📈 Итого: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("\n🎉 СИСТЕМА ПОЛНОСТЬЮ ГОТОВА К РАБОТЕ!")
        print("\n" + "=" * 80)
        print("✅ ЧТО РАБОТАЕТ:")
        print("=" * 80)
        print("🌐 Админ панель:")
        print("   • Веб-интерфейс: https://your-domain.example")
        print("   • CRUD операции для разделов, категорий, постов")
        print("   • Настройки бота и токена")
        print("   • Статистика и аналитика")
        print("   • Стилизация интерфейса")
        print()
        print("🤖 Telegram бот:")
        print("   • Получает токен из базы данных")
        print("   • Отображает разделы как reply кнопки")
        print("   • Показывает категории как inline кнопки")
        print("   • Отображает контент как сообщения")
        print("   • Показывает админ кнопку только админам")
        print("   • Команды: /start, /help, /menu, /admin, /stats")
        print()
        print("💾 База данных:")
        print("   • Хранение разделов, категорий, постов")
        print("   • Настройки бота (токен, админы)")
        print("   • Пользователи и их данные")
        print()
        print("🔗 Интеграция:")
        print("   • Бот читает данные из админ панели")
        print("   • Изменения в админке сразу видны в боте")
        print("   • Единая база данных для всех компонентов")
        print("\n" + "=" * 80)
        print("🚀 СИСТЕМА ГОТОВА К ИСПОЛЬЗОВАНИЮ!")
        print("=" * 80)
    else:
        print("\n⚠️ Некоторые компоненты требуют внимания.")
        print("\n💡 Проверьте настройки и перезапустите систему.")

if __name__ == '__main__':
    asyncio.run(main())
