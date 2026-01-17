"""
Упрощенные обработчики для бота - только контент, без админ функций
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from ..services import UserService, SectionService, ContentService
from ..core.config import InfoBotConfig
from ..keyboards.reply import create_main_menu_keyboard
from ..keyboards.inline import create_sections_keyboard

logger = logging.getLogger(__name__)

def register_start_handlers(
    router: Router,
    user_service: UserService,
    section_service: SectionService,
    config: InfoBotConfig
):
    """Регистрация упрощенных обработчиков"""
    
    @router.message(Command("start"))
    async def start_command(message: Message, state: FSMContext):
        """Обработка команды /start"""
        try:
            user_id = message.from_user.id
            username = message.from_user.username
            first_name = message.from_user.first_name
            
            logger.info(f"User {user_id} ({username}) started the bot")
            
            # Регистрация или обновление пользователя
            await user_service.register_user(
                telegram_id=user_id,
                username=username,
                first_name=first_name,
                last_name=message.from_user.last_name,
                is_bot=message.from_user.is_bot,
                language_code=message.from_user.language_code,
                is_premium=message.from_user.is_premium
            )
            
            # Получение активных разделов
            sections = await section_service.get_active_sections()
            
            # Создание клавиатуры
            keyboard = await create_main_menu_keyboard(sections, user_id, config)
            
            welcome_text = f"""
👋 <b>Добро пожаловать, {first_name}!</b>

Это информационный бот. Здесь вы можете найти полезную информацию по различным темам.

<b>Доступные разделы:</b>
"""
            
            if sections:
                for section in sections:
                    welcome_text += f"• {section.emoji or '📂'} {section.title}\n"
            else:
                welcome_text += "Пока нет доступных разделов"
            
            welcome_text += "\nВыберите раздел из меню ниже 👇"
            
            await message.answer(
                welcome_text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await message.answer("❌ Ошибка запуска бота.")
    
    @router.message(Command("help"))
    async def help_command(message: Message, state: FSMContext):
        """Обработка команды /help"""
        try:
            help_text = """
❓ <b>Справка по боту</b>

<b>Основные команды:</b>
/start - Запуск бота и главное меню
/help - Эта справка

<b>Навигация:</b>
• Используйте кнопки меню для навигации
• Нажимайте на разделы для просмотра контента
• Используйте кнопки ⬅️ ➡️ для навигации по контенту
• Добавляйте понравившийся контент в избранное ❤️

