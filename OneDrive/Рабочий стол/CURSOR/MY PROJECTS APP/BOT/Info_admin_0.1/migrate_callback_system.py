"""
Миграция для системы callback-шаблонов
"""

import asyncio
import logging
from sqlalchemy import text
from src.info_bot.database.database import DatabaseService
from src.info_bot.database.callback_templates import (
    CallbackTemplate, ContentReaction, CategorySubscription,
    ContentReminder, BonusCode, BonusCodeUsage, CallbackAnalytics
)
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def migrate():
    """Создание таблиц и заполнение шаблонами"""
    
    db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
    await db_service.initialize()
    
    async with db_service.get_session() as session:
        # Создаем таблицы
        await session.execute(text("""
            CREATE TABLE IF NOT EXISTS callback_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                callback_pattern VARCHAR(100) NOT NULL,
                button_text VARCHAR(100) NOT NULL,
                icon VARCHAR(10),
                category VARCHAR(50) NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                requires_params BOOLEAN DEFAULT 0,
                param_description VARCHAR(200),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """))
        
        await session.execute(text("""
            CREATE TABLE IF NOT EXISTS content_reactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content_id INTEGER NOT NULL,
                reaction_type VARCHAR(20) NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(telegram_id),
                FOREIGN KEY (content_id) REFERENCES contents(id),
                UNIQUE(user_id, content_id, reaction_type)
            )
        """))
        
        await session.execute(text("""
            CREATE TABLE IF NOT EXISTS category_subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category_id INTEGER NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                notify_on_new_post BOOLEAN DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(telegram_id),
                FOREIGN KEY (category_id) REFERENCES categories(id),
                UNIQUE(user_id, category_id)
            )
        """))
        
        await session.execute(text("""
            CREATE TABLE IF NOT EXISTS content_reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content_id INTEGER NOT NULL,
                remind_at DATETIME NOT NULL,
                is_sent BOOLEAN DEFAULT 0,
                message_text TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                sent_at DATETIME,
                FOREIGN KEY (user_id) REFERENCES users(telegram_id),
                FOREIGN KEY (content_id) REFERENCES contents(id)
            )
        """))
        
        await session.execute(text("""
            CREATE TABLE IF NOT EXISTS bonus_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(50) UNIQUE NOT NULL,
                description TEXT,
                bonus_type VARCHAR(50) NOT NULL,
                bonus_value FLOAT,
                max_uses INTEGER,
                current_uses INTEGER DEFAULT 0,
                expires_at DATETIME,
                is_active BOOLEAN DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """))
        
        await session.execute(text("""
            CREATE TABLE IF NOT EXISTS bonus_code_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                bonus_code_id INTEGER NOT NULL,
                used_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(telegram_id),
                FOREIGN KEY (bonus_code_id) REFERENCES bonus_codes(id)
            )
        """))
        
        await session.execute(text("""
            CREATE TABLE IF NOT EXISTS callback_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content_id INTEGER,
                callback_type VARCHAR(50) NOT NULL,
                callback_data VARCHAR(200) NOT NULL,
                success BOOLEAN DEFAULT 1,
                error_message TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(telegram_id),
                FOREIGN KEY (content_id) REFERENCES contents(id)
            )
        """))
        
        await session.commit()
        logger.info("✅ Таблицы созданы успешно")
        
        # Добавляем шаблоны
        templates = [
            # 1. Реакции
            {
                'name': 'Реакция: Полезно',
                'description': 'Пользователь отмечает контент как полезный',
                'callback_pattern': 'reaction:useful',
                'button_text': '👍 Полезно',
                'icon': '👍',
                'category': 'reactions',
                'requires_params': False,
                'param_description': 'ID поста добавится автоматически'
            },
            {
                'name': 'Реакция: Лайк',
                'description': 'Пользователь ставит лайк контенту',
                'callback_pattern': 'reaction:like',
                'button_text': '❤️ Нравится',
                'icon': '❤️',
                'category': 'reactions',
                'requires_params': False,
                'param_description': 'ID поста добавится автоматически'
            },
            
            # 2. Подписки
            {
                'name': 'Подписаться на категорию',
                'description': 'Подписка на уведомления о новых постах в категории',
                'callback_pattern': 'subscribe:category',
                'button_text': '🔔 Подписаться',
                'icon': '🔔',
                'category': 'subscriptions',
                'requires_params': True,
                'param_description': 'ID категории добавится автоматически'
            },
            
            # 3. Напоминания
            {
                'name': 'Напомнить через 1 час',
                'description': 'Напоминание о контенте через 1 час',
                'callback_pattern': 'remind:1h',
                'button_text': '⏰ Напомнить через час',
                'icon': '⏰',
                'category': 'reminders',
                'requires_params': False,
                'param_description': 'ID поста добавится автоматически'
            },
            {
                'name': 'Напомнить завтра',
                'description': 'Напоминание о контенте завтра',
                'callback_pattern': 'remind:24h',
                'button_text': '📅 Напомнить завтра',
                'icon': '📅',
                'category': 'reminders',
                'requires_params': False,
                'param_description': 'ID поста добавится автоматически'
            },
            
            # 4. Похожие посты
            {
                'name': 'Показать похожие',
                'description': 'Показать похожие посты из этой категории',
                'callback_pattern': 'related:category',
                'button_text': '📚 Похожие материалы',
                'icon': '📚',
                'category': 'navigation',
                'requires_params': True,
                'param_description': 'ID категории добавится автоматически'
            },
            
            # 5. Бонусы
            {
                'name': 'Получить бонус',
                'description': 'Активация промокода или бонуса',
                'callback_pattern': 'bonus:claim',
                'button_text': '🎁 Получить бонус',
                'icon': '🎁',
                'category': 'bonuses',
                'requires_params': True,
                'param_description': 'Промокод (например: WELCOME2024)'
            }
        ]
        
        for template in templates:
            template_data = {
                **template,
                'is_active': template.get('is_active', 1),
                'requires_params': 1 if template.get('requires_params', False) else 0,
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat()
            }
            await session.execute(
                text("""
                    INSERT INTO callback_templates 
                    (name, description, callback_pattern, button_text, icon, category, 
                     is_active, requires_params, param_description, created_at, updated_at)
                    VALUES (:name, :description, :callback_pattern, :button_text, :icon, 
                            :category, :is_active, :requires_params, :param_description, 
                            :created_at, :updated_at)
                """),
                template_data
            )
        
        await session.commit()
        logger.info(f"✅ Добавлено {len(templates)} шаблонов")
        
        # Добавляем тестовые бонус-коды
        test_bonuses = [
            {
                'code': 'WELCOME2024',
                'description': 'Приветственный бонус для новых пользователей',
                'bonus_type': 'points',
                'bonus_value': 100.0,
                'max_uses': None,
                'expires_at': None
            },
            {
                'code': 'PREMIUM30',
                'description': '30 дней премиум подписки',
                'bonus_type': 'premium',
                'bonus_value': 30.0,
                'max_uses': 50,
                'expires_at': (datetime.now() + timedelta(days=30)).isoformat()
            }
        ]
        
        for bonus in test_bonuses:
            bonus_data = {
                **bonus,
                'current_uses': 0,
                'is_active': 1,
                'created_at': datetime.now().isoformat()
            }
            await session.execute(
                text("""
                    INSERT INTO bonus_codes 
                    (code, description, bonus_type, bonus_value, max_uses, expires_at,
                     current_uses, is_active, created_at)
                    VALUES (:code, :description, :bonus_type, :bonus_value, :max_uses, :expires_at,
                            :current_uses, :is_active, :created_at)
                """),
                bonus_data
            )
        
        await session.commit()
        logger.info(f"✅ Добавлено {len(test_bonuses)} тестовых бонус-кодов")
        
        logger.info("🎉 Миграция завершена успешно!")


if __name__ == "__main__":
    asyncio.run(migrate())

