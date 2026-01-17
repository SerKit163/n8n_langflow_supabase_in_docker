#!/usr/bin/env python3
"""
Тест всех CRUD операций для проверки работы системы
"""

import requests
import json
import time

API_BASE = "https://your-domain.example/api"

def test_sections_crud():
    """Тест CRUD операций для разделов"""
    print("🔍 Тестируем CRUD для разделов...")
    
    # Создание раздела
    import time
    timestamp = int(time.time())
    section_data = {
        "title": f"Тестовый раздел {timestamp}",
        "description": "Описание тестового раздела",
        "emoji": "📁",
        "is_active": True
    }
    
    response = requests.post(f"{API_BASE}/sections", json=section_data)
    print(f"Создание раздела: {response.status_code}")
    if response.status_code == 200:
        section = response.json()
        print(f"Response: {section}")
        section_id = section["id"]
        print(f"✅ Раздел создан с ID: {section_id}")
        
        # Чтение раздела
        response = requests.get(f"{API_BASE}/sections/{section_id}")
        print(f"Чтение раздела: {response.status_code}")
        
        # Обновление раздела
        update_data = {"title": "Обновленный раздел"}
        response = requests.put(f"{API_BASE}/sections/{section_id}", json=update_data)
        print(f"Обновление раздела: {response.status_code}")
        
        # Удаление раздела
        response = requests.delete(f"{API_BASE}/sections/{section_id}")
        print(f"Удаление раздела: {response.status_code}")
        
        return section_id
    else:
        print(f"❌ Ошибка создания раздела: {response.text}")
        return None

def test_categories_crud():
    """Тест CRUD операций для категорий"""
    print("\n🔍 Тестируем CRUD для категорий...")
    
    # Сначала создаем раздел
    import time
    timestamp = int(time.time())
    section_data = {
        "title": f"Раздел для категорий {timestamp}",
        "description": "Раздел для тестирования категорий",
        "emoji": "📁",
        "is_active": True
    }
    
    response = requests.post(f"{API_BASE}/sections", json=section_data)
    if response.status_code != 200:
        print(f"❌ Не удалось создать раздел: {response.text}")
        return None
    
    section_id = response.json()["id"]
    print(f"✅ Раздел создан с ID: {section_id}")
    
    # Создание категории
    category_data = {
        "section_id": section_id,
        "title": "Тестовая категория",
        "description": "Описание тестовой категории",
        "emoji": "📄",
        "is_active": True
    }
    
    response = requests.post(f"{API_BASE}/categories", json=category_data)
    print(f"Создание категории: {response.status_code}")
    if response.status_code == 200:
        category = response.json()
        print(f"Category response: {category}")
        category_id = category["category"]["id"]
        print(f"✅ Категория создана с ID: {category_id}")
        
        # Чтение категории
        response = requests.get(f"{API_BASE}/categories/{category_id}")
        print(f"Чтение категории: {response.status_code}")
        
        # Обновление категории
        update_data = {"title": "Обновленная категория"}
        response = requests.put(f"{API_BASE}/categories/{category_id}", json=update_data)
        print(f"Обновление категории: {response.status_code}")
        
        # Удаление категории
        response = requests.delete(f"{API_BASE}/categories/{category_id}")
        print(f"Удаление категории: {response.status_code}")
        
        # Удаляем раздел
        requests.delete(f"{API_BASE}/sections/{section_id}")
        
        return category_id
    else:
        print(f"❌ Ошибка создания категории: {response.text}")
        # Удаляем раздел
        requests.delete(f"{API_BASE}/sections/{section_id}")
        return None