<b>Поддержка:</b>
Если у вас есть вопросы, обратитесь к администратору.
            """
            
            await message.answer(help_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in help command: {e}")
            await message.answer("❌ Ошибка загрузки справки.")
    
    @router.message(F.text)
    async def handle_text_message(message: Message, state: FSMContext):
        """Обработка текстовых сообщений - упрощенная версия"""
        try:
            text = message.text
            logger.info(f"Text message: '{text}' by user {message.from_user.id}")
            
            # Простой ответ на любое текстовое сообщение
            admin_url = config.mini_app.url or "PUBLIC_ADMIN_URL"
            await message.answer(
                f"📝 Вы написали: '{text}'\n\n"
                f"Используйте команды:\n"
                f"/start - запуск бота\n"
                f"/help - справка\n\n"
                f"🌐 Админ панель: {admin_url}",
                parse_mode="HTML"
            )
                
        except Exception as e:
            logger.error(f"Error handling text message: {e}")
            await message.answer("❌ Ошибка обработки сообщения.")
    
    # Обработчики пагинации контента
    @router.callback_query(F.data.startswith("content:prev:"))
    async def content_prev_callback(callback: CallbackQuery):
        """Обработка кнопки предыдущего контента"""
        try:
            await callback.answer()
            content_id = int(callback.data.split(":")[2])
            
            # Получение контента и навигация
            from ..services import ContentService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            config = InfoBotConfig(bot_token=bot_token, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            content_service = ContentService(db_service, config)
            
            # Получение текущего контента
            current_content = await content_service.get_content_by_id(content_id)
            if not current_content:
                await callback.answer("❌ Контент не найден")
                return
            
            # Получение всех контентов раздела
            contents = await content_service.get_content_by_section(current_content.section_id)
            if not contents:
                await callback.answer("❌ Контент не найден")
                return
            
            # Поиск текущего индекса
            current_index = 0
            for i, content in enumerate(contents):
                if content.id == content_id:
                    current_index = i
                    break
            
            # Переход к предыдущему
            prev_index = (current_index - 1) % len(contents)
            prev_content = contents[prev_index]
            
            await update_content(callback, prev_content, callback.from_user.id, content_service, len(contents), prev_index)
            
        except Exception as e:
            logger.error(f"Error in content prev callback: {e}")
            await callback.answer("❌ Ошибка навигации")
    
    @router.callback_query(F.data.startswith("content:next:"))
    async def content_next_callback(callback: CallbackQuery):
        """Обработка кнопки следующего контента"""
        try:
            await callback.answer()
            content_id = int(callback.data.split(":")[2])
            
            # Получение контента и навигация
            from ..services import ContentService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            config = InfoBotConfig(bot_token=bot_token, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            content_service = ContentService(db_service, config)
            
            # Получение текущего контента
            current_content = await content_service.get_content_by_id(content_id)
            if not current_content:
                await callback.answer("❌ Контент не найден")
                return
            
            # Получение всех контентов раздела
            contents = await content_service.get_content_by_section(current_content.section_id)
            if not contents:
                await callback.answer("❌ Контент не найден")
                return
            
            # Поиск текущего индекса
            current_index = 0
            for i, content in enumerate(contents):
                if content.id == content_id:
                    current_index = i
                    break
            
            # Переход к следующему
            next_index = (current_index + 1) % len(contents)
            next_content = contents[next_index]
            
            await update_content(callback, next_content, callback.from_user.id, content_service, len(contents), next_index)
            
        except Exception as e:
            logger.error(f"Error in content next callback: {e}")
            await callback.answer("❌ Ошибка навигации")
    
    @router.callback_query(F.data == "back_to_sections")
    async def back_to_sections_callback(callback: CallbackQuery):
        """Возврат к списку разделов"""
        try:
            await callback.answer()
            
            # Получение разделов
            from ..services import SectionService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            config = InfoBotConfig(bot_token=bot_token, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            section_service = SectionService(db_service, config)
            
            sections = await section_service.get_active_sections()
            keyboard = create_sections_keyboard(sections)
            
            sections_text = "📂 <b>Выберите раздел:</b>\n\n"
            for section in sections:
                sections_text += f"• {section.emoji or '📂'} {section.title}\n"
            
            await callback.message.edit_text(
                sections_text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in back to sections callback: {e}")
            await callback.answer("❌ Ошибка возврата к разделам")


async def handle_section_selection(message: Message, section):
    """Обработка выбора раздела"""
    try:
        logger.info(f"Handling section selection: {section.title}")
        from ..services import ContentService
        from ..database.database import DatabaseService
        from ..core.config import InfoBotConfig
        import os
        
        # Создание сервиса контента
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        config = InfoBotConfig(bot_token=bot_token, admin_telegram_ids=admin_ids)
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        content_service = ContentService(db_service, config)
        
        # Получение контента раздела
        contents = await content_service.get_content_by_section(section.id)
        logger.info(f"Found {len(contents)} contents for section {section.title}")
        
        if not contents:
            await message.answer(
                f"📂 <b>{section.title}</b>\n\n"
                f"В этом разделе пока нет контента.",
                parse_mode="HTML"
            )
            return
        
        # Отображение первого контента
        content = contents[0]
        await display_content(message, content, message.from_user.id, content_service, len(contents), 0)
        
    except Exception as e:
        logger.error(f"Error handling section selection: {e}")
        await message.answer("❌ Ошибка загрузки раздела.")


async def handle_favorites_button(message: Message):
    """Обработка кнопки избранного"""
    try:
        favorites_text = """
