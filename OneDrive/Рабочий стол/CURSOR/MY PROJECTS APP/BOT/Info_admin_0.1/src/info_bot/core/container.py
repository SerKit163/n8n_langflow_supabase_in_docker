"""
Dependency Injection Container
"""

from dependency_injector import containers, providers
from dependency_injector.wiring import Provide, inject

from ..database.database import DatabaseService
from ..services import (
    UserService,
    ContentService,
    SectionService,
    CategoryService,
    AnalyticsService,
    TemplateService
)
from ..services.config_service import ConfigService
from ..integration import (
    AccessControlService,
    WelcomeScreenService,
    BotIntegrationService
)
from ..mini_app.api import MiniAppAPI
from .config import InfoBotConfig


class Container(containers.DeclarativeContainer):
    """Контейнер зависимостей"""
    
    # Конфигурация
    config = providers.Configuration()
    
    # База данных
    database_service = providers.Singleton(
        DatabaseService,
        database_url=config.database.url,
        echo=config.database.echo,
        pool_size=config.database.pool_size,
        max_overflow=config.database.max_overflow,
        pool_timeout=config.database.pool_timeout,
        pool_recycle=config.database.pool_recycle,
        pool_pre_ping=config.database.pool_pre_ping,
    )
    
    # Сервисы
    user_service = providers.Factory(
        UserService,
        database_service=database_service,
        config=config,
    )
    
    content_service = providers.Factory(
        ContentService,
        database_service=database_service,
        config=config,
    )
    
    section_service = providers.Factory(
        SectionService,
        database_service=database_service,
        config=config,
    )
    
    category_service = providers.Factory(
        CategoryService,
        database_service=database_service,
        config=config,
    )
    
    analytics_service = providers.Factory(
        AnalyticsService,
        database_service=database_service,
        config=config,
    )
    
    template_service = providers.Factory(
        TemplateService,
        database_service=database_service,
        config=config,
    )
    
    config_service = providers.Factory(
        ConfigService,
        database_service=database_service,
    )
    
    # Сервисы интеграции
    access_control_service = providers.Factory(
        AccessControlService,
        database_service=database_service,
    )
    
    welcome_screen_service = providers.Factory(
        WelcomeScreenService,
        database_service=database_service,
        access_control=access_control_service,
    )
    
    bot_integration_service = providers.Factory(
        BotIntegrationService,
        database_service=database_service,
        access_control=access_control_service,
        welcome_screen=welcome_screen_service,
    )
    
    # Mini App API
    mini_app_api = providers.Factory(
        MiniAppAPI,
        user_service=user_service,
        content_service=content_service,
        section_service=section_service,
        analytics_service=analytics_service,
        template_service=template_service,
        config=config,
    )