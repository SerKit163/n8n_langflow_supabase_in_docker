#!/usr/bin/env python3
"""
Скрипт для создания нового .env файла с чистой структурой
"""

import os
from pathlib import Path

def create_new_env_file():
    """Создание нового .env файла с чистой структурой"""
    
    env_content = """# ===========================================
# INFO BOT CONFIGURATION
# ===========================================
# Этот файл содержит все необходимые переменные для работы Info Bot
# НЕ РЕДАКТИРУЙТЕ ВРУЧНУЮ - используйте админ-панель!

# ===========================================
# ОСНОВНЫЕ НАСТРОЙКИ БОТА
# ===========================================
# Токен бота и роли хранятся в БД (регистрация/админ-панель)

# ===========================================
# НАСТРОЙКИ БАЗЫ ДАННЫХ
# ===========================================

# URL подключения к базе данных (SQLite по умолчанию)
DATABASE_URL=sqlite+aiosqlite:///./info_bot.db

# Унифицированная переменная (используется при наличии)
DB_URL=

# ===========================================
# НАСТРОЙКИ MINI APP
# ===========================================

PUBLIC_ADMIN_URL=https://your-domain.example

# Публичный URL админ-панели
PUBLIC_ADMIN_URL=https://your-domain.example

# URL Mini App (для веб-интерфейса)
MINI_APP_URL=https://your-domain.example/mini-app

# Разрешенные источники CORS (через запятую)
ALLOWED_ORIGINS=https://your-domain.example

# Секрет для webhook
WEBHOOK_SECRET=your_webhook_secret_here

# URL webhook
WEBHOOK_URL=https://your-domain.example/webhook

# ===========================================
# НАСТРОЙКИ БЕЗОПАСНОСТИ
# ===========================================

# Секретный ключ для JWT токенов
JWT_SECRET_KEY=your_jwt_secret_key_here

# Ключ шифрования данных
ENCRYPTION_KEY=your_encryption_key_here

# ===========================================
# НАСТРОЙКИ РАЗРАБОТКИ
# ===========================================

# Режим отладки (True/False)
DEBUG=True

# Уровень логирования (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL=INFO

# ===========================================
# АВТОМАТИЧЕСКИ ГЕНЕРИРУЕМЫЕ ПЕРЕМЕННЫЕ
# ===========================================
# Эти переменные создаются автоматически при настройке бота
# НЕ ИЗМЕНЯЙТЕ ИХ ВРУЧНУЮ!

# Время последнего обновления конфигурации
CONFIG_UPDATED_AT=

# Версия конфигурации
CONFIG_VERSION=1.0.0

# Статус инициализации бота
BOT_INITIALIZED=False
"""
    
    # Создаем резервную копию существующего .env файла
    env_path = Path(".env")
    if env_path.exists():
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = Path(f"env_backups/.env_backup_{timestamp}")
        backup_path.parent.mkdir(exist_ok=True)
        
        import shutil
        shutil.copy2(env_path, backup_path)
        print(f"📦 Создана резервная копия: {backup_path}")
    
    # Создаем новый .env файл
    try:
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(env_content)
        
        print("✅ Новый .env файл создан с чистой структурой!")
        print("📝 Теперь вы можете заполнить необходимые переменные:")
        print("   - TELEGRAM_TOKEN (токен бота)")
        print("   - SUPER_ADMIN_ID (ваш ID)")
        print("   - ADMIN_IDS (ID администраторов)")
        print("   - EDITOR_IDS (ID редакторов)")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при создании .env файла: {e}")
        return False

if __name__ == "__main__":
    create_new_env_file()

