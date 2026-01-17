"""
Утилиты для работы с настройками пагинации
"""

import logging
from typing import Dict, Optional
from ..services.config_service import ConfigService
from ..database.database import DatabaseService

logger = logging.getLogger(__name__)

# Кэш для настроек пагинации
_pagination_cache: Dict[str, Optional[int]] = None
_cache_db_service: DatabaseService = None


async def get_pagination_settings(db_service: DatabaseService = None) -> Dict[str, Optional[int]]:
    """Получение настроек пагинации с кэшированием"""
    global _pagination_cache, _cache_db_service
    
    # Если кэш пуст или db_service изменился, обновляем кэш
    if _pagination_cache is None or (db_service is not None and db_service != _cache_db_service):
        try:
            # Если db_service не передан, создаем новый
            if db_service is None:
                db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
                await db_service.initialize()
            
            config_service = ConfigService(db_service)
            _pagination_cache = await config_service.get_pagination_settings()
            _cache_db_service = db_service
            logger.debug(f"Pagination settings loaded: {_pagination_cache}")
        except Exception as e:
            logger.error(f"Error loading pagination settings: {e}")
            # Возвращаем значения по умолчанию
            _pagination_cache = {
                "categories_per_page": 10,
                "content_per_page": 5,
                "favorites_per_page": 5
            }
    
    return _pagination_cache


def clear_pagination_cache():
    """Очистка кэша настроек пагинации"""
    global _pagination_cache, _cache_db_service
    _pagination_cache = None
    _cache_db_service = None
    logger.debug("Pagination cache cleared")

