"""
Тест полной системы: бот + веб-панель + Mini App
"""

import asyncio
import aiohttp
import json


async def test_complete_system():
    """Тестирование полной системы"""
    print("🧪 Тестирование полной системы Info Bot")
    print("=" * 60)
    
    # Тест веб-сервера
    print("\n🌐 Тест веб-сервера (порт 8084)...")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://your-domain.example/api/stats") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Веб-сервер работает")
                    print(f"   👥 Пользователи: {data.get('users', {}).get('total', 0)}")
                    print(f"   📝 Контент: {data.get('content', {}).get('total', 0)}")
                    print(f"   📂 Разделы: {data.get('sections', {}).get('total', 0)}")
                else:
                    print(f"❌ Веб-сервер не отвечает: {response.status}")
    except Exception as e:
        print(f"❌ Ошибка подключения к веб-серверу: {e}")
    
    # Тест Mini App
    print("\n📱 Тест Mini App (порт 8083)...")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://mini-app.example") as response:
                if response.status == 200:
                    print("✅ Mini App работает")
                else:
                    print(f"❌ Mini App не отвечает: {response.status}")
    except Exception as e:
        print(f"❌ Ошибка подключения к Mini App: {e}")
    
    print("\n" + "=" * 60)
    print("📋 Инструкции по тестированию:")
    print("=" * 60)
    print("1. Отправьте боту команду: /start")
    print("2. Если вы админ (ID: 649448149), увидите кнопку '⚙️ Админ панель'")
    print("3. Нажмите '⚙️ Админ панель'")
    print("4. В админ панели доступны:")
    print("   📂 Управление разделами")
    print("   📊 Статистика")
    print("   🌐 Веб-панель (откроется в браузере)")
    print("   📱 Mini App (откроется мобильное приложение)")
    print("   ⚙️ Настройки")
    print("\n🎯 Ожидаемый результат:")
    print("✅ Админ панель открывается в боте")
    print("✅ Веб-панель открывается по ссылке (https://admin.example)")
    print("✅ Mini App открывается по ссылке (https://mini-app.example)")
    print("✅ Все функции работают корректно")
    print("✅ Изменения синхронизируются между всеми компонентами")
    print("\n🔧 Если что-то не работает:")
    print("1. Проверьте, что все сервисы запущены")
    print("2. Убедитесь, что порты 8082 и 8083 свободны")
    print("3. Проверьте логи в консоли")


if __name__ == '__main__':
    asyncio.run(test_complete_system())
