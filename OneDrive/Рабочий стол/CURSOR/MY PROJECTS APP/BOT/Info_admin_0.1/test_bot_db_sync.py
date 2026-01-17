"""
Тест синхронизации и запуска бота с конфигурацией из базы данных
"""

import asyncio
import logging
import aiohttp
from dotenv import load_dotenv

from src.info_bot.database.database import DatabaseService
from src.info_bot.services.config_service import ConfigService
from src.info_bot.database.models import BotSettings, Admin

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_database_config():
    """Тест загрузки конфигурации из базы данных"""
    print("🧪 Тест загрузки конфигурации из базы данных")
    print("=" * 60)
    
    try:
        # Создание сервиса базы данных
        database_url = "sqlite+aiosqlite:///./info_bot.db"
        db_service = DatabaseService(database_url=database_url)
        await db_service.initialize()
        
        # Создание сервиса конфигурации
        config_service = ConfigService(db_service)
        await config_service.initialize()
        
        # Тест получения токена бота
        print("\n🔑 Тест получения токена бота...")
        bot_token = await config_service.get_bot_token()
        if bot_token:
            print(f"✅ Токен бота найден: {'*' * 20}...{bot_token[-10:]}")
        else:
            print("❌ Токен бота не найден в БД")
            return False
        
        # Тест получения ID админов
        print("\n👥 Тест получения ID админов...")
        admin_ids = await config_service.get_admin_ids()
        if admin_ids:
            print(f"✅ ID админов найдены: {admin_ids}")
        else:
            print("❌ ID админов не найдены в БД")
            return False
        
        # Тест получения информации о конфигурации
        print("\n📊 Тест получения информации о конфигурации...")
        print(f"✅ Информация о конфигурации:")
        print(f"   🔑 Токен настроен: {bot_token is not None}")
        print(f"   👥 Количество админов: {len(admin_ids)}")
        print(f"   📝 ID админов: {admin_ids}")
        
        await db_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста конфигурации БД: {e}")
        return False


async def test_web_admin_sync():
    """Тест синхронизации с веб-админкой"""
    print("\n🌐 Тест синхронизации с веб-админкой")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # Тест API конфигурации
            print("\n📋 Тест API конфигурации...")
            async with session.get("https://your-domain.example/api/settings/config/info") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ API конфигурации работает")
                    print(f"   🔑 Токен настроен: {data.get('bot_token_configured', False)}")
                    print(f"   👥 Админов: {data.get('admin_count', 0)}")
                    print(f"   📝 Редакторов: {data.get('editor_count', 0)}")
                else:
                    print(f"❌ API конфигурации не работает: {response.status}")
                    return False
            
            # Тест API токена
            print("\n🔑 Тест API токена...")
            async with session.get("https://your-domain.example/api/settings/config/token") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ API токена работает")
                    if data.get('token'):
                        print(f"   🔑 Токен: {'*' * 20}...{data['token'][-10:]}")
                    else:
                        print("   ⚠️ Токен не настроен")
                else:
                    print(f"❌ API токена не работает: {response.status}")
                    return False
            
            # Тест API админов
            print("\n👥 Тест API админов...")
            async with session.get("https://your-domain.example/api/settings/config/admins") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ API админов работает")
                    admins = data.get('admins', [])
                    print(f"   👥 Найдено админов: {len(admins)}")
                    for admin in admins:
                        status = "✅" if admin.get('is_active') else "❌"
                        print(f"   {status} {admin.get('telegram_id')} - {admin.get('role')}")
                else:
                    print(f"❌ API админов не работает: {response.status}")
                    return False
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста веб-админки: {e}")
        return False


async def test_bot_validation():
    """Тест валидации бота"""
    print("\n🤖 Тест валидации бота")
    print("=" * 60)
    
    try:
        # Получаем токен из БД
        database_url = "sqlite+aiosqlite:///./info_bot.db"
        db_service = DatabaseService(database_url=database_url)
        await db_service.initialize()
        
        config_service = ConfigService(db_service)
        await config_service.initialize()
        
        bot_token = await config_service.get_bot_token()
        if not bot_token:
            print("❌ Токен бота не найден в БД")
            return False
        
        # Валидация токена
        print("\n🔍 Валидация токена бота...")
        from aiogram import Bot
        from aiogram.exceptions import TelegramBadRequest
        
        try:
            bot = Bot(token=bot_token)
            bot_info = await bot.get_me()
            print(f"✅ Токен валиден: @{bot_info.username} ({bot_info.first_name})")
            await bot.session.close()
            return True
        except TelegramBadRequest as e:
            print(f"❌ Токен недействителен: {e}")
            return False
        except Exception as e:
            print(f"❌ Ошибка валидации: {e}")
            return False
        finally:
            await db_service.close()
        
    except Exception as e:
        print(f"❌ Ошибка теста валидации: {e}")
        return False


async def test_bot_startup():
    """Тест запуска бота с конфигурацией из БД"""
    print("\n🚀 Тест запуска бота с конфигурацией из БД")
    print("=" * 60)
    
    try:
        # Импортируем функцию загрузки конфигурации
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        
        from main_db import load_config_from_db
        
        print("\n📋 Загрузка конфигурации из БД...")
        bot_token, admin_ids = await load_config_from_db()
        
        print(f"✅ Конфигурация загружена:")
        print(f"   🔑 Токен: {'*' * 20}...{bot_token[-10:]}")
        print(f"   👥 Админы: {admin_ids}")
        
        # Тест создания конфигурации
        print("\n⚙️ Тест создания конфигурации бота...")
        from src.info_bot.core.config import InfoBotConfig, DatabaseConfig, MiniAppConfig, SecurityConfig
        
        # Используем первый админа как super admin
        super_admin_id = admin_ids[0] if admin_ids else 0
        
        config = InfoBotConfig(
            bot_token=bot_token,
            super_admin_id=super_admin_id,
            admin_telegram_ids=admin_ids,
            database=DatabaseConfig(url="sqlite+aiosqlite:///./info_bot.db"),
            mini_app=MiniAppConfig(),
            security=SecurityConfig()
        )
        
        print("✅ Конфигурация бота создана успешно")
        print(f"   🗄️ База данных: {config.database.url}")
        print(f"   👥 Всего админов: {len(config.get_all_admin_ids())}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка теста запуска: {e}")
        return False


async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование синхронизации и запуска бота с конфигурацией из БД")
    print("=" * 80)
    
    tests = [
        ("Конфигурация из БД", test_database_config),
        ("Синхронизация с веб-админкой", test_web_admin_sync),
        ("Валидация бота", test_bot_validation),
        ("Запуск бота", test_bot_startup),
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
        print("🎉 Все тесты пройдены! Бот готов к запуску с конфигурацией из БД!")
        print("\n🚀 Для запуска бота используйте: python main_db.py")
    else:
        print("⚠️ Некоторые тесты провалены. Проверьте конфигурацию.")
        print("\n💡 Убедитесь что:")
        print("   1. Веб-админка запущена: https://your-domain.example")
        print("   2. Токен бота настроен в веб-админке")
        print("   3. Админы добавлены в веб-админке")
        print("   4. База данных доступна")


if __name__ == '__main__':
    asyncio.run(main())
