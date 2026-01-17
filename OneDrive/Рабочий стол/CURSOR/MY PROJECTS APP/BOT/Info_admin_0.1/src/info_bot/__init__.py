"""
Основной модуль инфо-бота
"""

from .core.info_bot import InfoBotModule
from .core.config import InfoBotConfig
from .database.models import Base
from .handlers import register_handlers
# from .mini_app import create_mini_app  # Пока не используется

__all__ = [
    "InfoBotModule",
    "InfoBotConfig", 
    "Base",
    "register_handlers",
    # "create_mini_app",  # Пока не используется
]
