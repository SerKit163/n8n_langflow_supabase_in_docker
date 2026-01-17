"""
Тест интеграции админ панели с ботом
"""

import asyncio
import aiohttp
import json


async def test_admin_integration():
    """Тестирование интеграции админ панели"""
    print("🧪 Тестирование интеграции админ панели с ботом")
    print("=" * 60)
    
    # Тест веб-сервера
    print("\n🌐 Тест веб-сервера...")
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
    
    # Тест API разделов
    print("\n📂 Тест API разделов...")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://your-domain.example/api/sections") as response:
                if response.status == 200:
                    data = await response.json()
                    sections = data.get('sections', [])
                    print(f"✅ API разделов работает: {len(sections)} разделов")
                    for section in sections:
                        status = "✅" if section.get('is_active') else "❌"
                        print(f"   {status} {section.get('emoji', '📂')} {section.get('title')}")
                else:
                    print(f"❌ API разделов не работает: {response.status}")
    except Exception as e:
        print(f"❌ Ошибка API разделов: {e}")
    
    print("\n" + "=" * 60)
    print("📋 Инструкции по тестированию:")
    print("=" * 60)
    print("1. Отправьте боту команду: /admin_panel")
    print("2. Или нажмите кнопку '⚙️ Админ панель' в главном меню")
    print("3. В админ панели нажмите '🌐 Веб-панель'")
    print("4. Откроется браузер с адресом: https://your-domain.example")
    print("5. В веб-панели можете управлять разделами")
    print("\n🎯 Ожидаемый результат:")
    print("✅ Админ панель открывается в боте")
    print("✅ Веб-панель открывается по ссылке")
    print("✅ Все функции работают корректно")
    print("✅ Изменения синхронизируются с ботом")


if __name__ == '__main__':
    asyncio.run(test_admin_integration())
