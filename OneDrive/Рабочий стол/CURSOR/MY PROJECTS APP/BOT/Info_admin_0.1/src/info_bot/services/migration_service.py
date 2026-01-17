"""
Сервис для управления миграциями базы данных
"""

import logging
import importlib
import importlib.util
import inspect
from typing import List, Dict, Optional, Any
from pathlib import Path
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError

from ..database.database import DatabaseService
from ..database.models import SchemaMigration

logger = logging.getLogger(__name__)


class MigrationService:
    """Сервис для управления миграциями БД"""
    
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
        # Путь к папке migrations в корне проекта
        project_root = Path(__file__).parent.parent.parent.parent
        self.migrations_dir = project_root / "migrations"
    
    async def initialize(self):
        """Инициализация сервиса - создание таблицы schema_migrations"""
        try:
            is_postgres = self.db_service.database_url.startswith("postgresql+asyncpg://")
            async with self.db_service.get_session() as session:
                # Создаем таблицу schema_migrations если её нет
                if is_postgres:
                    await session.execute(text("""
                        CREATE TABLE IF NOT EXISTS schema_migrations (
                            id SERIAL PRIMARY KEY,
                            version VARCHAR(50) UNIQUE NOT NULL,
                            name VARCHAR(255) NOT NULL,
                            description TEXT,
                            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            applied_by VARCHAR(100)
                        )
                    """))
                else:
                    await session.execute(text("""
                        CREATE TABLE IF NOT EXISTS schema_migrations (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            version VARCHAR(50) UNIQUE NOT NULL,
                            name VARCHAR(255) NOT NULL,
                            description TEXT,
                            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            applied_by VARCHAR(100)
                        )
                    """))
                await session.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_migration_version 
                    ON schema_migrations(version)
                """))
                await session.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_migration_applied_at 
                    ON schema_migrations(applied_at)
                """))
                await session.commit()
                logger.info("Migration service initialized")
        except Exception as e:
            logger.error(f"Error initializing migration service: {e}")
            raise
    
    async def get_applied_migrations(self) -> List[str]:
        """Получить список примененных миграций"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(SchemaMigration.version).order_by(SchemaMigration.applied_at)
                result = await session.execute(stmt)
                return [row[0] for row in result.fetchall()]
        except Exception as e:
            logger.error(f"Error getting applied migrations: {e}")
            return []
    
    async def get_available_migrations(self) -> List[Dict[str, Any]]:
        """Получить список доступных миграций из папки migrations/"""
        migrations = []
        migrations_dir = Path(__file__).parent.parent.parent.parent / "migrations"
        
        if not migrations_dir.exists():
            return migrations
        
        # Ищем все файлы миграций
        for file_path in sorted(migrations_dir.glob("migrate_*.py")):
            try:
                # Извлекаем версию и имя из имени файла
                # Пример: migrate_add_parse_mode_to_tags.py -> version: "001", name: "add_parse_mode_to_tags"
                file_name = file_path.stem
                if file_name.startswith("migrate_"):
                    migration_name = file_name.replace("migrate_", "").replace("_", " ")
                    
                    # Пытаемся загрузить модуль и получить метаданные
                    module_name = f"migrations.{file_path.stem}"
                    try:
                        spec = importlib.util.spec_from_file_location(module_name, file_path)
                        if spec and spec.loader:
                            module = importlib.util.module_from_spec(spec)
                            spec.loader.exec_module(module)
                            
                            # Ищем функцию migrate_database или migrate
                            migrate_func = None
                            if hasattr(module, 'migrate_database'):
                                migrate_func = module.migrate_database
                            elif hasattr(module, 'migrate'):
                                migrate_func = module.migrate
                            
                            if migrate_func:
                                # Получаем описание из docstring
                                description = inspect.getdoc(migrate_func) or migration_name
                                
                                migrations.append({
                                    "version": file_name,  # Используем имя файла как версию
                                    "name": migration_name,
                                    "description": description,
                                    "file_path": str(file_path),
                                    "file_name": file_path.name
                                })
                    except Exception as e:
                        logger.warning(f"Error loading migration {file_path}: {e}")
                        continue
            except Exception as e:
                logger.error(f"Error processing migration file {file_path}: {e}")
                continue
        
        return migrations
    
    async def check_migrations_needed(self) -> List[Dict[str, Any]]:
        """Проверить, какие миграции нужно применить"""
        try:
            applied = await self.get_applied_migrations()
            available = await self.get_available_migrations()
            
            # Фильтруем миграции, которые еще не применены
            pending = [
                m for m in available 
                if m["version"] not in applied
            ]
            
            return pending
        except Exception as e:
            logger.error(f"Error checking migrations: {e}")
            return []
    
    async def apply_migration(
        self, 
        migration: Dict[str, Any], 
        applied_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """Применить миграцию"""
        try:
            migration_file = migration["file_path"]
            migration_name = migration["name"]
            migration_version = migration["version"]
            
            logger.info(f"Applying migration: {migration_name} ({migration_version})")
            
            # Загружаем модуль миграции
            spec = importlib.util.spec_from_file_location(
                f"migration_{migration_version}", 
                migration_file
            )
            if not spec or not spec.loader:
                raise ValueError(f"Cannot load migration {migration_file}")
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Ищем функцию миграции
            migrate_func = None
            if hasattr(module, 'migrate_database'):
                migrate_func = module.migrate_database
            elif hasattr(module, 'migrate'):
                migrate_func = module.migrate
            
            if not migrate_func:
                raise ValueError(f"Migration function not found in {migration_file}")
            
            # Выполняем миграцию
            if inspect.iscoroutinefunction(migrate_func):
                result = await migrate_func()
            else:
                result = migrate_func()
            
            # Сохраняем информацию о примененной миграции
            async with self.db_service.get_session() as session:
                migration_record = SchemaMigration(
                    version=migration_version,
                    name=migration_name,
                    description=migration.get("description"),
                    applied_by=applied_by
                )
                session.add(migration_record)
                await session.commit()
            
            logger.info(f"Migration {migration_name} applied successfully")
            
            return {
                "success": True,
                "version": migration_version,
                "name": migration_name,
                "message": "Миграция применена успешно"
            }
            
        except Exception as e:
            logger.error(f"Error applying migration {migration.get('name')}: {e}")
            return {
                "success": False,
                "version": migration.get("version"),
                "name": migration.get("name"),
                "error": str(e)
            }
    
    async def apply_all_pending_migrations(
        self, 
        applied_by: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Применить все ожидающие миграции"""
        pending = await self.check_migrations_needed()
        results = []
        
        for migration in pending:
            result = await self.apply_migration(migration, applied_by)
            results.append(result)
            
            if not result["success"]:
                logger.error(f"Migration {migration['name']} failed, stopping")
                break
        
        return results
    
    async def get_migration_status(self) -> Dict[str, Any]:
        """Получить статус миграций"""
        try:
            applied = await self.get_applied_migrations()
            pending = await self.check_migrations_needed()
            
            return {
                "applied_count": len(applied),
                "pending_count": len(pending),
                "pending_migrations": pending,
                "applied_migrations": applied
            }
        except Exception as e:
            logger.error(f"Error getting migration status: {e}")
            return {
                "applied_count": 0,
                "pending_count": 0,
                "pending_migrations": [],
                "applied_migrations": [],
                "error": str(e)
            }

