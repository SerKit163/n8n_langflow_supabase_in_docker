"""
Тест работы бота в Telegram
"""

import asyncio
import aiohttp
import logging
from aiogram import Bot
from aiogram.types import BotCommand

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_bot_connection():
    """Тест подключения к боту"""
    print("🤖 Тест подключения к боту")
    print("=" * 50)
    
    try:
        # Получаем токен из переменных окружения
        import os
        bot_token = os.getenv("TELEGRAM_TOKEN")
        
        if not bot_token:
            print("❌ Токен бота не найден в переменных окружения")
            return False
        
        print(f"✅ Токен найден: {bot_token[:10]}...")
        
        # Создаем экземпляр бота
        bot = Bot(token=bot_token)
        
        # Получаем информацию о боте
        print("\n📋 Получение информации о боте...")
        bot_info = await bot.get_me()
        print(f"✅ Бот: @{bot_info.username} ({bot_info.first_name})")
        print(f"   ID: {bot_info.id}")
        print(f"   Может присоединяться к группам: {bot_info.can_join_groups}")
        print(f"   Может читать сообщения группы: {bot_info.can_read_all_group_messages}")
        print(f"   Поддерживает inline запросы: {bot_info.supports_inline_queries}")
        
        # Проверяем команды бота
        print("\n⚙️ Проверка команд бота...")
        commands = await bot.get_my_commands()
        if commands:
            print("✅ Команды бота:")
            for cmd in commands:
                print(f"   /{cmd.command} - {cmd.description}")
        else:
            print("⚠️ У бота нет настроенных команд")
        
        # Проверяем веб-хук (если настроен)
        print("\n🔗 Проверка веб-хука...")
        webhook_info = await bot.get_webhook_info()
        if webhook_info.url:
            print(f"✅ Веб-хук настроен: {webhook_info.url}")
            print(f"   Ожидает обновления: {webhook_info.pending_update_count}")
        else:
            print("✅ Веб-хук не настроен (используется polling)")
        
        await bot.session.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка подключения к боту: {e}")
        return False

async def test_bot_webhook():
    """Тест веб-хука бота"""
    print("\n🌐 Тест веб-хука бота")
    print("=" * 50)
    
    try:
        import os
        bot_token = os.getenv("TELEGRAM_TOKEN")
        
        if not bot_token:
            print("❌ Токен бота не найден")
            return False
        
        bot = Bot(token=bot_token)
        
        # Удаляем веб-хук (если есть)
        print("🗑️ Удаление существующего веб-хука...")
        result = await bot.delete_webhook(drop_pending_updates=True)
        if result:
            print("✅ Веб-хук удален")
        else:
            print("⚠️ Веб-хук не был настроен")
        
        await bot.session.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка работы с веб-хуком: {e}")
        return False

async def test_admin_panel_integration():
    """Тест интеграции с админ панелью"""
    print("\n🔗 Тест интеграции с админ панелью")
    print("=" * 50)
    
    try:
        async with aiohttp.ClientSession() as session:
            # Проверяем доступность админ панели
            print("🌐 Проверка доступности админ панели...")
            async with session.get("https://your-domain.example") as response:
                if response.status == 200:
                    print("✅ Админ панель доступна")
                else:
                    print(f"❌ Админ панель недоступна: {response.status}")
                    return False
            
            # Проверяем API админ панели
            print("\n📊 Проверка API админ панели...")
            async with session.get("https://your-domain.example/api/stats") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ API админ панели работает")
                    print(f"   Пользователей: {data.get('total_users', 0)}")
                    print(f"   Разделов: {data.get('total_sections', 0)}")
                    print(f"   Категорий: {data.get('total_categories', 0)}")
                    print(f"   Постов: {data.get('total_contents', 0)}")
                else:
                    print(f"❌ API админ панели недоступен: {response.status}")
                    return False
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка интеграции с админ панелью: {e}")
        return False

async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование работы бота в Telegram")
    print("=" * 80)
    
    tests = [
        ("Подключение к боту", test_bot_connection),
        ("Веб-хук бота", test_bot_webhook),
        ("Интеграция с админ панелью", test_admin_panel_integration),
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
        print("🎉 Бот готов к работе!")
        print("\n💡 Для тестирования отправьте боту команду /start")
        print("🌐 Админ панель: https://your-domain.example")
    else:
        print("⚠️ Некоторые компоненты требуют внимания.")
        print("\n💡 Проверьте настройки бота и админ панели.")

if __name__ == '__main__':
    asyncio.run(main())
