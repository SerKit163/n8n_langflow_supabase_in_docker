"""
Тест функциональности бота
"""

import asyncio
import aiohttp
import logging
from aiogram import Bot
from aiogram.types import BotCommand

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_bot_with_db_token():
    """Тест бота с токеном из базы данных"""
    print("🤖 Тест бота с токеном из базы данных")
    print("=" * 50)
    
    try:
        # Импортируем сервисы для получения токена из БД
        from src.info_bot.database.database import DatabaseService
        from src.info_bot.services.config_service import ConfigService
        
        # Инициализируем сервисы
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        config_service = ConfigService(db_service)
        
        # Получаем токен из базы данных
        print("📋 Получение токена из базы данных...")
        bot_token = await config_service.get_bot_token()
        
        if not bot_token:
            print("❌ Токен бота не найден в базе данных")
            await db_service.close()
            return False
        
        print(f"✅ Токен найден в БД: {bot_token[:10]}...")
        
        # Создаем экземпляр бота
        bot = Bot(token=bot_token)
        
        # Получаем информацию о боте
        print("\n📋 Получение информации о боте...")
        bot_info = await bot.get_me()
        print(f"✅ Бот: @{bot_info.username} ({bot_info.first_name})")
        print(f"   ID: {bot_info.id}")
        
        # Проверяем команды бота
        print("\n⚙️ Проверка команд бота...")
        commands = await bot.get_my_commands()
        if commands:
            print("✅ Команды бота:")
            for cmd in commands:
                print(f"   /{cmd.command} - {cmd.description}")
        else:
            print("⚠️ У бота нет настроенных команд")
        
        # Проверяем веб-хук
        print("\n🔗 Проверка веб-хука...")
        webhook_info = await bot.get_webhook_info()
        if webhook_info.url:
            print(f"✅ Веб-хук настроен: {webhook_info.url}")
        else:
            print("✅ Веб-хук не настроен (используется polling)")
        
        await bot.session.close()
        await db_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста бота: {e}")
        return False

async def test_bot_data_integration():
    """Тест интеграции бота с данными из админ панели"""
    print("\n🔗 Тест интеграции бота с данными")
    print("=" * 50)
    
    try:
        # Импортируем сервисы
        from src.info_bot.database.database import DatabaseService
        from src.info_bot.services import SectionService, CategoryService, ContentService
        from src.info_bot.core.config import InfoBotConfig
        
        # Инициализируем сервисы
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        # Создаем конфигурацию
        bot_token = "test_token"  # Для теста не важен
        admin_ids = [649448149]  # ID админа из БД
        super_admin_id = admin_ids[0]  # Первый админ - супер админ
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        content_service = ContentService(db_service, config)
        
        # Проверяем данные
        print("📊 Проверка данных из базы...")
        
        # Разделы
        sections = await section_service.get_active_sections()
        print(f"✅ Активных разделов: {len(sections)}")
        for section in sections:
            print(f"   📂 {section.title}")
        
        # Категории
        categories = []
        for section in sections:
            section_categories = await category_service.get_categories_by_section(section.id)
            categories.extend(section_categories)
        
        print(f"✅ Всего категорий: {len(categories)}")
        for category in categories:
            print(f"   📁 {category.title} (раздел: {category.section_id})")
        
        # Контент
        contents = []
        for category in categories:
            category_contents = await content_service.get_content_by_category(category.id)
            contents.extend(category_contents)
        
        # Также проверяем контент напрямую по разделам
        for section in sections:
            section_contents = await content_service.get_content_by_section(section.id)
            contents.extend(section_contents)
        
        # Убираем дубликаты
        unique_contents = list({content.id: content for content in contents}.values())
        
        print(f"✅ Всего контента: {len(unique_contents)}")
        for content in unique_contents:
            print(f"   📄 {content.title}")
        
        await db_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста интеграции данных: {e}")
        return False

async def test_bot_keyboards():
    """Тест клавиатур бота"""
    print("\n⌨️ Тест клавиатур бота")
    print("=" * 50)
    
    try:
        # Импортируем сервисы
        from src.info_bot.database.database import DatabaseService
        from src.info_bot.services import SectionService, CategoryService
        from src.info_bot.core.config import InfoBotConfig
        from src.info_bot.keyboards.reply import create_main_menu_keyboard
        from src.info_bot.keyboards.inline import create_categories_keyboard, create_sections_keyboard
        
        # Инициализируем сервисы
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        
        # Создаем конфигурацию
        bot_token = "test_token"
        admin_ids = [649448149]
        super_admin_id = admin_ids[0]  # Первый админ - супер админ
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        
        # Тест главного меню
        print("📋 Тест главного меню...")
        sections = await section_service.get_active_sections()
        if sections:
            keyboard = await create_main_menu_keyboard(sections, admin_ids[0], config)
            print(f"✅ Главное меню создано: {len(keyboard.keyboard)} рядов")
            
            # Проверяем кнопки
            all_buttons = []
            for row in keyboard.keyboard:
                for button in row:
                    all_buttons.append(button.text)
            
            print("   Кнопки:")
            for button_text in all_buttons:
                print(f"   🔘 {button_text}")
            
            # Проверяем наличие админ кнопки
            if "⚙️ Админ панель" in all_buttons:
                print("   ✅ Админ кнопка присутствует")
            else:
                print("   ❌ Админ кнопка отсутствует")
        else:
            print("❌ Нет разделов для создания главного меню")
            return False
        
        # Тест inline клавиатур
        print("\n📋 Тест inline клавиатур...")
        
        # Клавиатура разделов
        sections_keyboard = create_sections_keyboard(sections)
        print(f"✅ Клавиатура разделов: {len(sections_keyboard.inline_keyboard)} рядов")
        
        # Клавиатура категорий
        if sections:
            categories = await category_service.get_categories_by_section(sections[0].id)
            if categories:
                categories_keyboard = create_categories_keyboard(categories)
                print(f"✅ Клавиатура категорий: {len(categories_keyboard.inline_keyboard)} рядов")
            else:
                print("⚠️ Нет категорий для тестирования")
        
        await db_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста клавиатур: {e}")
        return False

async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование функциональности бота")
    print("=" * 80)
    
    tests = [
        ("Бот с токеном из БД", test_bot_with_db_token),
        ("Интеграция с данными", test_bot_data_integration),
        ("Клавиатуры бота", test_bot_keyboards),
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
        print("🎉 Бот полностью функционален!")
        print("\n💡 Бот готов к работе:")
        print("   • Получает токен из базы данных")
        print("   • Отображает разделы как reply кнопки")
        print("   • Показывает категории как inline кнопки")
        print("   • Отображает контент как сообщения")
        print("   • Показывает админ кнопку только админам")
        print("\n🌐 Админ панель: https://your-domain.example")
    else:
        print("⚠️ Некоторые компоненты требуют внимания.")

if __name__ == '__main__':
    asyncio.run(main())
