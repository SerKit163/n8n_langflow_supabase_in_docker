"""
Тест создания поста в админке и проверка отображения
"""

import asyncio
import aiohttp
import json
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

ADMIN_PANEL_URL = "https://your-domain.example"
API_BASE = f"{ADMIN_PANEL_URL}/api"

async def test_post_creation():
    """Тест создания поста и проверка отображения"""
    print("🧪 Тест создания поста в админке")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # 1. Получаем список постов до создания
            print("\n📋 Получение списка постов до создания...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100") as response:
                if response.status == 200:
                    data = await response.json()
                    posts_before = data.get('contents', [])
                    print(f"✅ Найдено постов до создания: {len(posts_before)}")
                    
                    for post in posts_before:
                        print(f"   📄 {post.get('title', 'Без названия')} (ID: {post.get('id')})")
                else:
                    print(f"❌ Ошибка получения постов: {response.status}")
                    return False
            
            # 2. Получаем список разделов для создания поста
            print("\n📂 Получение списка разделов...")
            async with session.get(f"{API_BASE}/sections?page=1&per_page=100&include_inactive=true") as response:
                if response.status == 200:
                    data = await response.json()
                    sections = data.get('sections', [])
                    if not sections:
                        print("❌ Нет разделов для создания поста")
                        return False
                    
                    section = sections[0]
                    print(f"✅ Выбран раздел: {section.get('title')} (ID: {section.get('id')})")
                else:
                    print(f"❌ Ошибка получения разделов: {response.status}")
                    return False
            
            # 3. Получаем список категорий для раздела
            print("\n📁 Получение списка категорий...")
            async with session.get(f"{API_BASE}/categories?page=1&per_page=100&section_id={section['id']}&include_inactive=true") as response:
                if response.status == 200:
                    data = await response.json()
                    categories = data.get('categories', [])
                    category_id = categories[0]['id'] if categories else None
                    if categories:
                        print(f"✅ Выбрана категория: {categories[0].get('title')} (ID: {categories[0].get('id')})")
                    else:
                        print("ℹ️ Категории не найдены, пост будет создан без категории")
                else:
                    print(f"❌ Ошибка получения категорий: {response.status}")
                    return False
            
            # 4. Создаем новый пост
            print("\n📝 Создание нового поста...")
            post_data = {
                "section_id": section['id'],
                "category_id": category_id,
                "title": "Тестовый пост для проверки",
                "text": "Это тестовый пост, созданный для проверки автоматического обновления списка в админке.",
                "photo_file_id": "",
                "video_file_id": "",
                "document_file_id": "",
                "button_text": "",
                "button_url": "",
                "button_callback": "",
                "order_index": 0,
                "is_active": True,
                "show_favorites_button": True
            }
            
            async with session.post(f"{API_BASE}/contents", json=post_data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Пост создан успешно!")
                    print(f"   📄 Название: {result.get('content', {}).get('title', 'Неизвестно')}")
                    print(f"   🆔 ID: {result.get('content', {}).get('id', 'Неизвестно')}")
                    created_post_id = result.get('content', {}).get('id')
                else:
                    error_text = await response.text()
                    print(f"❌ Ошибка создания поста: {response.status}")
                    print(f"   Ошибка: {error_text}")
                    return False
            
            # 5. Получаем список постов после создания
            print("\n📋 Получение списка постов после создания...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100") as response:
                if response.status == 200:
                    data = await response.json()
                    posts_after = data.get('contents', [])
                    print(f"✅ Найдено постов после создания: {len(posts_after)}")
                    
                    # Проверяем, что пост появился в списке
                    created_post_found = False
                    for post in posts_after:
                        if post.get('id') == created_post_id:
                            created_post_found = True
                            print(f"   ✅ Созданный пост найден в списке: {post.get('title')}")
                            break
                    
                    if not created_post_found:
                        print(f"❌ Созданный пост (ID: {created_post_id}) не найден в списке!")
                        return False
                    
                    # Проверяем, что количество постов увеличилось
                    if len(posts_after) <= len(posts_before):
                        print(f"❌ Количество постов не увеличилось! Было: {len(posts_before)}, стало: {len(posts_after)}")
                        return False
                    
                    print(f"✅ Количество постов увеличилось с {len(posts_before)} до {len(posts_after)}")
                    
                else:
                    print(f"❌ Ошибка получения постов после создания: {response.status}")
                    return False
            
            # 6. Проверяем статистику
            print("\n📊 Проверка статистики...")
            async with session.get(f"{API_BASE}/stats") as response:
                if response.status == 200:
                    stats = await response.json()
                    print(f"✅ Статистика обновлена:")
                    print(f"   📄 Всего постов: {stats.get('contents', 0)}")
                    print(f"   👥 Пользователей: {stats.get('users', 0)}")
                    print(f"   📂 Разделов: {stats.get('sections', 0)}")
                else:
                    print(f"❌ Ошибка получения статистики: {response.status}")
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка теста: {e}")
        return False

async def test_other_crud_operations():
    """Тест других CRUD операций"""
    print("\n🧪 Тест других CRUD операций")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # Тест создания раздела
            print("\n📂 Тест создания раздела...")
            section_data = {
                "title": "Тестовый раздел",
                "description": "Раздел для тестирования",
                "emoji": "🧪",
                "button_text": "Тестовый раздел",
                "button_emoji": "🧪",
                "is_active": True,
                "show_in_menu": True
            }
            
            async with session.post(f"{API_BASE}/sections", json=section_data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Раздел создан: {result.get('section', {}).get('title')}")
                    section_id = result.get('section', {}).get('id')
                else:
                    print(f"❌ Ошибка создания раздела: {response.status}")
                    return False
            
            # Тест создания категории
            print("\n📁 Тест создания категории...")
            category_data = {
                "section_id": section_id,
                "title": "Тестовая категория",
                "description": "Категория для тестирования",
                "emoji": "🔬",
                "is_active": True
            }
            
            async with session.post(f"{API_BASE}/categories", json=category_data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Категория создана: {result.get('category', {}).get('title')}")
                else:
                    print(f"❌ Ошибка создания категории: {response.status}")
                    return False
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка теста CRUD операций: {e}")
        return False

async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование создания поста и CRUD операций")
    print("=" * 80)
    
    tests = [
        ("Создание поста", test_post_creation),
        ("CRUD операции", test_other_crud_operations),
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
        print("🎉 Все тесты пройдены! Создание поста работает корректно!")
        print("\n💡 Теперь посты должны автоматически появляться в списке после создания.")
    else:
        print("⚠️ Некоторые тесты провалены. Проверьте функциональность.")
        print("\n💡 Убедитесь что:")
        print("   1. Веб-админка запущена: https://your-domain.example")
        print("   2. API работает корректно")
        print("   3. База данных доступна")

if __name__ == '__main__':
    asyncio.run(main())
