#!/usr/bin/env python3
"""
Установочный скрипт для Info Bot Telegram CSM
Автоматическая установка с выбором между SQLite и PostgreSQL
"""

import os
import sys
import subprocess
import secrets
import string
import shutil
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import quote_plus


def print_header():
    """Вывод заголовка установщика"""
    print("=" * 60)
    print("  Info Bot Telegram CSM - Установщик")
    print("=" * 60)
    print()


def check_system_requirements() -> Tuple[bool, dict]:
    """Проверка системных требований"""
    print("🔍 Проверка системных требований...")
    
    requirements = {
        "python": {"required": "3.9", "installed": None, "ok": False},
        "node": {"required": "16", "installed": None, "ok": False},
        "npm": {"required": "8", "installed": None, "ok": False},
    }
    
    # Проверка Python
    python_version = sys.version_info
    requirements["python"]["installed"] = f"{python_version.major}.{python_version.minor}"
    requirements["python"]["ok"] = python_version >= (3, 9)
    
    if not requirements["python"]["ok"]:
        print(f"❌ Python {requirements['python']['installed']} установлен, требуется >= 3.9")
        return False, requirements
    print(f"✅ Python {requirements['python']['installed']}")
    
    # Проверка Node.js
    try:
        result = subprocess.run(
            ["node", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        node_version = result.stdout.strip().lstrip("v")
        major_version = int(node_version.split(".")[0])
        requirements["node"]["installed"] = node_version
        requirements["node"]["ok"] = major_version >= 16
        if requirements["node"]["ok"]:
            print(f"✅ Node.js {node_version}")
        else:
            print(f"❌ Node.js {node_version} установлен, требуется >= 16")
            return False, requirements
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Node.js не установлен, требуется >= 16")
        print("   Установите: https://nodejs.org/")
        return False, requirements
    
    # Проверка npm
    try:
        result = subprocess.run(
            ["npm", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        npm_version = result.stdout.strip()
        major_version = int(npm_version.split(".")[0])
        requirements["npm"]["installed"] = npm_version
        requirements["npm"]["ok"] = major_version >= 8
        if requirements["npm"]["ok"]:
            print(f"✅ npm {npm_version}")
        else:
            print(f"❌ npm {npm_version} установлен, требуется >= 8")
            return False, requirements
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ npm не установлен, требуется >= 8")
        return False, requirements
    
    print()
    return True, requirements


def generate_secure_password(length: int = 24) -> str:
    """Генерация безопасного пароля для PostgreSQL"""
    # Исключаем проблемные символы: ' " \ / и пробелы
    # Используем безопасные символы для URL-кодирования
    safe_chars = string.ascii_letters + string.digits + "!@#$%^&*()_+-=[]{}|;:,.<>?"
    password = ''.join(secrets.choice(safe_chars) for _ in range(length))
    return password


def check_postgresql_installed() -> bool:
    """Проверка установлен ли PostgreSQL"""
    try:
        result = subprocess.run(
            ["psql", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def install_postgresql() -> bool:
    """Установка PostgreSQL на Linux (Ubuntu/Debian)"""
    print("📦 Установка PostgreSQL...")
    
    # Проверка что это Linux
    if sys.platform not in ("linux", "linux2"):
        print("❌ Автоматическая установка PostgreSQL доступна только на Linux")
        print("   Установите PostgreSQL вручную: https://www.postgresql.org/download/")
        return False
    
    try:
        # Обновление списка пакетов
        print("   Обновление списка пакетов...")
        subprocess.run(
            ["sudo", "apt-get", "update"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        # Установка PostgreSQL
        print("   Установка PostgreSQL...")
        subprocess.run(
            ["sudo", "apt-get", "install", "-y", "postgresql", "postgresql-contrib"],
            check=True
        )
        
        # Запуск службы
        print("   Запуск службы PostgreSQL...")
        subprocess.run(
            ["sudo", "systemctl", "start", "postgresql"],
            check=True
        )
        subprocess.run(
            ["sudo", "systemctl", "enable", "postgresql"],
            check=True
        )
        
        print("✅ PostgreSQL установлен и запущен")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка установки PostgreSQL: {e}")
        return False
    except FileNotFoundError:
        print("❌ Команда 'sudo' не найдена. Установите PostgreSQL вручную.")
        return False


def setup_postgresql_database(username: str, password: str, db_name: str) -> bool:
    """Создание базы данных и пользователя PostgreSQL"""
    print(f"🔧 Настройка базы данных PostgreSQL...")
    
    try:
        # Создание пользователя
        print(f"   Создание пользователя '{username}'...")
        subprocess.run(
            [
                "sudo", "-u", "postgres", "psql",
                "-c", f"CREATE USER {username} WITH PASSWORD '{password}';"
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except subprocess.CalledProcessError:
        # Пользователь может уже существовать
        print(f"   Пользователь '{username}' уже существует, пропускаем...")
    
    try:
        # Создание базы данных
        print(f"   Создание базы данных '{db_name}'...")
        subprocess.run(
            [
                "sudo", "-u", "postgres", "psql",
                "-c", f"CREATE DATABASE {db_name} OWNER {username};"
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except subprocess.CalledProcessError:
        # База данных может уже существовать
        print(f"   База данных '{db_name}' уже существует, пропускаем...")
    
    try:
        # Выдача прав
        print(f"   Настройка прав доступа...")
        subprocess.run(
            [
                "sudo", "-u", "postgres", "psql",
                "-c", f"GRANT ALL PRIVILEGES ON DATABASE {db_name} TO {username};"
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        print("✅ База данных PostgreSQL настроена")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка настройки базы данных: {e}")
        return False


def install_python_dependencies() -> bool:
    """Установка Python зависимостей"""
    print("📦 Установка Python зависимостей...")
    
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            check=True
        )
        print("✅ Python зависимости установлены")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка установки зависимостей: {e}")
        return False


def build_react_admin() -> bool:
    """Сборка React админки"""
    print("📦 Сборка React админки...")
    
    react_dir = Path("react-admin")
    if not react_dir.exists():
        print("❌ Папка react-admin не найдена")
        return False
    
    try:
        # npm install
        print("   Установка npm зависимостей...")
        subprocess.run(
            ["npm", "install"],
            cwd=react_dir,
            check=True
        )
        
        # npm run build
        print("   Сборка проекта...")
        subprocess.run(
            ["npm", "run", "build"],
            cwd=react_dir,
            check=True
        )
        
        print("✅ React админка собрана")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка сборки React админки: {e}")
        return False


def create_env_file(
    db_type: str,
    postgres_user: Optional[str] = None,
    postgres_password: Optional[str] = None,
    postgres_db: Optional[str] = None,
    postgres_host: str = "localhost"
) -> bool:
    """Создание .env файла"""
    print("📝 Создание .env файла...")
    
    env_example = Path("env.example")
    if not env_example.exists():
        print("❌ Файл env.example не найден")
        return False
    
    # Чтение шаблона
    env_content = env_example.read_text(encoding="utf-8")
    
    # Генерация секретных ключей
    jwt_secret = secrets.token_urlsafe(32)
    encryption_key = secrets.token_urlsafe(32)
    webhook_secret = secrets.token_urlsafe(24)
    
    # Настройка базы данных
    if db_type == "postgresql":
        # URL-кодирование пароля для безопасного использования в URL
        encoded_password = quote_plus(postgres_password)
        db_url = f"postgresql+asyncpg://{postgres_user}:{encoded_password}@{postgres_host}:5432/{postgres_db}"
        env_content = env_content.replace("DATABASE_URL=sqlite+aiosqlite:///./info_bot.db", f"# DATABASE_URL=sqlite+aiosqlite:///./info_bot.db")
        env_content = env_content.replace("DB_URL=", f"DB_URL={db_url}")
    else:
        # SQLite
        env_content = env_content.replace("DB_URL=", "# DB_URL=")
    
    # Замена секретных ключей
    env_content = env_content.replace("JWT_SECRET_KEY=your_jwt_secret_key_here", f"JWT_SECRET_KEY={jwt_secret}")
    env_content = env_content.replace("ENCRYPTION_KEY=your_encryption_key_here", f"ENCRYPTION_KEY={encryption_key}")
    env_content = env_content.replace("WEBHOOK_SECRET=your_webhook_secret_here", f"WEBHOOK_SECRET={webhook_secret}")
    
    # Запись .env файла
    env_path = Path(".env")
    if env_path.exists():
        # Создание резервной копии
        backup_path = Path(f".env.backup.{secrets.token_hex(4)}")
        shutil.copy2(env_path, backup_path)
        print(f"   Создана резервная копия: {backup_path}")
    
    env_path.write_text(env_content, encoding="utf-8")
    print("✅ .env файл создан")
    
    return True


def initialize_database() -> bool:
    """Инициализация базы данных"""
    print("🗄️ Инициализация базы данных...")
    
    try:
        subprocess.run(
            [sys.executable, "init_db.py"],
            check=True
        )
        print("✅ База данных инициализирована")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка инициализации базы данных: {e}")
        return False


def print_instructions(db_type: str, postgres_password: Optional[str] = None):
    """Вывод инструкций по дальнейшим шагам"""
    print()
    print("=" * 60)
    print("  ✅ Установка завершена успешно!")
    print("=" * 60)
    print()
    
    if db_type == "postgresql" and postgres_password:
        print("🔐 ВАЖНО: Сохраните пароль PostgreSQL!")
        print(f"   Пользователь: admin")
        print(f"   Пароль: {postgres_password}")
        print(f"   База данных: info_bot")
        print()
    
    print("📋 Следующие шаги:")
    print()
    print("1. Запустите веб-админку:")
    print("   python start_web_admin.py")
    print()
    print("2. Откройте браузер и перейдите по адресу:")
    print("   http://localhost:8084")
    print()
    print("3. Зарегистрируйте первого суперадмина:")
    print("   - Укажите ваш Telegram ID (получите у @userinfobot)")
    print("   - Укажите токен бота (получите у @BotFather)")
    print("   - Придумайте пароль для входа")
    print()
    print("4. После регистрации запустите бота:")
    print("   python main.py")
    print()
    print("📖 Подробная инструкция: INSTALLATION_GUIDE.md")
    print()


def main():
    """Основная функция установщика"""
    print_header()
    
    # Проверка системных требований
    requirements_ok, requirements = check_system_requirements()
    if not requirements_ok:
        print()
        print("❌ Системные требования не выполнены")
        print("   Установите недостающие компоненты и запустите установку снова")
        sys.exit(1)
    
    print()
    
    # Выбор типа базы данных
    print("Выберите тип базы данных:")
    print("1) SQLite (просто, для небольших проектов)")
    print("2) PostgreSQL (рекомендуется для продакшена)")
    print()
    
    while True:
        choice = input("Ваш выбор (1 или 2): ").strip()
        if choice in ("1", "2"):
            break
        print("❌ Введите 1 или 2")
    
    db_type = "sqlite" if choice == "1" else "postgresql"
    print()
    
    postgres_user = "admin"
    postgres_password = None
    postgres_db = "info_bot"
    
    # Настройка PostgreSQL
    if db_type == "postgresql":
        print("🔧 Настройка PostgreSQL...")
        
        # Проверка установки
        if not check_postgresql_installed():
            print("PostgreSQL не установлен.")
            install_choice = input("Установить автоматически? (y/n): ").strip().lower()
            
            if install_choice == "y":
                if not install_postgresql():
                    print("❌ Не удалось установить PostgreSQL")
                    sys.exit(1)
            else:
                print("❌ Установите PostgreSQL вручную и запустите установку снова")
                sys.exit(1)
        else:
            print("✅ PostgreSQL уже установлен")
        
        # Генерация пароля
        postgres_password = generate_secure_password(24)
        print(f"🔐 Сгенерирован пароль для пользователя 'admin'")
        
        # Настройка базы данных
        if not setup_postgresql_database(postgres_user, postgres_password, postgres_db):
            print("❌ Не удалось настроить базу данных PostgreSQL")
            sys.exit(1)
        
        print()
    
    # Установка Python зависимостей
    if not install_python_dependencies():
        print("❌ Не удалось установить Python зависимости")
        sys.exit(1)
    print()
    
    # Сборка React админки
    if not build_react_admin():
        print("❌ Не удалось собрать React админку")
        sys.exit(1)
    print()
    
    # Создание .env файла
    if not create_env_file(
        db_type=db_type,
        postgres_user=postgres_user if db_type == "postgresql" else None,
        postgres_password=postgres_password if db_type == "postgresql" else None,
        postgres_db=postgres_db if db_type == "postgresql" else None
    ):
        print("❌ Не удалось создать .env файл")
        sys.exit(1)
    print()
    
    # Инициализация базы данных
    if not initialize_database():
        print("❌ Не удалось инициализировать базу данных")
        sys.exit(1)
    print()
    
    # Вывод инструкций
    print_instructions(db_type, postgres_password)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Установка прервана пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
