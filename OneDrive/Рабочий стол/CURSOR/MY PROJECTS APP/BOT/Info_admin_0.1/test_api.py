"""
Тест API админ панели
"""

import asyncio
import aiohttp
import json


async def test_api():
    """Тестирование API админ панели"""
    base_url = "https://api.example"
    
    async with aiohttp.ClientSession() as session:
        print("🧪 Тестирование API админ панели")
        print("=" * 50)
        
        # Тест статистики
        print("\n📊 Тест статистики...")
        try:
            async with session.get(f"{base_url}/api/stats") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Статистика получена:")
                    print(f"   👥 Пользователи: {data.get('users', {}).get('total', 0)}")
                    print(f"   📝 Контент: {data.get('content', {}).get('total', 0)}")
                    print(f"   📂 Разделы: {data.get('sections', {}).get('total', 0)}")
                    print(f"   👀 Просмотры: {data.get('analytics', {}).get('total_views', 0)}")
                else:
                    print(f"❌ Ошибка получения статистики: {response.status}")
        except Exception as e:
            print(f"❌ Ошибка теста статистики: {e}")
        
        # Тест разделов
        print("\n📂 Тест разделов...")
        try:
            async with session.get(f"{base_url}/api/sections") as response:
                if response.status == 200:
                    data = await response.json()
                    sections = data.get('sections', [])
                    print(f"✅ Разделы получены: {len(sections)}")
                    for section in sections:
                        status = "✅" if section.get('is_active') else "❌"
                        print(f"   {status} {section.get('emoji', '📂')} {section.get('title')} ({section.get('content_count', 0)} контента)")
                else:
                    print(f"❌ Ошибка получения разделов: {response.status}")
        except Exception as e:
            print(f"❌ Ошибка теста разделов: {e}")
        
        # Тест создания раздела
        print("\n➕ Тест создания раздела...")
        try:
            new_section = {
                "title": "Тестовый раздел",
                "description": "Раздел для тестирования API",
                "emoji": "🧪"
            }
            async with session.post(f"{base_url}/api/sections", json=new_section) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('success'):
                        section_id = data.get('section', {}).get('id')
                        print(f"✅ Раздел создан с ID: {section_id}")
                        
                        # Тест обновления раздела
                        print("\n✏️ Тест обновления раздела...")
                        update_data = {"title": "Обновленный тестовый раздел"}
                        async with session.put(f"{base_url}/api/sections/{section_id}", json=update_data) as update_response:
                            if update_response.status == 200:
                                update_result = await update_response.json()
                                if update_result.get('success'):
                                    print("✅ Раздел обновлен успешно")
                                else:
                                    print(f"❌ Ошибка обновления: {update_result.get('error')}")
                            else:
                                print(f"❌ Ошибка обновления раздела: {update_response.status}")
                        
                        # Тест удаления раздела
                        print("\n🗑️ Тест удаления раздела...")
                        async with session.delete(f"{base_url}/api/sections/{section_id}") as delete_response:
                            if delete_response.status == 200:
                                delete_result = await delete_response.json()
                                if delete_result.get('success'):
                                    print("✅ Раздел удален успешно")
                                else:
                                    print(f"❌ Ошибка удаления: {delete_result.get('error')}")
                            else:
                                print(f"❌ Ошибка удаления раздела: {delete_response.status}")
                    else:
                        print(f"❌ Ошибка создания раздела: {data.get('error')}")
                else:
                    print(f"❌ Ошибка создания раздела: {response.status}")
        except Exception as e:
            print(f"❌ Ошибка теста создания раздела: {e}")
        
        # Тест пользователей
        print("\n👥 Тест пользователей...")
        try:
            async with session.get(f"{base_url}/api/users?limit=5") as response:
                if response.status == 200:
                    data = await response.json()
                    users = data.get('users', [])
                    print(f"✅ Пользователи получены: {len(users)}")
                    for user in users:
                        username = user.get('username', 'Без username')
                        print(f"   👤 {user.get('first_name')} (@{username})")
                else:
                    print(f"❌ Ошибка получения пользователей: {response.status}")
        except Exception as e:
            print(f"❌ Ошибка теста пользователей: {e}")
        
        print("\n" + "=" * 50)
        print("🎉 Тестирование API завершено!")


if __name__ == '__main__':
    asyncio.run(test_api())
