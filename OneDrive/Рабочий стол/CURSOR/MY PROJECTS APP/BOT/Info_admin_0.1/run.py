"""
Скрипт для быстрого запуска Info Bot
"""

import os
import sys
import asyncio
import subprocess
from pathlib import Path


def check_requirements():
    """Проверка установленных зависимостей"""
    try:
        import aiogram
        import flet
        import sqlalchemy
        import fastapi
        print("✅ Все зависимости установлены")
        return True
    except ImportError as e:
        print(f"❌ Отсутствует зависимость: {e}")
        print("📦 Установите зависимости: pip install -r requirements.txt")
        return False


def check_env_file():
    """Проверка файла .env"""
    if not os.path.exists('.env'):
        print("❌ Файл .env не найден")
        print("🔧 Создайте файл .env: python create_env.py")
        return False
    
    # Проверка обязательных переменных
    from dotenv import load_dotenv
    load_dotenv()
    
    required_vars = ['TELEGRAM_TOKEN', 'ADMIN_TELEGRAM_IDS']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Отсутствуют переменные окружения: {', '.join(missing_vars)}")
        print("📝 Заполните файл .env")
        return False
    
    print("✅ Файл .env настроен корректно")
    return True


def check_database():
    """Проверка базы данных"""
    if not os.path.exists('info_bot.db'):
        print("❌ База данных не инициализирована")
        print("🗄️ Инициализируйте БД: python init_db.py")
        return False
    
    print("✅ База данных готова")
    return True


def create_directories():
    """Создание необходимых директорий"""
    directories = ['logs', 'data']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    print("✅ Директории созданы")


async def main():
    """Основная функция"""
    print("🚀 Info Bot - Проверка готовности к запуску")
    print("=" * 50)
    
    # Создание директорий
    create_directories()
    
    # Проверки
    checks = [
        ("Зависимости", check_requirements),
        ("Конфигурация", check_env_file),
        ("База данных", check_database),
    ]
    
    all_passed = True
    for check_name, check_func in checks:
        print(f"\n🔍 Проверка {check_name}...")
        if not check_func():
            all_passed = False
    
    print("\n" + "=" * 50)
    
    if all_passed:
        print("✅ Все проверки пройдены!")
        print("🚀 Запуск бота...")
        
        # Запуск основного файла
        try:
            import main
            await main.main()
        except KeyboardInterrupt:
            print("\n⏹️ Бот остановлен пользователем")
        except Exception as e:
            print(f"\n❌ Ошибка запуска: {e}")
    else:
        print("❌ Не все проверки пройдены!")
        print("🔧 Исправьте ошибки и попробуйте снова")
        
        # Предложение быстрого исправления
        print("\n🛠️ Быстрое исправление:")
        if not os.path.exists('.env'):
            print("   python create_env.py")
        if not os.path.exists('info_bot.db'):
            print("   python init_db.py")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 До свидания!")
    except Exception as e:
        print(f"\n💥 Критическая ошибка: {e}")
        sys.exit(1)
