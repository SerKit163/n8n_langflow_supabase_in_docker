"""
Обработчики сообщений и команд
"""

from .start import register_start_handlers, register_media_handlers
from .callback import register_callback_handlers
from .admin import register_admin_handlers
from .admin_fsm import register_admin_fsm_handlers
from .content import register_content_handlers
from .favorites import register_favorites_handlers
from .integration_handlers import register_integration_handlers
from .callback_handlers import register_callback_handlers as register_custom_callback_handlers


def register_handlers(
    dp,
    user_service,
    content_service, 
    section_service,
    category_service,
    favorite_service,
    config,
    access_control_service=None,
    welcome_screen_service=None,
    bot_integration_service=None,
    admin_service=None,
    database_service=None
):
    """Регистрация всех обработчиков"""
    
    # Регистрация обработчиков
    # ВАЖНО: 
    # 1. FSM обработчики должны быть зарегистрированы ПЕРВЫМИ, но с правильными фильтрами
    # 2. favorites должен быть зарегистрирован ПЕРЕД start, чтобы перехватывать кнопку "Избранное"
    # 3. start_handlers должен быть зарегистрирован ПОСЛЕ content_handlers, но проверять FSM состояние
    register_favorites_handlers(dp, user_service, content_service, favorite_service, config)
    register_content_handlers(dp, user_service, content_service, section_service, config)  # FSM обработчики с фильтрами состояния
    register_start_handlers(dp, user_service, section_service, category_service, config, bot_integration_service)
    register_callback_handlers(dp, section_service, category_service, content_service, config, database_service)
    register_admin_handlers(dp, user_service, content_service, section_service, config, access_control_service)
    register_admin_fsm_handlers(dp, user_service, content_service, section_service, category_service, config)
    
    # Регистрация медиа-обработчиков (только для админов)
    if admin_service and database_service:
        register_media_handlers(dp, user_service, admin_service, database_service)
    
    # Регистрация обработчиков интеграции
    if access_control_service and welcome_screen_service and bot_integration_service:
        register_integration_handlers(
            dp, 
            access_control_service, 
            welcome_screen_service, 
            bot_integration_service, 
            config
        )
    
    # Регистрация пользовательских callback обработчиков
    if database_service and content_service:
        register_custom_callback_handlers(dp, database_service, content_service)