❤️ <b>Избранное</b>

У вас пока нет избранных материалов.

Добавляйте понравившийся контент в избранное, 
нажимая на кнопку ❤️ при просмотре материалов.
        """
        
        await message.answer(favorites_text, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error handling favorites button: {e}")
        await message.answer("❌ Ошибка загрузки избранного.")


async def update_content(callback, content, user_id: int, content_service, total_count: int, current_index: int):
    """Обновление контента с пагинацией"""
    try:
        # Формирование текста сообщения
        text = f"📄 <b>{content.title}</b>\n\n"
        if content.text:
            text += content.text
        
        # Создание клавиатуры
        from ..keyboards.inline import create_content_keyboard
        keyboard = create_content_keyboard(content, user_id, is_favorite=False)
        
        # Добавление навигации если контента больше одного
        if total_count > 1:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            # Кнопки навигации
            if total_count > 1:
                builder.button(
                    text="⬅️",
                    callback_data=f"content:prev:{content.id}"
                )
                builder.button(
                    text=f"{current_index + 1}/{total_count}",
                    callback_data="noop"
                )
                builder.button(
                    text="➡️",
                    callback_data=f"content:next:{content.id}"
                )
            
            builder.button(
                text="⬅️ Назад к разделам",
                callback_data="back_to_sections"
            )
            
            builder.adjust(3, 1)
            keyboard = builder.as_markup()
        
        # Обновление сообщения
        if content.photo_file_id:
            from aiogram.types import InputMediaPhoto
            media = InputMediaPhoto(media=content.photo_file_id, caption=text, parse_mode="HTML")
            await callback.message.edit_media(media=media, reply_markup=keyboard)
        elif content.video_file_id:
            from aiogram.types import InputMediaVideo
            media = InputMediaVideo(media=content.video_file_id, caption=text, parse_mode="HTML")
            await callback.message.edit_media(media=media, reply_markup=keyboard)
        elif content.document_file_id:
            from aiogram.types import InputMediaDocument
            media = InputMediaDocument(media=content.document_file_id, caption=text, parse_mode="HTML")
            await callback.message.edit_media(media=media, reply_markup=keyboard)
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
        
    except Exception as e:
        logger.error(f"Error updating content: {e}")
        await callback.answer("❌ Ошибка обновления контента.")


async def display_content(message, content, user_id: int, content_service, total_count: int, current_index: int):
    """Отображение контента"""
    try:
        # Формирование текста сообщения
        text = f"📄 <b>{content.title}</b>\n\n"
        if content.text:
            text += content.text
        
        # Создание клавиатуры
        from ..keyboards.inline import create_content_keyboard
        keyboard = create_content_keyboard(content, user_id, is_favorite=False)
        
        # Добавление навигации если контента больше одного
        if total_count > 1:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            # Кнопки навигации
            if total_count > 1:
                builder.button(
                    text="⬅️",
                    callback_data=f"content:prev:{content.id}"
                )
                builder.button(
                    text=f"{current_index + 1}/{total_count}",
                    callback_data="noop"
                )
                builder.button(
                    text="➡️",
                    callback_data=f"content:next:{content.id}"
                )
            
            builder.button(
                text="⬅️ Назад к разделам",
                callback_data="back_to_sections"
            )
            
            builder.adjust(3, 1)
            keyboard = builder.as_markup()
        
        # Отправка медиа или текста
        if content.photo_file_id:
            await message.answer_photo(
                photo=content.photo_file_id,
                caption=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
        elif content.video_file_id:
            await message.answer_video(
                video=content.video_file_id,
                caption=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
        elif content.document_file_id:
            await message.answer_document(
                document=content.document_file_id,
                caption=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
        else:
            await message.answer(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
        
    except Exception as e:
        logger.error(f"Error displaying content: {e}")
        await message.answer("❌ Ошибка отображения контента.")
