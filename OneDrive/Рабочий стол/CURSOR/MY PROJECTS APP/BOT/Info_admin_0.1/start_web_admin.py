#!/usr/bin/env python3
"""
Запуск веб-админ панели
"""

import argparse
import asyncio
import logging
import os
import uvicorn
from pathlib import Path

from src.info_bot.mini_app.web_api import WebAPI
from src.info_bot.database.database import DatabaseService, get_database_url
from src.info_bot.services.migration_service import MigrationService

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    """Основная функция запуска"""
    try:
        parser = argparse.ArgumentParser(description="Запуск веб-админ панели")
        parser.add_argument(
            "--ui-mode",
            choices=["auto", "react", "legacy"],
            default=os.getenv("ADMIN_UI_MODE", "auto"),
            help="Какой фронтенд отдавать: auto (по умолчанию), react или legacy (admin_panel_improved.html)",
        )
        args = parser.parse_args()

        # Проверка миграций БД перед запуском
        logger.info("🔍 Проверка миграций базы данных...")
        try:
            database_url = get_database_url()
            db_service = DatabaseService(database_url=database_url)
            await db_service.initialize()
            
            migration_service = MigrationService(db_service)
            await migration_service.initialize()
            
            migration_status = await migration_service.get_migration_status()
            if migration_status.get("pending_count", 0) > 0:
                logger.warning(f"⚠️ Обнаружено {migration_status['pending_count']} ожидающих миграций!")
                logger.warning("💡 Примените миграции через веб-админку в разделе: Система → Миграции базы данных")
            else:
                logger.info(f"✅ Все миграции применены ({migration_status.get('applied_count', 0)} применено)")
            
            await db_service.close()
        except Exception as e:
            logger.warning(f"⚠️ Не удалось проверить миграции: {e}")
            logger.warning("   Продолжаем запуск админ-панели...")
        
        # Создание API
        web_api = WebAPI(ui_mode=args.ui_mode)
        
        # Инициализация
        await web_api.initialize()
        
        logger.info("Веб-админ панель инициализирована")
        logger.info(f"Режим UI: {args.ui_mode}")
        public_admin_url = os.getenv("PUBLIC_ADMIN_URL", "").strip()
        if public_admin_url:
            logger.info(f"Доступна по адресу: {public_admin_url}")
        else:
            logger.info("Доступна по адресу: задайте PUBLIC_ADMIN_URL")
        
        # Запуск сервера
        config = uvicorn.Config(
            app=web_api.app,
            host="0.0.0.0",
            port=8084,
            log_level="info",
            access_log=True
        )
        
        server = uvicorn.Server(config)
        await server.serve()
        
    except KeyboardInterrupt:
        logger.info("Остановка сервера...")
    except Exception as e:
        logger.error(f"Ошибка запуска сервера: {e}")
    finally:
        if 'web_api' in locals():
            await web_api.close()

if __name__ == "__main__":
    asyncio.run(main())
