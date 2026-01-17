#!/usr/bin/env python3
"""
Тестовый скрипт для проверки вывода разделов, категорий, подкатегорий, постов и избранного
"""

import asyncio
import os
import sys
from pathlib import Path

# Добавляем корневую директорию проекта в путь
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

# Теперь можем использовать обычные импорты
from info_bot.database.database import DatabaseService
from info_bot.services.section_service import SectionService
from info_bot.services.category_service import CategoryService
from info_bot.services.content_service import ContentService
from info_bot.services.favorite_service import FavoriteService
from info_bot.core.config import InfoBotConfig


async def test_sections():
    """Тест вывода разделов"""
    print("\n" + "="*60)
    print("ТЕСТ: Вывод разделов")
    print("="*60)
    
    db = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    await db.initialize()
    
    config = InfoBotConfig(
        bot_token="test",
        super_admin_id=649448149,
        admin_telegram_ids=[649448149]
    )
    
    section_service = SectionService(db, config)
    sections = await section_service.get_active_sections()
    
    print(f"\n✅ Найдено активных разделов: {len(sections)}")
    for section in sections:
        print(f"  - ID: {section.id} | {section.emoji or ''} {section.title} | Активен: {section.is_active}")
    
    await db.close()
    return sections


async def test_categories(section_id: int = None):
    """Тест вывода категорий"""
    print("\n" + "="*60)
    print("ТЕСТ: Вывод категорий")
    print("="*60)
    
    db = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    await db.initialize()
    
    config = InfoBotConfig(
        bot_token="test",
        super_admin_id=649448149,
        admin_telegram_ids=[649448149]
    )
    
    category_service = CategoryService(db, config)
    
    if section_id:
        # Тест корневых категорий раздела
        categories = await category_service.get_root_categories(section_id)
        print(f"\n✅ Найдено корневых категорий для раздела {section_id}: {len(categories)}")
        for cat in categories:
            print(f"  - ID: {cat.id} | {cat.emoji or ''} {cat.title} | Родитель: {cat.parent_id} | Активна: {cat.is_active}")
        
        # Тест пагинации категорий
        print(f"\n📄 Тест пагинации категорий (10 на страницу):")
        for page in [1, 2]:
            cats_page, total = await category_service.get_root_categories_paginated(
                section_id, page=page, per_page=10
            )
            print(f"  Страница {page}: {len(cats_page)} категорий из {total}")
            for cat in cats_page:
                print(f"    - {cat.emoji or ''} {cat.title}")
    else:
        # Тест всех категорий
        sections = await SectionService(db, config).get_active_sections()
        for section in sections:
            categories = await category_service.get_root_categories(section.id)
            print(f"\nРаздел '{section.title}' (ID: {section.id}): {len(categories)} категорий")
    
    await db.close()
    return categories if section_id else []


async def test_subcategories(category_id: int):
    """Тест вывода подкатегорий"""
    print("\n" + "="*60)
    print("ТЕСТ: Вывод подкатегорий")
    print("="*60)
    
    db = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    await db.initialize()
    
    config = InfoBotConfig(
        bot_token="test",
        super_admin_id=649448149,
        admin_telegram_ids=[649448149]
    )
    
    category_service = CategoryService(db, config)
    category = await category_service.get_category_by_id(category_id)
    
    if not category:
        print(f"❌ Категория {category_id} не найдена")
        await db.close()
        return []
    
    print(f"📁 Родительская категория: {category.title} (ID: {category_id})")
    
    subcategories = await category_service.get_child_categories(category_id)
    print(f"\n✅ Найдено подкатегорий: {len(subcategories)}")
    for subcat in subcategories:
        print(f"  - ID: {subcat.id} | {subcat.emoji or ''} {subcat.title} | Родитель: {subcat.parent_id} | Активна: {subcat.is_active}")
    
    await db.close()
    return subcategories


async def test_posts(section_id: int = None, category_id: int = None, no_category: bool = False):
    """Тест вывода постов"""
    print("\n" + "="*60)
    print("ТЕСТ: Вывод постов")
    print("="*60)
    
    db = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    await db.initialize()
    
    config = InfoBotConfig(
        bot_token="test",
        super_admin_id=649448149,
        admin_telegram_ids=[649448149]
    )
    
    content_service = ContentService(db, config)
    
    if no_category and section_id:
        # Тест постов без категории
        print(f"\n📄 Тест постов без категории для раздела {section_id} (пагинация 5 на страницу):")
        for page in [1, 2]:
            contents_page, total = await content_service.get_content_by_section_paginated(
                section_id, page=page, per_page=5, no_category=True
            )
            print(f"  Страница {page}: {len(contents_page)} постов из {total}")
            for content in contents_page:
                print(f"    - {content.title} (ID: {content.id}, Категория: {content.category_id})")
    elif category_id:
        # Тест постов категории
        contents = await content_service.get_content_by_category(category_id)
        print(f"\n✅ Найдено постов в категории {category_id}: {len(contents)}")
        for content in contents:
            print(f"  - {content.title} (ID: {content.id}, Раздел: {content.section_id})")
    elif section_id:
        # Тест всех постов раздела
        contents = await content_service.get_content_by_section(section_id)
        print(f"\n✅ Найдено постов в разделе {section_id}: {len(contents)}")
        for content in contents:
            print(f"  - {content.title} (ID: {content.id}, Категория: {content.category_id or 'Нет'})")
    
    await db.close()
    return contents if category_id or section_id else []


async def test_favorites(user_id: int = 649448149):
    """Тест вывода избранного"""
    print("\n" + "="*60)
    print("ТЕСТ: Вывод избранного")
    print("="*60)
    
    db = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    await db.initialize()
    
    config = InfoBotConfig(
        bot_token="test",
        super_admin_id=649448149,
        admin_telegram_ids=[649448149]
    )
    
    favorite_service = FavoriteService(db, config)
    favorites = await favorite_service.get_user_favorites(user_id)
    
    print(f"\n✅ Найдено избранных постов для пользователя {user_id}: {len(favorites)}")
    for fav in favorites:
        content = fav if hasattr(fav, 'title') else None
        if content:
            print(f"  - {content.title} (ID: {content.id})")
        else:
            print(f"  - Избранное ID: {fav.id if hasattr(fav, 'id') else 'N/A'}")
    
    await db.close()
    return favorites


async def main():
    """Главная функция тестирования"""
    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ ВЫВОДА БОТА")
    print("="*60)
    
    # 1. Тест разделов
    sections = await test_sections()
    
    if sections:
        # 2. Тест категорий первого раздела
        first_section = sections[0]
        categories = await test_categories(first_section.id)
        
        if categories:
            # 3. Тест подкатегорий первой категории
            first_category = categories[0]
            await test_subcategories(first_category.id)
            
            # 4. Тест постов первой категории
            await test_posts(category_id=first_category.id)
        
        # 5. Тест постов без категории для первого раздела
        await test_posts(section_id=first_section.id, no_category=True)
    
    # 6. Тест избранного
    await test_favorites()
    
    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

