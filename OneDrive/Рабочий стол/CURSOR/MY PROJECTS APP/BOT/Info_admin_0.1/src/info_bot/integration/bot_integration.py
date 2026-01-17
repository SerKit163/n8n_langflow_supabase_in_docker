"""
Сервис интеграции админ-панели с чат-ботом
"""

import logging
from typing import Optional, Dict, Any, List
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from ..database.models import Section, Category, Content, User
from ..database.database import DatabaseService
from .access_control import AccessControlService, UserRole
from .welcome_screen import WelcomeScreenService, WelcomeStates
from sqlalchemy import select

logger = logging.getLogger(__name__)


class BotIntegrationService:
    """Сервис интеграции с ботом"""
    
    def __init__(self, database_service: DatabaseService, access_control: AccessControlService, welcome_screen: WelcomeScreenService):
        self.db_service = database_service
        self.access_control = access_control
        self.welcome_screen = welcome_screen
    
    async def handle_start_command(self, message: Message, state: FSMContext) -> None:
        """Обработка команды /start"""
        user_id = message.from_user.id
        
        # Проверяем, первый ли это запуск
        if await self.welcome_screen.check_first_run():
            await self.welcome_screen.show_welcome_message(message.bot, message.chat.id)
            return
        
        # Получаем информацию о пользователе
        user_info = await self.access_control.get_user_role_info(user_id)
        
        # Создаем или обновляем пользователя в базе
        await self._create_or_update_user(message.from_user)
        
        # Показываем главное меню в зависимости от роли
        if user_info["can_manage_content"] or user_info["can_access_settings"]:
            await self._show_admin_menu(message, user_info)
        else:
            await self._show_user_menu(message)
    
    async def handle_admin_command(self, message: Message, state: FSMContext) -> None:
        """Обработка команды /admin"""
        user_id = message.from_user.id
        
        # Проверяем права доступа
        if not await self.access_control.is_admin(user_id):
            await message.answer(
                "❌ У вас нет прав для доступа к админ-панели.\n\n"
                "Обратитесь к администратору для получения доступа.",
                parse_mode="HTML"
            )
            return
        
        user_info = await self.access_control.get_user_role_info(user_id)
        await self._show_admin_menu(message, user_info)
    
    async def _create_or_update_user(self, user) -> None:
        """Создание или обновление пользователя в базе"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, существует ли пользователь
                existing_user = await session.execute(
                    select(User).where(User.telegram_id == user.id)
                )
                db_user = existing_user.scalar_one_or_none()
                
                if not db_user:
                    # Создаем нового пользователя
                    db_user = User(
                        telegram_id=user.id,
                        username=user.username,
                        first_name=user.first_name or "",
                        last_name=user.last_name or "",
                        is_bot=user.is_bot or False,
                        language_code=user.language_code,
                        is_premium=getattr(user, 'is_premium', False)
                    )
                    session.add(db_user)
                else:
                    # Обновляем существующего пользователя
                    db_user.username = user.username
                    db_user.first_name = user.first_name or ""
                    db_user.last_name = user.last_name or ""
                    db_user.language_code = user.language_code
                    db_user.is_premium = getattr(user, 'is_premium', False)
                
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error creating/updating user: {e}")
    
    async def _show_admin_menu(self, message: Message, user_info: Dict[str, Any]) -> None:
        """Показ админского меню"""
        role_emoji = {
            "super_admin": "👑",
            "admin": "🔧",
            "content_manager": "📝"
        }
        
        role_name = {
            "super_admin": "Супер-администратор",
            "admin": "Администратор", 
            "content_manager": "Менеджер контента"
        }
        
        emoji = role_emoji.get(user_info["role"], "👤")
        role = role_name.get(user_info["role"], "Пользователь")
        
        menu_text = f"""
{emoji} <b>Админ-панель Info Bot</b>

<b>Ваша роль:</b> {role}
<b>Статус:</b> {'🟢 Активен' if user_info['is_active'] else '🔴 Неактивен'}

<b>Доступные функции:</b>
        """
        
        keyboard_buttons = []
        
        # Кнопки в зависимости от прав
        if user_info["can_manage_content"]:
            keyboard_buttons.extend([
                [InlineKeyboardButton(text="📂 Разделы", callback_data="admin_sections")],
                [InlineKeyboardButton(text="📁 Категории", callback_data="admin_categories")],
                [InlineKeyboardButton(text="📄 Контент", callback_data="admin_content")]
            ])
        
        if user_info["can_view_analytics"]:
            keyboard_buttons.append([InlineKeyboardButton(text="📊 Аналитика", callback_data="admin_analytics")])
        
        if user_info["can_access_settings"]:
            keyboard_buttons.extend([
                [InlineKeyboardButton(text="⚙️ Настройки", callback_data="admin_settings")],
                [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")]
            ])
        
        # Общие кнопки
        keyboard_buttons.extend([
            [InlineKeyboardButton(text="🌐 Веб-админка", callback_data="admin_web_panel")],
            [InlineKeyboardButton(text="❓ Помощь", callback_data="admin_help")]
        ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await message.answer(
            text=menu_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def _show_user_menu(self, message: Message) -> None:
        """Показ пользовательского меню"""
        # Получаем активные разделы
        sections = await self._get_active_sections()
        
        if not sections:
            await message.answer(
                "📭 <b>Контент пока недоступен</b>\n\n"
                "Администратор еще не добавил разделы с информацией.\n"
                "Попробуйте позже или обратитесь к администратору.",
                parse_mode="HTML"
            )
            return
        
        menu_text = """
