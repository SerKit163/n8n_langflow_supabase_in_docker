"""
Сервис для отправки напоминаний
"""

import logging
import asyncio
from datetime import datetime
from sqlalchemy import text
from aiogram import Bot

logger = logging.getLogger(__name__)


class ReminderService:
    """Сервис для отправки запланированных напоминаний"""
    
    def __init__(self, database_service, bot: Bot, content_service):
        self.database_service = database_service
        self.bot = bot
        self.content_service = content_service
        self.is_running = False
    
    async def start(self):
        """Запуск сервиса напоминаний"""
        self.is_running = True
        logger.info("✅ Reminder service started")
        
        while self.is_running:
            try:
                await self.check_and_send_reminders()
                await asyncio.sleep(60)  # Проверка каждую минуту
            except Exception as e:
                logger.error(f"Error in reminder service: {e}")
                await asyncio.sleep(60)
    
    async def stop(self):
        """Остановка сервиса"""
        self.is_running = False
        logger.info("Reminder service stopped")
    
    async def check_and_send_reminders(self):
        """Проверка и отправка напоминаний"""
        try:
            async with self.database_service.get_session() as session:
                # Получаем напоминания, которые пора отправить
                result = await session.execute(
                    text("""
                        SELECT id, user_id, content_id, message_text
                        FROM content_reminders
                        WHERE is_sent = 0 AND remind_at <= :now
                        LIMIT 10
                    """),
                    {"now": datetime.utcnow().isoformat()}
                )
                
                reminders = result.fetchall()
                
                for reminder in reminders:
                    reminder_id, user_id, content_id, message_text = reminder
                    
                    try:
                        # Получаем контент
                        content = await self.content_service.get_content_by_id(content_id)
                        
                        if content:
                            # Отправляем напоминание
                            from ..handlers.content import display_content
                            from aiogram.types import Message
                            
                            # Создаем фейковое сообщение для display_content
                            await self.bot.send_message(
                                user_id,
                                f"{message_text}\n\nВот контент, о котором вы просили напомнить:"
                            )
                            
                            # Помечаем как отправленное
                            await session.execute(
                                text("""
                                    UPDATE content_reminders 
                                    SET is_sent = 1, sent_at = :sent_at
                                    WHERE id = :id
                                """),
                                {"id": reminder_id, "sent_at": datetime.utcnow().isoformat()}
                            )
                            
                            logger.info(f"✅ Reminder sent to user {user_id} for content {content_id}")
                        else:
                            # Контент удален, помечаем напоминание как отправленное
                            await session.execute(
                                text("UPDATE content_reminders SET is_sent = 1 WHERE id = :id"),
                                {"id": reminder_id}
                            )
                            
                    except Exception as e:
                        logger.error(f"Error sending reminder {reminder_id}: {e}")
                        continue
                
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error checking reminders: {e}")

