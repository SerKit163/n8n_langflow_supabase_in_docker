"""
Сервис управления конфигурацией
"""

import os
import logging
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dotenv import load_dotenv

from ..database.database import DatabaseService
from ..database.models import BotSettings, Admin, BotInstance
from sqlalchemy import select, func

logger = logging.getLogger(__name__)


class ConfigService:
    """Сервис управления конфигурацией системы"""
    
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
        self.env_file_path = ".env"
        self.sync_enabled = False  # Отключаем автоматическую синхронизацию
        self.sync_interval = 30  # секунд
        self.last_sync_time = None
        self.sync_task = None
        
    async def initialize(self):
        """Инициализация сервиса"""
        try:
            # Загружаем .env файл
            if os.path.exists(self.env_file_path):
                load_dotenv(self.env_file_path)
                logger.info("✅ .env файл загружен")
            else:
                logger.warning("⚠️ .env файл не найден")
            
            # Проверяем, нужна ли миграция
            await self._check_migration_needed()
            
        except Exception as e:
            logger.error(f"Error initializing config service: {e}")
    
    async def _check_migration_needed(self) -> bool:
        """Проверка необходимости миграции данных из .env в БД"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, есть ли флаг завершенной миграции
                migration_flag_result = await session.execute(
                    select(BotSettings).where(BotSettings.key == "migration_completed")
                )
                migration_completed = migration_flag_result.scalar_one_or_none() is not None
                
                if migration_completed:
                    logger.info("✅ Миграция уже была выполнена ранее")
                    return False
                
                # Проверяем, есть ли токен бота в БД
                token_result = await session.execute(
                    select(BotSettings).where(BotSettings.key == "bot_token")
                )
                token_exists = token_result.scalar_one_or_none() is not None
                
                # Получаем данные из .env (только токен)
                env_token = os.getenv('TELEGRAM_TOKEN')
                
                # Определяем, нужна ли миграция токена
                migration_needed = (env_token and not token_exists)
                
                if migration_needed:
                    logger.info("🔄 Требуется миграция токена из .env в БД")
                    # Мигрируем только токен, НЕ админов
                    await self._migrate_token_only()
                    # Устанавливаем флаг завершенной миграции
                    await self._set_migration_completed_flag(session)
                else:
                    logger.info("✅ Миграция не требуется")
                
                # Автоматическая синхронизация отключена
                # if self.sync_enabled:
                #     await self.start_auto_sync()
                
                return migration_needed
                
        except Exception as e:
            logger.error(f"Error checking migration: {e}")
            return False
    
    async def _migrate_token_only(self):
        """Миграция только токена из .env в БД (без создания админов)"""
        try:
            logger.info("🚀 Начинаем миграцию токена из .env в БД...")
            
            async with self.db_service.get_session() as session:
                # Мигрируем токен бота
                env_token = os.getenv('TELEGRAM_TOKEN')
                if env_token:
                    await self._save_bot_token_to_db(session, env_token)
                    logger.info("✅ Токен бота мигрирован в БД")
                
                await session.commit()
                logger.info("🎉 Миграция токена завершена успешно!")
                
        except Exception as e:
            logger.error(f"Error during token migration: {e}")
            raise

    async def _set_migration_completed_flag(self, session):
        """Установка флага завершенной миграции"""
        try:
            migration_flag = BotSettings(
                key="migration_completed",
                value="true",
                description="Флаг завершенной миграции конфигурации",
                is_public=False,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            session.add(migration_flag)
            logger.info("✅ Флаг завершенной миграции установлен")
        except Exception as e:
            logger.error(f"Error setting migration flag: {e}")
            raise

    async def _migrate_from_env(self):
        """Миграция данных из .env в БД (полная миграция, только по запросу)"""
        try:
            logger.info("🚀 Начинаем полную миграцию данных из .env в БД...")
            
            async with self.db_service.get_session() as session:
                # Мигрируем токен бота
                env_token = os.getenv('TELEGRAM_TOKEN')
                if env_token:
                    await self._save_bot_token_to_db(session, env_token)
                    logger.info("✅ Токен бота мигрирован в БД")
                
                # Админы не мигрируются из .env
                
                # Устанавливаем флаг завершенной миграции
                await self._set_migration_completed_flag(session)
                
                await session.commit()
                logger.info("🎉 Полная миграция завершена успешно!")
                
        except Exception as e:
            logger.error(f"Error during full migration: {e}")
            raise
    
    async def _save_bot_token_to_db(self, session, token: str):
        """Сохранение токена бота в БД"""
        try:
            # Проверяем, есть ли уже токен
            existing_token = await session.execute(
                select(BotSettings).where(BotSettings.key == "bot_token")
            )
            token_setting = existing_token.scalar_one_or_none()
            
            if not token_setting:
                # Создаем новую настройку
                token_setting = BotSettings(
                    key="bot_token",
                    value=token,
                    description="Токен Telegram бота",
                    is_public=False,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                session.add(token_setting)
            else:
                # Обновляем существующую
                token_setting.value = token
                token_setting.updated_at = datetime.utcnow()
                
        except Exception as e:
            logger.error(f"Error saving bot token to DB: {e}")
            raise
    
    async def _create_admin_from_env(self, session, telegram_id: int):
        """Создание админа из .env"""
        try:
            # Проверяем, есть ли уже такой админ
            existing_admin = await session.execute(
                select(Admin).where(Admin.telegram_id == telegram_id)
            )
            admin = existing_admin.scalar_one_or_none()
            
            if not admin:
                # Создаем нового админа
                admin = Admin(
                    telegram_id=telegram_id,
                    username="",  # Будет заполнено при первом входе
                    first_name="",
                    last_name="",
                    role="admin",
                    is_active=True,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                session.add(admin)
                
        except Exception as e:
            logger.error(f"Error creating admin from env: {e}")
            raise
    
    async def get_active_bot(self) -> Optional[Dict[str, Any]]:
        """Получение активного бота из bot_instances"""
        try:
            async with self.db_service.get_session() as session:
                stmt = select(BotInstance).where(BotInstance.is_active == True)
                result = await session.execute(stmt)
                bot = result.scalar_one_or_none()
                
                if bot:
                    return {
                        "id": bot.id,
                        "bot_token": bot.bot_token,
                        "bot_name": bot.bot_name,
                        "bot_username": bot.bot_username,
                        "is_active": bot.is_active
                    }
                return None
        except Exception as e:
            logger.error(f"Error getting active bot: {e}")
            return None
    
    async def get_bot_token(self) -> Optional[str]:
        """Получение токена бота (из активного бота bot_instances или fallback к BotSettings/.env)"""
        try:
            # Сначала пробуем получить из активного бота (bot_instances)
            active_bot = await self.get_active_bot()
            if active_bot and active_bot.get("bot_token"):
                logger.info("📋 Токен получен из активного бота (bot_instances)")
                return active_bot["bot_token"]
            
            # Fallback: пробуем получить из BotSettings
            async with self.db_service.get_session() as session:
                token_result = await session.execute(
                    select(BotSettings).where(BotSettings.key == "bot_token")
                )
                token_setting = token_result.scalar_one_or_none()
                
                if token_setting and token_setting.value:
                    logger.info("📋 Токен получен из BotSettings")
                    return token_setting.value
            
            # Если в БД нет, берем из .env
            env_token = os.getenv('TELEGRAM_TOKEN')
            if env_token:
                logger.info("📋 Токен получен из .env файла")
                return env_token
            
            logger.warning("⚠️ Токен бота не найден!")
            return None
            
        except Exception as e:
            logger.error(f"Error getting bot token: {e}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting bot token: {e}")
            return os.getenv('TELEGRAM_TOKEN')
    
    async def save_bot_token(self, token: str) -> bool:
        """Сохранение токена бота"""
        try:
            async with self.db_service.get_session() as session:
                await self._save_bot_token_to_db(session, token)
                await session.commit()
                
                # Также обновляем .env файл
                await self._update_env_file('TELEGRAM_TOKEN', token)
                
                logger.info("✅ Токен бота сохранен в БД и .env")
                return True
                
        except Exception as e:
            logger.error(f"Error saving bot token: {e}")
            return False
    
    async def get_pagination_settings(self) -> Dict[str, Optional[int]]:
        """Получение настроек пагинации. Возвращает None если пагинация отключена"""
        try:
            async with self.db_service.get_session() as session:
                # Значения по умолчанию
                defaults = {
                    "categories_per_page": 10,
                    "content_per_page": 5,
                    "favorites_per_page": 5
                }
                
                settings = {}
                for key in defaults.keys():
                    result = await session.execute(
                        select(BotSettings).where(BotSettings.key == f"pagination_{key}")
                    )
                    setting = result.scalar_one_or_none()
                    if setting and setting.value and setting.value.strip():
                        try:
                            settings[key] = int(setting.value)
                        except ValueError:
                            # Если значение не является числом, используем значение по умолчанию
                            settings[key] = defaults[key]
                    elif setting:
                        # Если настройка существует, но значение пустое - пагинация отключена
                        settings[key] = None
                    else:
                        # Если настройки нет в БД - используем значение по умолчанию
                        settings[key] = defaults[key]
                
                return settings
        except Exception as e:
            logger.error(f"Error getting pagination settings: {e}")
            # Возвращаем значения по умолчанию при ошибке
            return {
                "categories_per_page": 10,
                "content_per_page": 5,
                "favorites_per_page": 5
            }
    
    async def update_pagination_settings(
        self,
        categories_per_page: Optional[int] = None,
        content_per_page: Optional[int] = None,
        favorites_per_page: Optional[int] = None
    ) -> bool:
        """Обновление настроек пагинации"""
        try:
            async with self.db_service.get_session() as session:
                settings_to_update = {
                    "pagination_categories_per_page": categories_per_page,
                    "pagination_content_per_page": content_per_page,
                    "pagination_favorites_per_page": favorites_per_page
                }
                
                for key, value in settings_to_update.items():
                    # Ищем существующую настройку
                    result = await session.execute(
                        select(BotSettings).where(BotSettings.key == key)
                    )
                    setting = result.scalar_one_or_none()
                    
                    if value is not None:
                        # Валидация значения (минимум 1, максимум 50)
                        if value < 1 or value > 50:
                            logger.warning(f"Invalid pagination value {value} for {key}, skipping")
                            continue
                        
                        if setting:
                            # Обновляем существующую
                            setting.value = str(value)
                            setting.updated_at = datetime.utcnow()
                        else:
                            # Создаем новую
                            new_setting = BotSettings(
                                key=key,
                                value=str(value),
                                description=f"Настройка пагинации: {key.replace('pagination_', '')}",
                                is_public=False
                            )
                            session.add(new_setting)
                    else:
                        # Если value is None, устанавливаем пустое значение (отключение пагинации)
                        if setting:
                            setting.value = ""  # Пустое значение означает отключение пагинации
                            setting.updated_at = datetime.utcnow()
                
                await session.commit()
                
                # Очищаем кэш пагинации
                from ..utils.pagination import clear_pagination_cache
                clear_pagination_cache()
                
                logger.info("✅ Настройки пагинации обновлены")
                return True
                
        except Exception as e:
            logger.error(f"Error updating pagination settings: {e}")
            return False
    
    async def _update_env_file(self, key: str, value: str):
        """Обновление .env файла"""
        try:
            env_content = []
            key_found = False
            
            # Читаем существующий файл
            if os.path.exists(self.env_file_path):
                with open(self.env_file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        if line.startswith(f"{key}="):
                            env_content.append(f"{key}={value}\n")
                            key_found = True
                        else:
                            env_content.append(line)
            
            # Если ключ не найден, добавляем его
            if not key_found:
                env_content.append(f"{key}={value}\n")
            
            # Записываем обновленный файл
            with open(self.env_file_path, 'w', encoding='utf-8') as f:
                f.writelines(env_content)
                
        except Exception as e:
            logger.error(f"Error updating .env file: {e}")
    
    async def get_admin_ids(self) -> List[int]:
        """Получение списка ID админов (только из БД)"""
        try:
            # Сначала пробуем получить из БД
            async with self.db_service.get_session() as session:
                admins_result = await session.execute(
                    select(Admin).where(Admin.is_active == True)
                )
                admins = admins_result.scalars().all()
                
                if admins:
                    return [admin.telegram_id for admin in admins]
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting admin IDs: {e}")
            return []
    
    async def get_system_info(self) -> Dict[str, Any]:
        """Получение информации о системе"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем статистику
                admin_count = await session.scalar(select(func.count(Admin.id)))
                active_admin_count = await session.scalar(
                    select(func.count(Admin.id)).where(Admin.is_active == True)
                )
                
                # Проверяем наличие токена
                token_result = await session.execute(
                    select(BotSettings).where(BotSettings.key == "bot_token")
                )
                token_exists = token_result.scalar_one_or_none() is not None
                
                return {
                    "total_admins": admin_count,
                    "active_admins": active_admin_count,
                    "bot_token_configured": token_exists,
                    "env_file_exists": os.path.exists(self.env_file_path),
                    "migration_status": "completed" if token_exists and admin_count > 0 else "pending"
                }
                
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {
                "total_admins": 0,
                "active_admins": 0,
                "bot_token_configured": False,
                "env_file_exists": os.path.exists(self.env_file_path),
                "migration_status": "error"
            }
    
    async def validate_bot_token(self, token: str) -> bool:
        """Валидация токена бота"""
        try:
            # Простая валидация формата токена
            if not token or len(token) < 10:
                return False
            
            # Проверяем формат токена Telegram
            if not token.count(':') == 1:
                return False
            
            parts = token.split(':')
            if len(parts) != 2:
                return False
            
            # Первая часть должна быть числом
            try:
                int(parts[0])
            except ValueError:
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating bot token: {e}")
            return False
    
    async def start_auto_sync(self):
        """Запуск автоматической синхронизации - ОТКЛЮЧЕНО"""
        # Автоматическая синхронизация полностью отключена
        logger.info("⏹️ Автоматическая синхронизация отключена")
        return
    
    async def stop_auto_sync(self):
        """Остановка автоматической синхронизации"""
        if self.sync_task:
            self.sync_task.cancel()
            try:
                await self.sync_task
            except asyncio.CancelledError:
                pass
            self.sync_task = None
            logger.info("⏹️ Автоматическая синхронизация остановлена")
    
    async def _auto_sync_loop(self):
        """Цикл автоматической синхронизации"""
        while self.sync_enabled:
            try:
                await self._perform_sync()
                self.last_sync_time = datetime.utcnow()
                await asyncio.sleep(self.sync_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in auto sync loop: {e}")
                await asyncio.sleep(self.sync_interval)
    
    async def _perform_sync(self):
        """Выполнение синхронизации"""
        try:
            # Синхронизация токена бота
            await self._sync_bot_token()
            
            # Синхронизация админов
            await self._sync_admins()
            
            logger.debug("🔄 Автоматическая синхронизация выполнена")
            
        except Exception as e:
            logger.error(f"Error during sync: {e}")
    
    async def _sync_bot_token(self):
        """Синхронизация токена бота между БД и .env"""
        try:
            # Получаем токен из БД
            db_token = await self._get_token_from_db()
            
            # Получаем токен из .env
            env_token = os.getenv('TELEGRAM_TOKEN')
            
            # Если токены разные, синхронизируем
            if db_token != env_token:
                if db_token and not env_token:
                    # Токен есть в БД, но нет в .env - обновляем .env
                    await self._update_env_file('TELEGRAM_TOKEN', db_token)
                    logger.info("📝 Токен синхронизирован из БД в .env")
                elif env_token and not db_token:
                    # Токен есть в .env, но нет в БД - обновляем БД
                    await self._save_bot_token_to_db_sync(env_token)
                    logger.info("📝 Токен синхронизирован из .env в БД")
                elif db_token and env_token and db_token != env_token:
                    # Токены разные - приоритет у БД
                    await self._update_env_file('TELEGRAM_TOKEN', db_token)
                    logger.info("📝 Токен синхронизирован (приоритет БД)")
                    
        except Exception as e:
            logger.error(f"Error syncing bot token: {e}")
    
    async def _sync_admins(self):
        """Синхронизация админов отключена (данные только в БД)"""
        logger.info("⏹️ Синхронизация админов с .env отключена")
    
    async def _get_token_from_db(self) -> Optional[str]:
        """Получение токена из БД"""
        try:
            async with self.db_service.get_session() as session:
                token_result = await session.execute(
                    select(BotSettings).where(BotSettings.key == "bot_token")
                )
                token_setting = token_result.scalar_one_or_none()
                return token_setting.value if token_setting else None
        except Exception as e:
            logger.error(f"Error getting token from DB: {e}")
            return None
    
    async def _get_admin_ids_from_db(self) -> List[int]:
        """Получение ID админов из БД"""
        try:
            async with self.db_service.get_session() as session:
                admins_result = await session.execute(
                    select(Admin).where(Admin.is_active == True)
                )
                admins = admins_result.scalars().all()
                return [admin.telegram_id for admin in admins]
        except Exception as e:
            logger.error(f"Error getting admin IDs from DB: {e}")
            return []
    
    async def _get_admin_ids_from_env(self) -> List[int]:
        """Получение ID админов из .env отключено"""
        return []
    
    async def _save_bot_token_to_db_sync(self, token: str):
        """Сохранение токена в БД (для синхронизации)"""
        try:
            async with self.db_service.get_session() as session:
                await self._save_bot_token_to_db(session, token)
                await session.commit()
        except Exception as e:
            logger.error(f"Error saving token to DB during sync: {e}")
    
    async def _create_admins_from_env_sync(self, admin_ids: List[int]):
        """Создание админов из .env отключено"""
        return
    
    async def force_sync(self):
        """Принудительная синхронизация"""
        try:
            logger.info("🔄 Запуск принудительной синхронизации...")
            await self._perform_sync()
            self.last_sync_time = datetime.utcnow()
            logger.info("✅ Принудительная синхронизация завершена")
            return True
        except Exception as e:
            logger.error(f"Error during force sync: {e}")
            return False
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """Получение статуса синхронизации"""
        try:
            return {
                "sync_enabled": self.sync_enabled,
                "sync_interval": self.sync_interval,
                "last_sync_time": self.last_sync_time.isoformat() if self.last_sync_time else None,
                "sync_task_running": self.sync_task is not None and not self.sync_task.done(),
                "env_file_exists": os.path.exists(self.env_file_path),
                "env_file_modified": os.path.getmtime(self.env_file_path) if os.path.exists(self.env_file_path) else None
            }
        except Exception as e:
            logger.error(f"Error getting sync status: {e}")
            return {
                "sync_enabled": False,
                "sync_interval": 0,
                "last_sync_time": None,
                "sync_task_running": False,
                "env_file_exists": False,
                "env_file_modified": None
            }
    
    async def set_sync_settings(self, enabled: bool = None, interval: int = None):
        """Настройка параметров синхронизации"""
        try:
            if enabled is not None:
                self.sync_enabled = enabled
                if enabled and not self.sync_task:
                    await self.start_auto_sync()
                elif not enabled and self.sync_task:
                    await self.stop_auto_sync()
            
            if interval is not None and interval > 0:
                self.sync_interval = interval
            
            logger.info(f"⚙️ Настройки синхронизации обновлены: enabled={self.sync_enabled}, interval={self.sync_interval}")
            return True
        except Exception as e:
            logger.error(f"Error setting sync settings: {e}")
            return False
