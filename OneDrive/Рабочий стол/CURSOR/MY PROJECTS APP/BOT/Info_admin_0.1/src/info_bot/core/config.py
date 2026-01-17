"""
Конфигурация модуля инфо-бота
Оптимизирована для SQLite
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class DatabaseConfig(BaseModel):
    """Конфигурация базы данных (оптимизирована для SQLite)"""
    url: str = Field(default="sqlite+aiosqlite:///./info_bot.db", description="URL подключения к БД")
    echo: bool = Field(default=False, description="Логирование SQL запросов")
    pool_size: int = Field(default=5, description="Размер пула соединений (оптимизировано для SQLite)")
    max_overflow: int = Field(default=10, description="Максимальное переполнение пула (оптимизировано для SQLite)")
    pool_timeout: int = Field(default=30, description="Таймаут пула соединений")
    pool_recycle: int = Field(default=3600, description="Время переподключения соединений")
    pool_pre_ping: bool = Field(default=True, description="Проверка соединений перед использованием")


class MiniAppConfig(BaseModel):
    """Конфигурация Mini App"""
    url: str = Field(default="", description="URL Mini App")
    webhook_secret: str = Field(default="secret", description="Секрет для webhook")
    webhook_url: str = Field(default="", description="URL webhook")
    enable_analytics: bool = Field(default=True, description="Включить аналитику")
    enable_templates: bool = Field(default=True, description="Включить шаблоны")


class SecurityConfig(BaseModel):
    """Конфигурация безопасности"""
    jwt_secret_key: str = Field(default="jwt_secret_key", description="Секретный ключ для JWT")
    encryption_key: str = Field(default="encryption_key", description="Ключ шифрования")
    rate_limit_per_minute: int = Field(default=30, description="Лимит запросов в минуту")


@dataclass
class InfoBotConfig:
    """Основная конфигурация инфо-бота"""
    
    # Основные настройки
    bot_token: str
    super_admin_id: int = 0
    admin_telegram_ids: List[int] = field(default_factory=list)
    editor_telegram_ids: List[int] = field(default_factory=list)
    
    # Конфигурации компонентов
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    mini_app: MiniAppConfig = field(default_factory=MiniAppConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    
    # Настройки контента
    max_content_per_section: int = 100
    max_sections_per_bot: int = 50
    allowed_media_types: List[str] = field(
        default_factory=lambda: ['photo', 'video', 'document', 'audio', 'voice']
    )
    
    # Настройки UI
    default_language: str = "ru"
    enable_dark_theme: bool = True
    enable_notifications: bool = True
    
    # Настройки производительности (оптимизированы для SQLite)
    cache_ttl: int = 300  # 5 минут
    enable_redis_cache: bool = False  # Отключено для SQLite
    redis_url: Optional[str] = None
    
    # Настройки логирования
    log_level: str = "INFO"
    enable_file_logging: bool = True
    log_file_path: str = "logs/info_bot.log"
    
    def __post_init__(self):
        """Валидация конфигурации после инициализации"""
        if not self.bot_token:
            raise ValueError("Bot token is required")
        
        if self.super_admin_id <= 0:
            raise ValueError("Super admin ID is required and must be positive")
        
        if not self.admin_telegram_ids and not self.editor_telegram_ids:
            raise ValueError("At least one admin or editor telegram ID is required")
        
        if self.max_content_per_section <= 0:
            raise ValueError("max_content_per_section must be positive")
        
        if self.max_sections_per_bot <= 0:
            raise ValueError("max_sections_per_bot must be positive")
        
        # Валидация URL базы данных
        if not (
            self.database.url.startswith('sqlite+aiosqlite://')
            or self.database.url.startswith('postgresql+asyncpg://')
        ):
            import logging
            logger = logging.getLogger(__name__)
            logger.warning("Неподдерживаемая схема БД. Используйте sqlite+aiosqlite или postgresql+asyncpg.")
    
    def get_all_admin_ids(self) -> List[int]:
        """Получение всех ID администраторов (супер-админ + админы)"""
        all_ids = [self.super_admin_id] if self.super_admin_id > 0 else []
        all_ids.extend(self.admin_telegram_ids)
        return list(set(all_ids))  # Убираем дубликаты
    
    def get_all_editor_ids(self) -> List[int]:
        """Получение всех ID редакторов"""
        return self.editor_telegram_ids.copy()
    
    def is_admin(self, user_id: int) -> bool:
        """Проверка, является ли пользователь администратором"""
        return user_id in self.get_all_admin_ids()
    
    def is_editor(self, user_id: int) -> bool:
        """Проверка, является ли пользователь редактором"""
        return user_id in self.get_all_editor_ids()
    
    def is_super_admin(self, user_id: int) -> bool:
        """Проверка, является ли пользователь супер-администратором"""
        return user_id == self.super_admin_id
    
    def has_access(self, user_id: int) -> bool:
        """Проверка, есть ли у пользователя доступ к боту"""
        return self.is_admin(user_id) or self.is_editor(user_id)