def test_contents_crud():
    """Тест CRUD операций для контента"""
    print("\n🔍 Тестируем CRUD для контента...")
    
    # Сначала создаем раздел
    import time
    timestamp = int(time.time())
    section_data = {
        "title": f"Раздел для контента {timestamp}",
        "description": "Раздел для тестирования контента",
        "emoji": "📁",
        "is_active": True
    }
    
    response = requests.post(f"{API_BASE}/sections", json=section_data)
    if response.status_code != 200:
        print(f"❌ Не удалось создать раздел: {response.text}")
        return None
    
    section_id = response.json()["id"]
    print(f"✅ Раздел создан с ID: {section_id}")
    
    # Создание контента
    content_data = {
        "section_id": section_id,
        "title": "Тестовый пост",
        "text": "Это тестовый пост для проверки CRUD операций",
        "is_active": True,
        "show_favorites_button": True
    }
    
    response = requests.post(f"{API_BASE}/contents", json=content_data)
    print(f"Создание контента: {response.status_code}")
    if response.status_code == 200:
        content = response.json()
        print(f"Content response: {content}")
        content_id = content["content"]["id"]
        print(f"✅ Контент создан с ID: {content_id}")
        
        # Чтение контента
        response = requests.get(f"{API_BASE}/contents/{content_id}")
        print(f"Чтение контента: {response.status_code}")
        
        # Обновление контента
        update_data = {"title": "Обновленный пост"}
        response = requests.put(f"{API_BASE}/contents/{content_id}", json=update_data)
        print(f"Обновление контента: {response.status_code}")
        
        # Удаление контента
        response = requests.delete(f"{API_BASE}/contents/{content_id}")
        print(f"Удаление контента: {response.status_code}")
        
        # Удаляем раздел
        requests.delete(f"{API_BASE}/sections/{section_id}")
        
        return content_id
    else:
        print(f"❌ Ошибка создания контента: {response.text}")
        print(f"Response: {response.text}")
        # Удаляем раздел
        requests.delete(f"{API_BASE}/sections/{section_id}")
        return None

def test_admins_crud():
    """Тест CRUD операций для администраторов"""
    print("\n🔍 Тестируем CRUD для администраторов...")
    
    # Создание администратора
    admin_data = {
        "telegram_id": 123456789,
        "username": "test_admin",
        "first_name": "Test",
        "last_name": "Admin",
        "role": "admin"
    }
    
    response = requests.post(f"{API_BASE}/settings/admins", json=admin_data)
    print(f"Создание администратора: {response.status_code}")
    if response.status_code == 200:
        admin = response.json()
        print(f"Admin response: {admin}")
        print(f"✅ Администратор создан успешно")
        
        # Чтение администраторов
        response = requests.get(f"{API_BASE}/settings/admins")
        print(f"Чтение администраторов: {response.status_code}")
        
        # Получаем ID созданного админа из списка
        if response.status_code == 200:
            admins_list = response.json()
            print(f"Admins list: {admins_list}")
            if "admins" in admins_list and len(admins_list["admins"]) > 0:
                admin_id = admins_list["admins"][-1]["id"]  # Берем последнего созданного
                print(f"Found admin ID: {admin_id}")
                
                # Обновление администратора
                update_data = {"first_name": "Updated"}
                response = requests.put(f"{API_BASE}/settings/admins/{admin_id}", json=update_data)
                print(f"Обновление администратора: {response.status_code}")
                
                # Удаление администратора
                response = requests.delete(f"{API_BASE}/settings/admins/{admin_id}")
                print(f"Удаление администратора: {response.status_code}")
                
                return admin_id
        
        return None
    else:
        print(f"❌ Ошибка создания администратора: {response.text}")
        return None

def main():
    """Основная функция тестирования"""
    print("🚀 Запуск тестирования всех CRUD операций...")
    print("=" * 50)
    
    # Ждем запуска сервера
    print("⏳ Ожидание запуска сервера...")
    time.sleep(2)
    
    # Тестируем все CRUD операции
    test_sections_crud()
    test_categories_crud()
    test_contents_crud()
    test_admins_crud()
    
    print("\n" + "=" * 50)
    print("✅ Тестирование завершено!")

if __name__ == "__main__":
    main()
