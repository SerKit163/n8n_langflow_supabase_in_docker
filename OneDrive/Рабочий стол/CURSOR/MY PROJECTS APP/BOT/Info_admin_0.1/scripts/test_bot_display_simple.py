#!/usr/bin/env python3
"""
Упрощенный тестовый скрипт для проверки вывода разделов, категорий, подкатегорий, постов и избранного
Использует прямой доступ к базе данных через SQLite
"""

import sqlite3
import json
from pathlib import Path


def test_database():
    """Прямой тест базы данных через SQLite"""
    db_path = Path(__file__).parent.parent / "info_bot.db"
    
    if not db_path.exists():
        print(f"❌ База данных не найдена: {db_path}")
        return
    
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ ВЫВОДА БОТА")
    print("="*60)
    
    # 1. Тест разделов
    print("\n" + "="*60)
    print("ТЕСТ: Вывод разделов")
    print("="*60)
    cursor.execute("SELECT id, title, emoji, button_emoji, is_active, order_index FROM sections WHERE is_active = 1 ORDER BY order_index, created_at")
    sections = cursor.fetchall()
    print(f"\n✅ Найдено активных разделов: {len(sections)}")
    for section in sections:
        print(f"  - ID: {section['id']} | {section['emoji'] or ''} {section['title']} | Активен: {section['is_active']}")
    
    if not sections:
        print("❌ Нет активных разделов")
        conn.close()
        return
    
    # 2. Тест категорий первого раздела
    first_section_id = sections[0]['id']
    print("\n" + "="*60)
    print(f"ТЕСТ: Вывод категорий для раздела ID={first_section_id}")
    print("="*60)
    
    cursor.execute("""
        SELECT id, title, emoji, parent_id, is_active, order_index 
        FROM categories 
        WHERE section_id = ? AND (parent_id IS NULL OR parent_id = 0) AND is_active = 1 
        ORDER BY order_index, created_at
        LIMIT 10
    """, (first_section_id,))
    categories = cursor.fetchall()
    
    print(f"\n✅ Найдено корневых категорий: {len(categories)}")
    for cat in categories:
        print(f"  - ID: {cat['id']} | {cat['emoji'] or ''} {cat['title']} | Родитель: {cat['parent_id']} | Активна: {cat['is_active']}")
    
    # Подсчет общего количества для пагинации
    cursor.execute("""
        SELECT COUNT(*) as total 
        FROM categories 
        WHERE section_id = ? AND (parent_id IS NULL OR parent_id = 0) AND is_active = 1
    """, (first_section_id,))
    total_categories = cursor.fetchone()['total']
    print(f"\n📄 Всего корневых категорий: {total_categories} (пагинация: 10 на страницу, страниц: {(total_categories + 9) // 10})")
    
    # 3. Тест подкатегорий первой категории
    if categories:
        first_category_id = categories[0]['id']
        print("\n" + "="*60)
        print(f"ТЕСТ: Вывод подкатегорий для категории ID={first_category_id}")
        print("="*60)
        
        cursor.execute("""
            SELECT id, title, emoji, parent_id, is_active, order_index 
            FROM categories 
            WHERE parent_id = ? AND is_active = 1 
            ORDER BY order_index, created_at
        """, (first_category_id,))
        subcategories = cursor.fetchall()
        
        print(f"\n✅ Найдено подкатегорий: {len(subcategories)}")
        for subcat in subcategories:
            print(f"  - ID: {subcat['id']} | {subcat['emoji'] or ''} {subcat['title']} | Родитель: {subcat['parent_id']} | Активна: {subcat['is_active']}")
    
    # 4. Тест постов без категории для первого раздела
    print("\n" + "="*60)
    print(f"ТЕСТ: Вывод постов без категории для раздела ID={first_section_id}")
    print("="*60)
    
    cursor.execute("""
        SELECT id, title, category_id, is_active, order_index 
        FROM contents 
        WHERE section_id = ? AND (category_id IS NULL OR category_id = 0) AND is_active = 1 
        ORDER BY order_index, created_at
        LIMIT 5
    """, (first_section_id,))
    contents_no_cat = cursor.fetchall()
    
    print(f"\n✅ Найдено постов без категории (первая страница, 5 шт): {len(contents_no_cat)}")
    for content in contents_no_cat:
        print(f"  - ID: {content['id']} | {content['title']} | Категория: {content['category_id'] or 'Нет'}")
    
    # Подсчет общего количества для пагинации
    cursor.execute("""
        SELECT COUNT(*) as total 
        FROM contents 
        WHERE section_id = ? AND (category_id IS NULL OR category_id = 0) AND is_active = 1
    """, (first_section_id,))
    total_no_cat = cursor.fetchone()['total']
    print(f"\n📄 Всего постов без категории: {total_no_cat} (пагинация: 5 на страницу, страниц: {(total_no_cat + 4) // 5})")
    
    # 5. Тест постов категории
    if categories:
        first_category_id = categories[0]['id']
        print("\n" + "="*60)
        print(f"ТЕСТ: Вывод постов для категории ID={first_category_id}")
        print("="*60)
        
        cursor.execute("""
            SELECT id, title, section_id, category_id, is_active 
            FROM contents 
            WHERE category_id = ? AND is_active = 1 
            ORDER BY order_index, created_at
        """, (first_category_id,))
        contents_cat = cursor.fetchall()
        
        print(f"\n✅ Найдено постов в категории: {len(contents_cat)}")
        for content in contents_cat:
            print(f"  - ID: {content['id']} | {content['title']} | Раздел: {content['section_id']}")
    
    # 6. Тест избранного
    print("\n" + "="*60)
    print("ТЕСТ: Вывод избранного")
    print("="*60)
    
    # Получаем первого пользователя для теста
    cursor.execute("SELECT id, telegram_id FROM users LIMIT 1")
    user = cursor.fetchone()
    
    if user:
        user_id = user['telegram_id']
        cursor.execute("""
            SELECT c.id, c.title, f.user_id 
            FROM favorites f
            JOIN contents c ON f.content_id = c.id
            WHERE f.user_id = ?
            ORDER BY f.created_at DESC
        """, (user_id,))
        favorites = cursor.fetchall()
        
        print(f"\n✅ Найдено избранных постов для пользователя {user_id}: {len(favorites)}")
        for fav in favorites:
            print(f"  - {fav['title']} (ID: {fav['id']})")
    else:
        print("\n❌ Нет пользователей в базе")
    
    conn.close()
    
    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_database()

