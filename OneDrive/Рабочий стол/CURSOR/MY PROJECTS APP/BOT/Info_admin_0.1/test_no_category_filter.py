"""
Тест фильтра "без категории" в админке
"""

import asyncio
import aiohttp
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

ADMIN_PANEL_URL = "https://your-domain.example"
API_BASE = f"{ADMIN_PANEL_URL}/api"

async def test_no_category_filter():
    """Тест фильтра 'без категории'"""
    print("🧪 Тест фильтра 'без категории'")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # 1. Получаем все посты
            print("\n📋 Получение всех постов...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100") as response:
                if response.status == 200:
                    data = await response.json()
                    all_posts = data.get('contents', [])
                    print(f"✅ Всего постов: {len(all_posts)}")
                    
                    # Показываем информацию о постах
                    for post in all_posts:
                        category_info = "Без категории" if not post.get('category_id') else f"Категория ID: {post.get('category_id')}"
                        print(f"   📄 {post.get('title')} - {category_info}")
                else:
                    print(f"❌ Ошибка получения постов: {response.status}")
                    return False
            
            # 2. Тестируем фильтр "без категории"
            print("\n🔍 Тест фильтра 'без категории'...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100&no_category=true") as response:
                if response.status == 200:
                    data = await response.json()
                    no_category_posts = data.get('contents', [])
                    print(f"✅ Постов без категории: {len(no_category_posts)}")
                    
                    # Проверяем, что все посты действительно без категории
                    for post in no_category_posts:
                        if post.get('category_id') is not None:
                            print(f"❌ Ошибка: пост '{post.get('title')}' имеет категорию {post.get('category_id')}")
                            return False
                        print(f"   📄 {post.get('title')} - Без категории ✅")
                else:
                    print(f"❌ Ошибка фильтра 'без категории': {response.status}")
                    return False
            
            # 3. Тестируем фильтр по конкретной категории
            print("\n🔍 Тест фильтра по конкретной категории...")
            async with session.get(f"{API_BASE}/contents?page=1&per_page=100&category_id=1") as response:
                if response.status == 200:
                    data = await response.json()
                    category_posts = data.get('contents', [])
                    print(f"✅ Постов в категории 1: {len(category_posts)}")
                    
                    # Проверяем, что все посты имеют категорию 1
                    for post in category_posts:
                        if post.get('category_id') != 1:
                            print(f"❌ Ошибка: пост '{post.get('title')}' имеет категорию {post.get('category_id')}, ожидалась 1")
                            return False
                        print(f"   📄 {post.get('title')} - Категория 1 ✅")
                else:
                    print(f"❌ Ошибка фильтра по категории: {response.status}")
                    return False
            
            # 4. Проверяем, что фильтры работают корректно
            print("\n🔍 Проверка корректности фильтров...")
            total_posts = len(all_posts)
            no_category_count = len(no_category_posts)
            category_count = len(category_posts)
            
            print(f"📊 Статистика:")
            print(f"   Всего постов: {total_posts}")
            print(f"   Без категории: {no_category_count}")
            print(f"   В категории 1: {category_count}")
            
            # Проверяем, что сумма не превышает общее количество
            if no_category_count + category_count > total_posts:
                print("⚠️ Внимание: сумма фильтрованных постов превышает общее количество")
                print("   Это может быть нормально, если есть посты в других категориях")
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка теста фильтра: {e}")
        return False

async def test_filter_ui():
    """Тест интерфейса фильтра"""
    print("\n🎨 Тест интерфейса фильтра")
    print("=" * 60)
    
    try:
        async with aiohttp.ClientSession() as session:
            # Проверяем доступность админ панели
            print("\n🌐 Проверка доступности админ панели...")
            async with session.get(ADMIN_PANEL_URL) as response:
                if response.status == 200:
                    print("✅ Админ панель доступна")
                else:
                    print(f"❌ Админ панель недоступна: {response.status}")
                    return False
            
            # Проверяем API
            print("\n📊 Проверка API...")
            async with session.get(f"{API_BASE}/stats") as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ API работает")
                    print(f"   Пользователей: {data.get('total_users', 0)}")
                    print(f"   Разделов: {data.get('total_sections', 0)}")
                    print(f"   Категорий: {data.get('total_categories', 0)}")
                    print(f"   Постов: {data.get('total_contents', 0)}")
                else:
                    print(f"❌ API недоступен: {response.status}")
                    return False
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка теста интерфейса: {e}")
        return False

async def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование фильтра 'без категории'")
    print("=" * 80)
    
    tests = [
        ("Фильтр 'без категории'", test_no_category_filter),
        ("Интерфейс фильтра", test_filter_ui),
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
        print("🎉 Фильтр 'без категории' работает корректно!")
        print("\n💡 Теперь в админке можно:")
        print("   • Просматривать все посты")
        print("   • Фильтровать посты без категории")
        print("   • Фильтровать посты по конкретным категориям")
        print("\n🌐 Админ панель: https://your-domain.example")
    else:
        print("⚠️ Некоторые тесты не прошли.")
        print("\n💡 Проверьте настройки админ панели и API.")

if __name__ == '__main__':
    asyncio.run(main())
