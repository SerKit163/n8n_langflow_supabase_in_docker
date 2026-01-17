"""
Тест разделов в боте
"""

import asyncio
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)

async def test_sections():
    """Тест разделов"""
    print("🧪 Тест разделов в боте")
    print("=" * 50)
    
    print("📋 Инструкции:")
    print("1. Отправьте боту команду: /start")
    print("2. Попробуйте нажать кнопки разделов:")
    print("   - '🏢 О нас'")
    print("   - '⚙️ Услуги'")
    print("   - '📞 Контакты'")
    print("   - '🎨 Портфолио'")
    
    print("\n🎯 Ожидаемый результат:")
    print("✅ Кнопки разделов открывают контент")
    print("✅ Показывается название раздела")
    print("✅ Показывается контент раздела")
    print("✅ Нет ошибок '❌ Ошибка загрузки раздела'")
    
    print("\n🔍 Отладка:")
    print("Проверьте логи в консоли:")
    print("- 'Button pressed: [название кнопки] by user [ID]'")
    print("- 'Found [количество] sections'")
    print("- 'Section found: [название]'")
    print("- 'Handling section selection: [название]'")
    print("- 'Found [количество] contents for section [название]'")
    
    print("\n🔧 Если есть ошибки:")
    print("1. Проверьте логи в консоли")
    print("2. Убедитесь, что база данных доступна")
    print("3. Проверьте, что контент создан в разделах")
    
    print("\n📊 Проверка базы данных:")
    print("Убедитесь, что в базе есть:")
    print("- Разделы (sections)")
    print("- Контент (contents)")
    print("- Связь между разделами и контентом")


if __name__ == '__main__':
    asyncio.run(test_sections())
