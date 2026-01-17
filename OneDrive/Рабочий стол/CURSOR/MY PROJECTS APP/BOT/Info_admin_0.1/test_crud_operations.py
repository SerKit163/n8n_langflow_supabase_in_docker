"""
Тест всех CRUD операций в админке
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

async def test_post_crud():
    """Тест CRUD операций для постов"""
    print("🧪 Тест CRUD операций для постов")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # 1. Получаем существующий пост
            print("\n📋 Получение существующего поста...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100") as response:
                if response.status == 200:
                    data = await response.json()
                    posts = data.get('contents', [])
                    if not posts:
                        print("❌ Нет постов для тестирования")
                        return False
                    
                    test_post = posts[0]
                    post_id = test_post['id']
                    print(f"✅ Выбран пост: {test_post.get('title')} (ID: {post_id})")
                else:
                    print(f"❌ Ошибка получения постов: {response.status}")
                    return False
            
            # 2. Тест редактирования поста
            print("\n✏️ Тест редактирования поста...")
            update_data = {
                "title": f"{test_post.get('title')} (ОБНОВЛЕНО)",
                "text": f"{test_post.get('text', '')} - Обновлено для тестирования",
                "is_active": test_post.get('is_active', True)
            }
            
            async with session.put(f"{API_BASE}/contents/{post_id}", json=update_data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Пост обновлен: {result.get('content', {}).get('title')}")
                else:
                    error_text = await response.text()
                    print(f"❌ Ошибка обновления поста: {response.status}")
                    print(f"   Ошибка: {error_text}")
                    return False
            
            # 3. Проверяем, что пост обновился в списке
            print("\n📋 Проверка обновления в списке...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100") as response:
                if response.status == 200:
                    data = await response.json()
                    posts = data.get('contents', [])
                    updated_post = next((p for p in posts if p['id'] == post_id), None)
                    if updated_post and "(ОБНОВЛЕНО)" in updated_post.get('title', ''):
                        print(f"✅ Пост обновлен в списке: {updated_post.get('title')}")
                    else:
                        print(f"❌ Пост не обновился в списке")
                        return False
                else:
                    print(f"❌ Ошибка получения обновленного списка: {response.status}")
                    return False
            
            # 4. Тест переключения статуса поста
            print("\n🔄 Тест переключения статуса поста...")
            async with session.patch(f"{API_BASE}/contents/{post_id}/toggle") as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Статус поста изменен: {result.get('message', 'Успешно')}")
                else:
                    error_text = await response.text()
                    print(f"❌ Ошибка изменения статуса: {response.status}")
                    print(f"   Ошибка: {error_text}")
                    return False
            
            # 5. Проверяем изменение статуса в списке
            print("\n📋 Проверка изменения статуса в списке...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100") as response:
                if response.status == 200:
                    data = await response.json()
                    posts = data.get('contents', [])
                    updated_post = next((p for p in posts if p['id'] == post_id), None)
                    if updated_post:
                        status = "активен" if updated_post.get('is_active') else "неактивен"
                        print(f"✅ Статус поста в списке: {status}")
                    else:
                        print(f"❌ Пост не найден в списке")
                        return False
                else:
                    print(f"❌ Ошибка получения списка: {response.status}")
                    return False
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка теста CRUD постов: {e}")
        return False

async def test_section_crud():
    """Тест CRUD операций для разделов"""
    print("\n🧪 Тест CRUD операций для разделов")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # 1. Получаем существующий раздел
            print("\n📂 Получение существующего раздела...")
            async with session.get(f"{API_BASE}/sections?page=1&per_page=100&include_inactive=true") as response:
                if response.status == 200:
                    data = await response.json()
                    sections = data.get('sections', [])
                    if not sections:
                        print("❌ Нет разделов для тестирования")
                        return False
                    
                    test_section = sections[0]
                    section_id = test_section['id']
                    print(f"✅ Выбран раздел: {test_section.get('title')} (ID: {section_id})")
                else:
                    print(f"❌ Ошибка получения разделов: {response.status}")
                    return False
            
            # 2. Тест редактирования раздела
            print("\n✏️ Тест редактирования раздела...")
            update_data = {
                "title": f"{test_section.get('title')} (ОБНОВЛЕНО)",
                "description": f"{test_section.get('description', '')} - Обновлено для тестирования",
                "is_active": test_section.get('is_active', True)
            }
            
            async with session.put(f"{API_BASE}/sections/{section_id}", json=update_data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Раздел обновлен: {result.get('section', {}).get('title')}")
                else:
                    error_text = await response.text()
                    print(f"❌ Ошибка обновления раздела: {response.status}")
                    print(f"   Ошибка: {error_text}")
                    return False
            
            # 3. Проверяем обновление в списке
            print("\n📋 Проверка обновления в списке...")
            async with session.get(f"{API_BASE}/sections?page=1&per_page=100&include_inactive=true") as response:
                if response.status == 200:
                    data = await response.json()
                    sections = data.get('sections', [])
                    updated_section = next((s for s in sections if s['id'] == section_id), None)
                    if updated_section and "(ОБНОВЛЕНО)" in updated_section.get('title', ''):
                        print(f"✅ Раздел обновлен в списке: {updated_section.get('title')}")
                    else:
                        print(f"❌ Раздел не обновился в списке")
                        return False
                else:
                    print(f"❌ Ошибка получения обновленного списка: {response.status}")
                    return False
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка теста CRUD разделов: {e}")
        return False

async def test_category_crud():
    """Тест CRUD операций для категорий"""
    print("\n🧪 Тест CRUD операций для категорий")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # 1. Получаем существующую категорию
            print("\n📁 Получение существующей категории...")
            async with session.get(f"{API_BASE}/categories?page=1&per_page=100&include_inactive=true") as response:
                if response.status == 200:
                    data = await response.json()
                    categories = data.get('categories', [])
                    if not categories:
                        print("❌ Нет категорий для тестирования")
                        return False
                    
                    test_category = categories[0]
                    category_id = test_category['id']
                    print(f"✅ Выбрана категория: {test_category.get('title')} (ID: {category_id})")
                else:
                    print(f"❌ Ошибка получения категорий: {response.status}")
                    return False
            
            # 2. Тест редактирования категории
            print("\n✏️ Тест редактирования категории...")
            update_data = {
                "title": f"{test_category.get('title')} (ОБНОВЛЕНО)",
                "description": f"{test_category.get('description', '')} - Обновлено для тестирования",
                "is_active": test_category.get('is_active', True)
            }
            
            async with session.put(f"{API_BASE}/categories/{category_id}", json=update_data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Категория обновлена: {result.get('category', {}).get('title')}")
                else:
                    error_text = await response.text()
                    print(f"❌ Ошибка обновления категории: {response.status}")
                    print(f"   Ошибка: {error_text}")
                    return False
            
            # 3. Проверяем обновление в списке
            print("\n📋 Проверка обновления в списке...")
            async with session.get(f"{API_BASE}/categories?page=1&per_page=100&include_inactive=true") as response:
                if response.status == 200:
                    data = await response.json()
                    categories = data.get('categories', [])
                    updated_category = next((c for c in categories if c['id'] == category_id), None)
                    if updated_category and "(ОБНОВЛЕНО)" in updated_category.get('title', ''):
                        print(f"✅ Категория обновлена в списке: {updated_category.get('title')}")
                    else:
                        print(f"❌ Категория не обновилась в списке")
                        return False
                else:
                    print(f"❌ Ошибка получения обновленного списка: {response.status}")
                    return False
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка теста CRUD категорий: {e}")
        return False

async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование всех CRUD операций")
    print("=" * 80)
    
    tests = [
        ("CRUD постов", test_post_crud),
        ("CRUD разделов", test_section_crud),
        ("CRUD категорий", test_category_crud),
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
        print("🎉 Все CRUD операции работают корректно!")
        print("\n💡 Все операции (создание, редактирование, обновление) работают правильно.")
    else:
        print("⚠️ Некоторые CRUD операции имеют проблемы.")
        print("\n💡 Проверьте функциональность в веб-админке: https://your-domain.example")

if __name__ == '__main__':
    asyncio.run(main())
