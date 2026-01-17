"""
Скрипт для создания .env файла
"""

import os
import shutil

def create_env_file():
    """Создание .env файла из примера"""
    
    if os.path.exists('.env'):
        print("❌ Файл .env уже существует!")
        response = input("🔄 Перезаписать существующий файл? (y/N): ")
        if response.lower() != 'y':
            print("⏹️ Отменено")
            return
    
    if not os.path.exists('env.example'):
        print("❌ Файл env.example не найден!")
        return
    
    # Копирование файла
    try:
        shutil.copy('env.example', '.env')
        print("✅ Файл .env создан успешно!")
        print("📝 Не забудьте заполнить переменные окружения:")
        print("   - TELEGRAM_TOKEN (получите у @BotFather)")
        print("   - ADMIN_TELEGRAM_IDS (ваш Telegram ID)")
        print("")
        print("🔧 Для получения токена бота:")
        print("   1. Найдите @BotFather в Telegram")
        print("   2. Отправьте /newbot")
        print("   3. Следуйте инструкциям")
        print("   4. Скопируйте токен в .env файл")
        print("")
        print("🆔 Для получения вашего Telegram ID:")
        print("   1. Найдите @userinfobot в Telegram")
        print("   2. Отправьте /start")
        print("   3. Скопируйте ваш ID в .env файл")
        
    except Exception as e:
        print(f"❌ Ошибка создания .env файла: {e}")

if __name__ == '__main__':
    create_env_file()