📚 <b>Добро пожаловать в Info Bot!</b>

Выберите раздел для просмотра информации:
        """
        
        keyboard_buttons = []
        for section in sections[:10]:  # Ограничиваем количество кнопок
            emoji = section.get('emoji', '📁')
            title = section.get('title', 'Без названия')
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=f"{emoji} {title}",
                    callback_data=f"section_{section['id']}"
                )
            ])
        
        # Дополнительные кнопки
        keyboard_buttons.extend([
            [InlineKeyboardButton(text="❤️ Избранное", callback_data="user_favorites")],
            [InlineKeyboardButton(text="❓ Помощь", callback_data="user_help")]
        ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await message.answer(
            text=menu_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def _get_active_sections(self) -> List[Dict[str, Any]]:
        """Получение активных разделов"""
        try:
            async with self.db_service.get_session() as session:
                sections_result = await session.execute(
                    select(Section)
                    .where(Section.is_active == True)
                    .order_by(Section.order_index, Section.created_at)
                )
                sections = sections_result.scalars().all()
                
                return [
                    {
                        "id": section.id,
                        "title": section.title,
                        "emoji": section.emoji,
                        "description": section.description
                    }
                    for section in sections
                ]
                
        except Exception as e:
            logger.error(f"Error getting active sections: {e}")
            return []
    
    async def handle_section_callback(self, callback: CallbackQuery, section_id: int) -> None:
        """Обработка выбора раздела"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем раздел
                section_result = await session.execute(
                    select(Section).where(Section.id == section_id)
                )
                section = section_result.scalar_one_or_none()
                
                if not section or not section.is_active:
                    await callback.answer("❌ Раздел не найден или неактивен", show_alert=True)
                    return
                
                # Получаем категории раздела
                categories_result = await session.execute(
                    select(Category)
                    .where(Category.section_id == section_id, Category.is_active == True)
                    .order_by(Category.order_index, Category.created_at)
                )
                categories = categories_result.scalars().all()
                
                # Получаем контент без категории
                content_result = await session.execute(
                    select(Content)
                    .where(Content.section_id == section_id, Content.category_id.is_(None), Content.is_active == True)
                    .order_by(Content.order_index, Content.created_at)
                )
                content_without_category = content_result.scalars().all()
                
                # Формируем сообщение
                section_text = f"""
{section.emoji} <b>{section.title}</b>

{section.description or ''}
                """
                
                keyboard_buttons = []
                
                # Кнопки для категорий
                for category in categories:
                    emoji = category.emoji or '📁'
                    title = category.title
                    keyboard_buttons.append([
                        InlineKeyboardButton(
                            text=f"{emoji} {title}",
                            callback_data=f"category_{category.id}"
                        )
                    ])
                
                # Кнопки для контента без категории
                for content in content_without_category:
                    emoji = content.emoji or '📄'
                    title = content.title
                    keyboard_buttons.append([
                        InlineKeyboardButton(
                            text=f"{emoji} {title}",
                            callback_data=f"content_{content.id}"
                        )
                    ])
                
                # Кнопка "Назад"
                keyboard_buttons.append([
                    InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")
                ])
                
                keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
                
                await callback.message.edit_text(
                    text=section_text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
                await callback.answer()
                
        except Exception as e:
            logger.error(f"Error handling section callback: {e}")
            await callback.answer("❌ Ошибка при загрузке раздела", show_alert=True)
    
    async def handle_content_callback(self, callback: CallbackQuery, content_id: int) -> None:
        """Обработка выбора контента"""
        try:
            async with self.db_service.get_session() as session:
                # Получаем контент
                content_result = await session.execute(
                    select(Content).where(Content.id == content_id)
                )
                content = content_result.scalar_one_or_none()
                
                if not content or not content.is_active:
                    await callback.answer("❌ Контент не найден или неактивен", show_alert=True)
                    return
                
                # Отправляем контент
                await self._send_content(callback, content)
                
        except Exception as e:
            logger.error(f"Error handling content callback: {e}")
            await callback.answer("❌ Ошибка при загрузке контента", show_alert=True)
    
    async def _send_content(self, callback: CallbackQuery, content: Content) -> None:
        """Отправка контента пользователю"""
        try:
            # Формируем текст сообщения
            content_text = f"""
{content.emoji or '📄'} <b>{content.title}</b>

{content.text or ''}
            """
            
            # Кнопки для контента
            keyboard_buttons = []
            
            # Кнопка "В избранное"
            keyboard_buttons.append([
                InlineKeyboardButton(text="❤️ В избранное", callback_data=f"favorite_{content.id}")
            ])
            
            # Кнопка "Назад"
            keyboard_buttons.append([
                InlineKeyboardButton(text="⬅️ Назад", callback_data=f"section_{content.section_id}")
            ])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
            
            # Отправляем медиа, если есть
            if content.media_file_id:
                # Здесь можно добавить отправку медиа
                pass
            
            await callback.message.edit_text(
                text=content_text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await callback.answer()
            
        except Exception as e:
            logger.error(f"Error sending content: {e}")
            await callback.answer("❌ Ошибка при отправке контента", show_alert=True)
