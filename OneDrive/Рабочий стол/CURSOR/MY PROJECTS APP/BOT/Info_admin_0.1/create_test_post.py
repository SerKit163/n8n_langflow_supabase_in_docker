"""
Создание тестового поста без категории
"""

import asyncio
import aiohttp
import json
import os

async def create_post_without_category():
    """Создание поста без категории"""
    print("📝 Создание поста без категории...")
    
    post_data = {
        "section_id": 1,
        "title": "Пост без категории",
        "text": "Это тестовый пост без категории для проверки фильтра.",
        "is_active": True
    }
    
    try:
        api_base_url = os.getenv("API_BASE_URL", "").strip()
        public_admin_url = os.getenv("PUBLIC_ADMIN_URL", "").strip()
        if not api_base_url:
            api_base_url = f"{public_admin_url.rstrip('/')}/api" if public_admin_url else ""
        if not api_base_url:
            print("❌ Укажите API_BASE_URL или PUBLIC_ADMIN_URL")
            return False
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{api_base_url}/contents",
                json=post_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Пост создан: {result.get('content', {}).get('title')}")
                    return True
                else:
                    error_text = await response.text()
                    print(f"❌ Ошибка создания поста: {response.status}")
                    print(f"   Ошибка: {error_text}")
                    return False
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

async def main():
    """Основная функция"""
    print("🧪 Создание тестового поста без категории")
    print("=" * 50)
    
    success = await create_post_without_category()
    
    if success:
        print("\n✅ Пост успешно создан!")
        print("💡 Теперь можно протестировать фильтр 'без категории'")
    else:
        print("\n❌ Не удалось создать пост")

if __name__ == '__main__':
    asyncio.run(main())
