"""
Middleware для ограничения частоты запросов
"""

import logging
import time
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update, Message
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseMiddleware):
    """Middleware для ограничения частоты запросов"""
    
    def __init__(self, requests_per_minute: int = 30):
        self.requests_per_minute = requests_per_minute
        self.user_requests = defaultdict(deque)
        self.blocked_users = set()
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Обработка события с проверкой rate limit"""
        
        update: Update = data.get("event_update")
        if not update:
            return await handler(event, data)
        
        # Получение ID пользователя
        user_id = None
        if update.message:
            user_id = update.message.from_user.id
        elif update.callback_query:
            user_id = update.callback_query.from_user.id
        elif update.inline_query:
            user_id = update.inline_query.from_user.id
        
        if not user_id:
            return await handler(event, data)
        
        # Проверка блокировки
        if user_id in self.blocked_users:
            logger.warning(f"🚫 Rate limit exceeded for user {user_id}")
            
            # Отправка сообщения о блокировке (только для сообщений)
            if update.message:
                try:
                    await update.message.answer(
                        "⏰ Слишком много запросов! Подождите минуту и попробуйте снова."
                    )
                except Exception as e:
                    logger.error(f"Error sending rate limit message: {e}")
            
            return  # Блокируем обработку
        
        # Проверка частоты запросов
        current_time = time.time()
        user_requests = self.user_requests[user_id]
        
        # Удаление старых запросов (старше минуты)
        while user_requests and current_time - user_requests[0] > 60:
            user_requests.popleft()
        
        # Проверка лимита
        if len(user_requests) >= self.requests_per_minute:
            # Блокировка пользователя на 1 минуту
            self.blocked_users.add(user_id)
            
            # Автоматическая разблокировка через минуту
            async def unblock_user():
                await asyncio.sleep(60)
                self.blocked_users.discard(user_id)
                logger.info(f"🔓 User {user_id} unblocked from rate limit")
            
            import asyncio
            asyncio.create_task(unblock_user())
            
            logger.warning(f"🚫 Rate limit exceeded for user {user_id}, blocking for 1 minute")
            
            # Отправка сообщения о блокировке
            if update.message:
                try:
                    await update.message.answer(
                        "⏰ Слишком много запросов! Вы заблокированы на 1 минуту."
                    )
                except Exception as e:
                    logger.error(f"Error sending rate limit message: {e}")
            
            return  # Блокируем обработку
        
        # Добавление текущего запроса
        user_requests.append(current_time)
        
        # Продолжение обработки
        return await handler(event, data)
