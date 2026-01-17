"""
Middleware для логирования
"""

import logging
import time
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    """Middleware для логирования всех обновлений"""
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Обработка события с логированием"""
        
        start_time = time.time()
        
        # Получение информации о событии
        update: Update = data.get("event_update")
        user_id = None
        username = None
        event_type = "unknown"
        
        if update:
            if update.message:
                user_id = update.message.from_user.id
                username = update.message.from_user.username
                event_type = "message"
                content = f"Message: {update.message.text[:50] if update.message.text else 'Media'}"
            elif update.callback_query:
                user_id = update.callback_query.from_user.id
                username = update.callback_query.from_user.username
                event_type = "callback_query"
                content = f"Callback: {update.callback_query.data}"
            elif update.inline_query:
                user_id = update.inline_query.from_user.id
                username = update.inline_query.from_user.username
                event_type = "inline_query"
                content = f"Inline: {update.inline_query.query[:50]}"
        
        # Логирование входящего события
        logger.info(
            f"📥 {event_type.upper()} | "
            f"User: {user_id} (@{username}) | "
            f"Content: {content}"
        )
        
        try:
            # Выполнение обработчика
            result = await handler(event, data)
            
            # Логирование успешного выполнения
            execution_time = time.time() - start_time
            logger.info(
                f"✅ {event_type.upper()} | "
                f"User: {user_id} | "
                f"Time: {execution_time:.3f}s | "
                f"Status: SUCCESS"
            )
            
            return result
            
        except Exception as e:
            # Логирование ошибки
            execution_time = time.time() - start_time
            logger.error(
                f"❌ {event_type.upper()} | "
                f"User: {user_id} | "
                f"Time: {execution_time:.3f}s | "
                f"Error: {str(e)} | "
                f"Status: ERROR"
            )
            
            # Проброс ошибки дальше
            raise
