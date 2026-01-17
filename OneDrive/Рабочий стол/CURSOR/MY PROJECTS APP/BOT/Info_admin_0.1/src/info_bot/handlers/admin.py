"""
Обработчики админских команд
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from ..keyboards.reply import create_admin_menu_keyboard
from ..services import UserService, ContentService, SectionService, AnalyticsService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


def register_admin_handlers(
    router: Router,
    user_service: UserService,
    content_service: ContentService,
    section_service: SectionService,
    config: InfoBotConfig,
    access_control_service=None
):
    """Регистрация админских обработчиков"""
    
    @router.message(Command("admin"))
    async def admin_command(message: Message, state: FSMContext):
        """Обработка команды /admin"""
        try:
            user_id = message.from_user.id
            
            # Проверка прав администратора
            if access_control_service:
                if not await access_control_service.is_admin(user_id):
                    await message.answer("❌ У вас нет прав администратора.")
                    return
            else:
                # Старая логика для совместимости
                if not await user_service.is_admin(user_id):
                    await message.answer("❌ У вас нет прав администратора.")
                    return
            
            await state.clear()
            
            keyboard = await create_admin_menu_keyboard()
            
            admin_text = """
⚙️ <b>Админ панель</b>

Добро пожаловать в панель управления ботом!

<b>Доступные функции:</b>
📊 Статистика - просмотр аналитики
📝 Управление контентом - редактирование разделов и контента
👥 Пользователи - управление пользователями
⚙️ Настройки - настройки бота

Выберите действие из меню ниже 👇
            """
            
            await message.answer(
                admin_text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in admin command: {e}")
            await message.answer("❌ Ошибка загрузки админ панели.")
    
    @router.message(F.text == "📊 Статистика")
    async def stats_handler(message: Message):
        """Обработка кнопки статистики"""
        try:
            user_id = message.from_user.id
            
            # Проверка прав администратора
            if access_control_service:
                if not await access_control_service.can_view_analytics(user_id):
                    await message.answer("❌ У вас нет прав для просмотра аналитики.")
                    return
            else:
                # Старая логика для совместимости
                if not await user_service.is_admin(user_id):
                    await message.answer("❌ У вас нет прав администратора.")
                    return
            
            # Получение статистики
            from ..services import AnalyticsService
            analytics_service = AnalyticsService(user_service.db, config)
            
            user_stats = await analytics_service.get_user_stats()
            content_stats = await analytics_service.get_content_stats()
            sections_count = await section_service.get_sections_count()
            
            stats_text = f"""
📊 <b>Статистика бота</b>

<b>Пользователи:</b>
👥 Всего пользователей: {user_stats.get('total_users', 0)}
🆕 Новых за неделю: {user_stats.get('new_users_week', 0)}
🔥 Активных за день: {user_stats.get('active_users_day', 0)}

<b>Контент:</b>
📝 Всего контента: {content_stats.get('total_content', 0)}
✅ Активного контента: {content_stats.get('active_content', 0)}

<b>Разделы:</b>
📂 Всего разделов: {sections_count}
            """
            
            await message.answer(stats_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in stats handler: {e}")
            await message.answer("❌ Ошибка загрузки статистики.")
    
    @router.message(F.text == "📝 Управление контентом")
    async def content_management_handler(message: Message):
        """Обработка кнопки управления контентом"""
        try:
            user_id = message.from_user.id
            
            # Проверка прав администратора
            if not await user_service.is_admin(user_id):
                await message.answer("❌ У вас нет прав администратора.")
                return
            
            # Получение разделов
            sections = await section_service.get_active_sections()
            
            if not sections:
                content_text = """
📝 <b>Управление контентом</b>

У вас пока нет разделов. Создайте первый раздел, чтобы начать добавлять контент.

<b>Для создания контента используйте:</b>
• Mini App (рекомендуется)
• Команды бота
• Прямое редактирование базы данных
                """
            else:
                content_text = f"""
📝 <b>Управление контентом</b>

<b>Ваши разделы ({len(sections)}):</b>
"""
                for section in sections:
                    emoji = f"{section.emoji} " if section.emoji else ""
                    content_text += f"• {emoji}{section.title}\n"
                
                content_text += """
<b>Функции:</b>
• Создание и редактирование разделов
• Добавление и изменение контента
• Управление порядком отображения
• Настройка кнопок и ссылок

<b>Рекомендуется использовать Mini App для удобного управления</b>
                """
            
            await message.answer(content_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in content management handler: {e}")
            await message.answer("❌ Ошибка загрузки управления контентом.")
    
    @router.message(F.text == "👥 Пользователи")
    async def users_handler(message: Message):
        """Обработка кнопки пользователей"""
        try:
            user_id = message.from_user.id
            
            # Проверка прав администратора
            if not await user_service.is_admin(user_id):
                await message.answer("❌ У вас нет прав администратора.")
                return
            
            # Получение статистики пользователей
            users_count = await user_service.get_users_count()
            recent_users = await user_service.get_all_users(limit=5)
            
            users_text = f"""
👥 <b>Пользователи</b>

<b>Общая статистика:</b>
📊 Всего пользователей: {users_count}

<b>Последние пользователи:</b>
"""
            
            if recent_users:
                for user in recent_users:
                    username = f"@{user.username}" if user.username else "Без username"
                    users_text += f"• {user.first_name} {username}\n"
            else:
                users_text += "Пока нет пользователей"
            
            users_text += """
<b>Функции управления:</b>
• Просмотр списка пользователей
• Аналитика активности
• Управление правами доступа
• Экспорт данных
            """
            
            await message.answer(users_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in users handler: {e}")
            await message.answer("❌ Ошибка загрузки информации о пользователях.")
    
    @router.message(F.text == "⚙️ Настройки")
    async def settings_handler(message: Message):
        """Обработка кнопки настроек"""
        try:
            user_id = message.from_user.id
            
            # Проверка прав администратора
            if not await user_service.is_admin(user_id):
                await message.answer("❌ У вас нет прав администратора.")
                return
            
            settings_text = """
⚙️ <b>Настройки бота</b>

<b>Текущие настройки:</b>
🤖 Версия: Info Bot Module 0.1.0
🗄️ База данных: SQLite
📊 Аналитика: Включена
🔒 Rate limiting: Включен
📝 Логирование: Включено

<b>Доступные настройки:</b>
• Конфигурация бота
• Настройки базы данных
• Параметры безопасности
• Настройки уведомлений
• Управление админами

<b>Для изменения настроек используйте файл .env или Mini App</b>
            """
            
            await message.answer(settings_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in settings handler: {e}")
            await message.answer("❌ Ошибка загрузки настроек.")
    
    @router.message(F.text == "⚙️ Админ панель")
    async def admin_button_handler(message: Message, state: FSMContext):
        """Обработка кнопки админ панели"""
        await admin_command(message, state)