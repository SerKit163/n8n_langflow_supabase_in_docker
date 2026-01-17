"""
Сервис приветственного окна для первого подключения
"""

import logging
from typing import Optional, Dict, Any
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from ..database.models import Admin, BotSettings
from ..database.database import DatabaseService
from .access_control import AccessControlService, UserRole
from sqlalchemy import select

logger = logging.getLogger(__name__)


class WelcomeStates(StatesGroup):
    """Состояния приветственного экрана"""
    WAITING_TOKEN = State()
    WAITING_ADMIN_ID = State()
    CONFIGURATION_COMPLETE = State()


class WelcomeScreenService:
    """Сервис приветственного окна"""
    
    def __init__(self, database_service: DatabaseService, access_control: AccessControlService):
        self.db_service = database_service
        self.access_control = access_control
    
    async def check_first_run(self) -> bool:
        """Проверка, является ли это первым запуском"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, есть ли админы в базе
                from sqlalchemy import func
                admin_count = await session.scalar(
                    select(func.count(Admin.id))
                )
                
                # Проверяем, есть ли настройки бота
                bot_settings = await session.execute(
                    select(BotSettings).limit(1)
                )
                
                return admin_count == 0 or bot_settings.scalar_one_or_none() is None
                
        except Exception as e:
            logger.error(f"Error checking first run: {e}")
            return True  # В случае ошибки считаем, что это первый запуск
    
    async def show_welcome_message(self, bot: Bot, chat_id: int) -> None:
        """Показ приветственного сообщения"""
        welcome_text = """
🎉 <b>Добро пожаловать в Info Bot!</b>

Это ваш первый запуск. Давайте настроим бота для работы.

<b>Что нужно сделать:</b>
1️⃣ Ввести токен бота
2️⃣ Добавить первого администратора
3️⃣ Настроить основные параметры

Нажмите кнопку ниже, чтобы начать настройку.
        """
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Начать настройку", callback_data="welcome_start_setup")],
            [InlineKeyboardButton(text="❓ Помощь", callback_data="welcome_help")]
        ])
        
        await bot.send_message(
            chat_id=chat_id,
            text=welcome_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def show_token_input(self, bot: Bot, chat_id: int) -> None:
        """Показ формы ввода токена"""
        token_text = """
🔑 <b>Введите токен бота</b>

Отправьте токен вашего бота, полученный от @BotFather.

<b>Формат:</b> <code>1234567890:ABCdefGHIjklMNOpqrsTUVwxyz</code>

<b>Как получить токен:</b>
1. Найдите @BotFather в Telegram
2. Отправьте команду /newbot
3. Следуйте инструкциям
4. Скопируйте полученный токен
        """
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отмена", callback_data="welcome_cancel")]
        ])
        
        await bot.send_message(
            chat_id=chat_id,
            text=token_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def show_admin_input(self, bot: Bot, chat_id: int) -> None:
        """Показ формы ввода ID администратора"""
        admin_text = """
👑 <b>Добавьте первого администратора</b>

Отправьте Telegram ID пользователя, который будет администратором.

<b>Как узнать свой Telegram ID:</b>
1. Найдите @userinfobot в Telegram
2. Отправьте ему любое сообщение
3. Скопируйте ваш ID (число)

<b>Формат:</b> <code>123456789</code>
        """
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отмена", callback_data="welcome_cancel")]
        ])
        
        await bot.send_message(
            chat_id=chat_id,
            text=admin_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def validate_bot_token(self, token: str) -> bool:
        """Валидация токена бота"""
        try:
            from aiogram import Bot
            bot = Bot(token=token)
            bot_info = await bot.get_me()
            await bot.session.close()
            return True
        except Exception as e:
            logger.error(f"Invalid bot token: {e}")
            return False
    
    async def save_bot_token(self, token: str) -> bool:
        """Сохранение токена бота"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, есть ли уже настройки
                existing_settings = await session.execute(
                    select(BotSettings).limit(1)
                )
                settings = existing_settings.scalar_one_or_none()
                
                if not settings:
                    settings = BotSettings(
                        bot_token=token,
                        is_active=True
                    )
                    session.add(settings)
                else:
                    settings.bot_token = token
                    settings.is_active = True
                
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving bot token: {e}")
            return False
    
    async def create_first_admin(self, telegram_id: int, username: str = "", first_name: str = "", last_name: str = "") -> bool:
        """Создание первого администратора"""
        try:
            async with self.db_service.get_session() as session:
                admin = Admin(
                    telegram_id=telegram_id,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    role=UserRole.SUPER_ADMIN.value,
                    is_active=True
                )
                session.add(admin)
                await session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error creating first admin: {e}")
            return False
    
    async def show_completion_message(self, bot: Bot, chat_id: int) -> None:
        """Показ сообщения о завершении настройки"""
        completion_text = """
✅ <b>Настройка завершена!</b>

Ваш Info Bot готов к работе!

<b>Что теперь доступно:</b>
🔧 Админ-панель - управление контентом
📊 Аналитика - статистика использования
👥 Управление пользователями
⚙️ Настройки системы

<b>Команды:</b>
/start - запустить бота
/admin - админ-панель
/help - помощь

Добро пожаловать в Info Bot! 🎉
        """
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔧 Админ-панель", callback_data="admin_panel")],
            [InlineKeyboardButton(text="📊 Аналитика", callback_data="analytics")],
            [InlineKeyboardButton(text="❓ Помощь", callback_data="help")]
        ])
        
        await bot.send_message(
            chat_id=chat_id,
            text=completion_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def handle_welcome_callback(self, callback: CallbackQuery, state: FSMContext) -> None:
        """Обработка callback'ов приветственного экрана"""
        data = callback.data
        
        if data == "welcome_start_setup":
            await state.set_state(WelcomeStates.WAITING_TOKEN)
            await self.show_token_input(callback.bot, callback.message.chat.id)
            await callback.answer()
            
        elif data == "welcome_help":
            help_text = """
❓ <b>Помощь по настройке</b>

<b>Что такое Info Bot?</b>
Info Bot - это система для создания информационных ботов с админ-панелью.

<b>Основные возможности:</b>
• Управление разделами и категориями
• Создание контента с медиа
• Аналитика пользователей
• Система избранного
• Админ-панель

<b>Поддержка:</b>
Если у вас есть вопросы, обратитесь к документации или создайте issue в репозитории.
            """
            await callback.message.edit_text(
                text=help_text,
                parse_mode="HTML"
            )
            await callback.answer()
            
        elif data == "welcome_cancel":
            await state.clear()
            await callback.message.edit_text(
                text="❌ Настройка отменена. Используйте /start для повторного запуска.",
                parse_mode="HTML"
            )
            await callback.answer()
