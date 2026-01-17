#!/usr/bin/env python3
"""
🚀 Скрипт для настройки React UI
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, cwd=None, shell=True):
    """Выполнить команду"""
    try:
        print(f"🔄 Выполняем: {command}")
        result = subprocess.run(command, shell=shell, cwd=cwd, check=True, capture_output=True, text=True)
        print(f"✅ Успешно: {command}")
        return result
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка выполнения команды: {command}")
        print(f"Код ошибки: {e.returncode}")
        print(f"Вывод: {e.stdout}")
        print(f"Ошибки: {e.stderr}")
        return None

def check_node_npm():
    """Проверить наличие Node.js и npm"""
    try:
        node_version = subprocess.run(['node', '--version'], capture_output=True, text=True)
        npm_version = subprocess.run(['npm', '--version'], capture_output=True, text=True)
        
        if node_version.returncode == 0 and npm_version.returncode == 0:
            print(f"✅ Node.js: {node_version.stdout.strip()}")
            print(f"✅ npm: {npm_version.stdout.strip()}")
            return True
        else:
            print("❌ Node.js или npm не найдены")
            return False
    except FileNotFoundError:
        print("❌ Node.js или npm не установлены")
        return False

def setup_react_ui():
    """Настройка React UI"""
    print("🚀 Настройка React UI для Info Bot Admin Panel")
    print("=" * 50)
    
    # Проверяем наличие Node.js и npm
    if not check_node_npm():
        print("\n❌ Установите Node.js и npm перед продолжением:")
        print("   https://nodejs.org/")
        return False
    
    # Переходим в папку react-admin
    react_dir = Path("react-admin")
    if not react_dir.exists():
        print(f"❌ Папка {react_dir} не найдена")
        return False
    
    print(f"\n📁 Работаем в папке: {react_dir.absolute()}")
    
    # Устанавливаем зависимости
    print("\n📦 Устанавливаем зависимости...")
    result = run_command("npm install", cwd=react_dir)
    if not result:
        return False
    
    # Собираем приложение
    print("\n🔨 Собираем React приложение...")
    result = run_command("npm run build", cwd=react_dir)
    if not result:
        return False
    
    # Проверяем результат сборки
    build_dir = react_dir / "build"
    if build_dir.exists():
        print(f"✅ Сборка завершена успешно!")
        print(f"📁 Собранные файлы: {build_dir.absolute()}")
        
        # Показываем размер сборки
        total_size = sum(f.stat().st_size for f in build_dir.rglob('*') if f.is_file())
        print(f"📊 Размер сборки: {total_size / 1024 / 1024:.2f} MB")
        
        return True
    else:
        print("❌ Папка build не найдена после сборки")
        return False

def main():
    """Основная функция"""
    try:
        success = setup_react_ui()
        
        if success:
            print("\n" + "=" * 50)
            print("🎉 React UI настроен успешно!")
            print("\n📋 Следующие шаги:")
            print("1. Запустите сервер: python start_react_admin.py")
            print("2. Откройте браузер: https://your-domain.example")
            print("3. Наслаждайтесь новым UI!")
            
            print("\n🔧 Полезные команды:")
            print("- Разработка: cd react-admin && npm start")
            print("- Пересборка: cd react-admin && npm run build")
            print("- Запуск сервера: python start_react_admin.py")
        else:
            print("\n❌ Настройка не удалась. Проверьте ошибки выше.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⏹️ Настройка прервана пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Неожиданная ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
