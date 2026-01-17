"""
Основной класс модуля инфо-бота
"""

import logging
from typing import Optional, List
from aiogram import Bot, Dispatcher, Router
from aiogram.types import BotCommand, WebAppInfo
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

from .config import InfoBotConfig
from .container import Container
from ..database.database import DatabaseService
from ..handlers import register_handlers
from ..services import UserService, ContentService, SectionService, CategoryService
from ..middleware.logging_middleware import LoggingMiddleware
from ..middleware.rate_limit_middleware import RateLimitMiddleware
# from ..mini_app import create_mini_app  # Пока не используется


logger = logging.getLogger(__name__)


class InfoBotModule:
    """
    Основной класс модуля инфо-бота
    
    Предоставляет функционал инфо-бота как отдельный модуль,
    который можно легко интегрировать в любой Telegram бот.
    
    Пример использования в отдельном боте:
        ```python
        info_config = InfoBotConfig(...)
        info_module = InfoBotModule(info_config, register_commands=False)
        await info_module.initialize(bot, dp)
        # Команды не будут перезаписаны, модуль просто добавит свои обработчики
        ```
    
    Пример использования как самостоятельный бот:
        ```python
        info_config = InfoBotConfig(...)
        info_module = InfoBotModule(info_config)  # register_commands=True по умолчанию
        await info_module.initialize(bot, dp)
        # Команды будут установлены автоматически
        ```
    """
    
    def __init__(self, config: InfoBotConfig, register_commands: bool = True, module_router: Optional[Router] = None):
        """
        Инициализация модуля
        
        Args:
            config: Конфигурация модуля
            register_commands: Автоматически регистрировать команды бота (True) или нет (False)
                              Если False, команды можно получить через get_commands() и установить вручную
            module_router: Опциональный Router для изоляции обработчиков модуля
                          Если None, обработчики регистрируются напрямую в Dispatcher
        """
        self.config = config
        self.bot: Optional[Bot] = None
        self.dp: Optional[Dispatcher] = None
        self.container: Optional[Container] = None
        self.database_service: Optional[DatabaseService] = None
        self.register_commands: bool = register_commands
        self.module_router: Optional[Router] = module_router
        self.is_module_mode: bool = module_router is not None
        
        # Инициализация логгера
        self._setup_logging()
        
    def _setup_logging(self):
        """Настройка логирования"""
        logging.basicConfig(
            level=getattr(logging, self.config.log_level.upper()),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(self.config.log_file_path) if self.config.enable_file_logging else logging.NullHandler()
            ]
        )
        
    async def initialize(self, bot: Bot, dp: Dispatcher) -> None:
        """
        Инициализация модуля
        
        Args:
            bot: Экземпляр бота
            dp: Диспетчер (или Router, если используется module_mode)
        """
        try:
            self.bot = bot
            self.dp = dp
            
            # Инициализация контейнера зависимостей
            self.container = Container()
            
            # Настройка конфигурации для контейнера
            config_dict = {
                "database": {
                    "url": self.config.database.url,
                    "echo": self.config.database.echo,
                    "pool_size": self.config.database.pool_size,
                    "max_overflow": self.config.database.max_overflow,
                    "pool_timeout": self.config.database.pool_timeout,
                    "pool_recycle": self.config.database.pool_recycle,
                    "pool_pre_ping": self.config.database.pool_pre_ping,
                },
                "security": {
                    "jwt_secret_key": self.config.security.jwt_secret_key,
                    "rate_limit_per_minute": self.config.security.rate_limit_per_minute,
                },
                "mini_app": {
                    "webhook_secret": self.config.mini_app.webhook_secret,
                }
            }
            self.container.config.from_dict(config_dict)
            
            # Инициализация базы данных
            self.database_service = self.container.database_service()
            await self.database_service.initialize()
            
            # Создание сервисов
            user_service = self.container.user_service()
            content_service = self.container.content_service()
            section_service = self.container.section_service()
            category_service = self.container.category_service()
            
            # Создание сервиса избранного
            from ..services.favorite_service import FavoriteService
            favorite_service = FavoriteService(self.database_service, self.config)
            
            # Создание сервисов интеграции
            access_control_service = self.container.access_control_service()
            welcome_screen_service = self.container.welcome_screen_service()
            # bot_integration_service = self.container.bot_integration_service()  # Отключено для предотвращения автоматического создания админов
            
            # Создание сервиса администрирования
            from ..services.admin_service import AdminService
            admin_service = AdminService(self.database_service)
            
            # Определяем куда регистрировать обработчики
            # В aiogram 3.x Dispatcher наследуется от Router, так что можем использовать оба
            target_router = self.module_router if self.is_module_mode else self.dp
            
            # Добавление middleware (только если не модульный режим, так как middleware регистрируется на Dispatcher)
            if not self.is_module_mode:
                self._setup_middleware()
            
            # Регистрация обработчиков
            register_handlers(
                target_router,
                user_service,
                content_service,
                section_service,
                category_service,
                favorite_service,
                self.config,
                access_control_service,
                welcome_screen_service,
                None,  # bot_integration_service отключен
                admin_service,
                self.database_service
            )
            
            # Если используем module_router, подключаем его к основному диспетчеру
            if self.is_module_mode:
                dp.include_router(self.module_router)
                logger.info("✅ Info Bot Module handlers registered to isolated router")
            
            # Настройка команд бота (только если register_commands=True)
            if self.register_commands:
                await self._setup_bot_commands()
            else:
                logger.info("📋 Bot commands registration skipped (module mode)")
            
            logger.info("✅ Info Bot Module initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Info Bot Module: {e}")
            raise
    
    def _setup_middleware(self):
        """Настройка middleware"""
        # Middleware для логирования
        self.dp.message.middleware(LoggingMiddleware())
        self.dp.callback_query.middleware(LoggingMiddleware())
        self.dp.inline_query.middleware(LoggingMiddleware())
        
        # Middleware для rate limiting
        rate_limit_middleware = RateLimitMiddleware(
            requests_per_minute=self.config.security.rate_limit_per_minute
        )
        self.dp.message.middleware(rate_limit_middleware)
        self.dp.callback_query.middleware(rate_limit_middleware)
        self.dp.inline_query.middleware(rate_limit_middleware)
        
        logger.info("🔧 Middleware configured")
    
    async def _setup_bot_commands(self):
        """Настройка команд бота"""
        commands = self.get_commands()
        await self.bot.set_my_commands(commands)
        logger.info(f"📋 Bot commands configured ({len(commands)} commands)")
        
    async def create_mini_app(self) -> web.Application:
        """
        Создание Mini App для админки
        
        Returns:
            aiohttp web application
        """
        if not self.container:
            raise RuntimeError("Module not initialized. Call initialize() first.")
            
        return create_mini_app(self.config)
    
    async def setup_webhook(self, app: web.Application, webhook_path: str = "/webhook"):
        """
        Настройка webhook для Mini App
        
        Args:
            app: aiohttp приложение
            webhook_path: Путь для webhook
        """
        if not self.dp:
            raise RuntimeError("Module not initialized. Call initialize() first.")
            
        # Создание обработчика webhook
        webhook_handler = SimpleRequestHandler(
            dispatcher=self.dp,
            bot=self.bot,
            secret_token=self.config.mini_app.webhook_secret
        )
        
        # Регистрация webhook
        webhook_handler.register(app, path=webhook_path)
        setup_application(app, self.dp, bot=self.bot)
        
    async def shutdown(self):
        """Корректное завершение работы модуля"""
        try:
            if self.database_service:
                await self.database_service.close()
            logger.info("✅ Info Bot Module shutdown completed")
        except Exception as e:
            logger.error(f"❌ Error during shutdown: {e}")
    
    def get_admin_commands(self) -> List[BotCommand]:
        """Получение команд для админов"""
        return [
            BotCommand(command="admin", description="⚙️ Админ панель"),
            BotCommand(command="stats", description="📊 Статистика"),
            BotCommand(command="users", description="👥 Пользователи"),
            BotCommand(command="content", description="📝 Управление контентом"),
        ]
    
    def get_user_commands(self) -> List[BotCommand]:
        """Получение команд для пользователей"""
        return [
            BotCommand(command="start", description="🚀 Запустить бота"),
            BotCommand(command="help", description="❓ Помощь"),
            BotCommand(command="menu", description="📋 Главное меню"),
            BotCommand(command="favorites", description="❤️ Избранное"),
        ]
    
    def get_commands(self, include_admin: bool = True) -> List[BotCommand]:
        """
        Получение всех команд модуля (без их установки)
        
        Args:
            include_admin: Включить команды для админов
            
        Returns:
            Список команд бота
        """
        commands = self.get_user_commands()
        
        if include_admin and self.config.admin_telegram_ids:
            admin_commands = self.get_admin_commands()
            commands.extend(admin_commands)
        
        return commands
    
    def get_module_router(self) -> Router:
        """
        Получение изолированного Router модуля
        
        Returns:
            Router с обработчиками модуля (если используется module_mode)
        """
        if not self.is_module_mode:
            raise RuntimeError("Module router is only available in module mode. "
                             "Initialize with module_router parameter to enable.")
        return self.module_router
    
    @property
    def is_initialized(self) -> bool:
        """Проверка инициализации модуля"""
        return all([
            self.bot is not None,
            self.dp is not None,
            self.container is not None,
            self.database_service is not None
        ])
    
    def get_module_info(self) -> dict:
        """Получение информации о модуле"""
        return {
            "name": "Info Bot Module",
            "version": "0.1.0",
            "initialized": self.is_initialized,
            "database": self.database_service.get_database_info() if self.database_service else None,
            "admin_count": len(self.config.admin_telegram_ids),
            "features": [
                "Модульная архитектура",
                "SQLite база данных",
                "Mini App админка",
                "Аналитика",
                "Система шаблонов",
                "Rate limiting",
                "Логирование"
            ]
        }