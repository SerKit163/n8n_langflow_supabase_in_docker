"""
Обработчики команды /start и главного меню
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext

from ..keyboards.reply import create_main_menu_keyboard
from ..keyboards.inline import create_sections_keyboard, create_categories_keyboard
from ..services import UserService, SectionService, CategoryService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


def register_start_handlers(
    router: Router,
    user_service: UserService,
    section_service: SectionService,
    category_service: CategoryService,
    config: InfoBotConfig,
    bot_integration_service=None
):
    """Регистрация обработчиков старта"""
    
    @router.message(CommandStart())
    async def start_command(message: Message, state: FSMContext):
        """Обработка команды /start"""
        try:
            if bot_integration_service:
                # Используем новый сервис интеграции
                await bot_integration_service.handle_start_command(message, state)
            else:
                # Старая логика для совместимости
                await state.clear()
                
                user_id = message.from_user.id
                username = message.from_user.username
                first_name = message.from_user.first_name
                last_name = message.from_user.last_name
                is_bot = message.from_user.is_bot
                language_code = message.from_user.language_code
                is_premium = getattr(message.from_user, 'is_premium', False)
                
                # Регистрация или обновление пользователя
                user = await user_service.get_or_create_user(
                    telegram_id=user_id,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    is_bot=is_bot,
                    language_code=language_code,
                    is_premium=is_premium
                )
                
                # Получение активных разделов
                sections = await section_service.get_active_sections()
                
                # Создание клавиатуры
                keyboard = await create_main_menu_keyboard(sections, user_id, config)
                
                # Приветственное сообщение
                welcome_text = f"""
🚀 <b>Добро пожаловать, {first_name}!</b>

Я - ваш персональный информационный помощник. 
Здесь вы найдете всю необходимую информацию, 
организованную по удобным разделам.

Выберите интересующий вас раздел из меню ниже 👇
                """
                
                await message.answer(
                    welcome_text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
                
                # Логирование
                logger.info(f"User {user_id} ({username}) started the bot")
            
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await message.answer(
                "❌ Произошла ошибка при запуске бота. Попробуйте позже.",
                reply_markup=await create_main_menu_keyboard([], message.from_user.id, config)
            )
    
    @router.message(Command("menu"))
    async def menu_command(message: Message, state: FSMContext):
        """Обработка команды /menu"""
        try:
            await state.clear()
            
            user_id = message.from_user.id
            sections = await section_service.get_active_sections()
            keyboard = await create_main_menu_keyboard(sections, user_id, config)
            
            await message.answer(
                "📋 <b>Главное меню</b>\n\nВыберите раздел:",
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in menu command: {e}")
            await message.answer("❌ Ошибка загрузки меню. Попробуйте позже.")
    
    @router.message(Command("help"))
    async def help_command(message: Message, state: FSMContext):
        """Обработка команды /help"""
        try:
            await state.clear()
            
            help_text = """
❓ <b>Справка по боту</b>

<b>Основные команды:</b>
/start - Запустить бота
/menu - Главное меню
/help - Эта справка
/favorites - Избранное

<b>Как пользоваться:</b>
1. Выберите интересующий раздел из меню
2. Просматривайте контент
3. Добавляйте понравившееся в избранное
4. Используйте кнопки для навигации

<b>Поддержка:</b>
Если у вас есть вопросы, обратитесь к администратору.
            """
            
            await message.answer(help_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in help command: {e}")
            await message.answer("❌ Ошибка загрузки справки.")
    
    @router.message(Command("admin_panel"))
    async def admin_panel_command(message: Message, state: FSMContext):
        """Обработка команды /admin_panel"""
        try:
            await state.clear()
            await handle_admin_button(message, state)
        except Exception as e:
            logger.error(f"Error in admin_panel command: {e}")
            await message.answer("❌ Ошибка открытия админ панели.")
    
    # Обработчик кнопок разделов из reply клавиатуры
    @router.message(F.text)
    async def handle_section_button(message: Message, state: FSMContext):
        """Обработка нажатия кнопок разделов"""
        try:
            user_id = message.from_user.id
            button_text = message.text
            logger.info(f"Button pressed: '{button_text}' by user {user_id}")
            
            # Получение всех разделов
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
            logger.info(f"Found {len(sections)} sections")
            
            # Поиск раздела по тексту кнопки
            selected_section = None
            for section in sections:
                # Проверяем разные варианты текста кнопки
                if (button_text == section.title or 
                    button_text == section.button_text or
                    (section.button_emoji and button_text == f"{section.button_emoji} {section.title}") or
                    (section.button_emoji and button_text == f"{section.button_emoji} {section.button_text}")):
                    selected_section = section
                    break
            
            if selected_section:
                logger.info(f"Section found: {selected_section.title}")
                # Получение категорий для раздела
                categories = await category_service.get_categories_by_section(selected_section.id)
                
                if categories:
                    # Если есть категории, показываем их
                    keyboard = create_categories_keyboard(categories)
                    await message.answer(
                        f"📂 <b>{selected_section.title}</b>\n\n"
                        f"Выберите категорию:",
                        reply_markup=keyboard,
                        parse_mode="HTML"
                    )
                else:
                    # Если категорий нет, показываем контент напрямую
                    await handle_section_selection(message, selected_section)
                
            elif button_text == "❤️ Избранное":
                # Обработка кнопки избранного
                logger.info("Favorites button pressed")
                await handle_favorites_button(message)
                
            elif button_text == "❓ Помощь":
                # Обработка кнопки помощи
                logger.info("Help button pressed")
                await help_command(message, state)
                
            elif button_text == "⚙️ Админ панель":
                # Админ панель доступна через веб-интерфейс
                admin_text = """
⚙️ <b>Админ панель</b>

Админ панель доступна через веб-интерфейс:

🌐 <b>Веб-панель:</b> PUBLIC_ADMIN_URL

<b>Функции админ панели:</b>
• Управление разделами и категориями
• Добавление и редактирование контента
• Аналитика и статистика
• Настройки бота и токена
• Управление пользователями

Скопируйте ссылку в браузер для доступа к админ панели.
                """
                await message.answer(admin_text, parse_mode="HTML")
                
            else:
                # Неизвестная кнопка
                logger.info(f"Unknown button: '{button_text}'")
                await message.answer(
                    "❓ Не понимаю эту команду. Используйте /help для справки."
                )
                
        except Exception as e:
            logger.error(f"Error handling section button: {e}")
            await message.answer("❌ Ошибка обработки команды.")
    
    # Админ callback обработчики удалены - админ панель теперь только через веб-интерфейс
    # @router.callback_query(F.data == "admin_manage_sections")
    # async def admin_manage_sections_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка кнопки управления разделами"""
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
            
            sections_text = "📂 <b>Управление разделами</b>\n\n"
            sections_text += f"<b>Всего разделов:</b> {len(sections)}\n\n"
            
            if sections:
                for section in sections:
                    status = "✅" if section.is_active else "❌"
                    sections_text += f"{status} {section.emoji or '📂'} {section.title}\n"
            else:
                sections_text += "Пока нет разделов"
            
            sections_text += "\n\n🌐 Для управления разделами используйте веб-панель: PUBLIC_ADMIN_URL"
            
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            # Убираем URL кнопку (локальный домен не поддерживается Telegram)
            # builder.button(
            #     text="🌐 Открыть веб-панель",
            #     url="PUBLIC_ADMIN_URL"
            # )
            builder.button(
                text="⬅️ Назад",
                callback_data="admin_main_menu"
            )
            
            builder.adjust(1)
            
            await callback.message.edit_text(
                sections_text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in admin manage sections callback: {e}")
            await callback.answer("❌ Ошибка загрузки разделов")
    
    @router.callback_query(F.data == "admin_stats")
    async def admin_stats_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка кнопки статистики"""
        try:
            await callback.answer()
            
            # Получение статистики
            from ..api.database_api import DatabaseAPI
            
            db_api = DatabaseAPI()
            await db_api.initialize()
            stats = await db_api.get_stats()
            await db_api.close()
            
            stats_text = "📊 <b>Статистика бота</b>\n\n"
            
            if stats:
                users = stats.get('users', {})
                content = stats.get('content', {})
                sections = stats.get('sections', {})
                analytics = stats.get('analytics', {})
                
                stats_text += f"<b>👥 Пользователи:</b>\n"
                stats_text += f"• Всего: {users.get('total', 0)}\n"
                stats_text += f"• Новых за неделю: {users.get('new_week', 0)}\n"
                stats_text += f"• Активных за день: {users.get('active_day', 0)}\n\n"
                
                stats_text += f"<b>📝 Контент:</b>\n"
                stats_text += f"• Всего: {content.get('total', 0)}\n"
                stats_text += f"• Активного: {content.get('active', 0)}\n\n"
                
                stats_text += f"<b>📂 Разделы:</b>\n"
                stats_text += f"• Всего: {sections.get('total', 0)}\n"
                stats_text += f"• Активных: {sections.get('active', 0)}\n\n"
                
                stats_text += f"<b>👀 Просмотры:</b>\n"
                stats_text += f"• Всего: {analytics.get('total_views', 0)}\n"
            else:
                stats_text += "❌ Не удалось загрузить статистику"
            
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            builder.button(
                text="⬅️ Назад",
                callback_data="admin_main_menu"
            )
            
            await callback.message.edit_text(
                stats_text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in admin stats callback: {e}")
            await callback.answer("❌ Ошибка загрузки статистики")
    
    @router.callback_query(F.data == "admin_main_menu")
    async def admin_main_menu_callback(callback: CallbackQuery, state: FSMContext):
        """Возврат в главное меню админки"""
        try:
            await callback.answer()
            await handle_admin_button(callback.message, state)
        except Exception as e:
            logger.error(f"Error in admin main menu callback: {e}")
            await callback.answer("❌ Ошибка возврата в меню")
    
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


async def handle_section_selection(message: Message, section):
    """Обработка выбора раздела"""
    try:
        logger.info(f"Handling section selection: {section.title}")
        from ..services import ContentService
        from ..database.database import DatabaseService
        from ..core.config import InfoBotConfig
        
        # Создание сервиса контента
        import os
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


async def handle_admin_button(message: Message, state: FSMContext):
    """Обработка кнопки админ панели"""
    try:
        user_id = message.from_user.id
        logger.info(f"Admin button pressed by user {user_id}")
        
        # Простая проверка прав администратора
        admin_ids = [649448149]  # Тестовый админ ID
        
        if user_id not in admin_ids:
            logger.info(f"User {user_id} is not admin")
            await message.answer("❌ У вас нет прав администратора.")
            return
        
        logger.info(f"User {user_id} is admin, showing admin panel")
        
        await state.clear()
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        
        builder.button(
            text="📂 Управление разделами",
            callback_data="admin_manage_sections"
        )
        builder.button(
            text="📝 Управление контентом",
            callback_data="admin_manage_content"
        )
        builder.button(
            text="📊 Статистика",
            callback_data="admin_stats"
        )
        # Убираем URL кнопки (локальный домен не поддерживается Telegram)
        # Вместо этого добавим информацию в текст
        builder.button(
            text="⚙️ Настройки",
            callback_data="admin_settings"
        )
        
        builder.adjust(1)
        
        admin_text = """
⚙️ <b>Админ панель</b>

Добро пожаловать в панель управления ботом!

<b>Доступные функции:</b>
📂 Управление разделами - создание, редактирование, удаление разделов
📝 Управление контентом - добавление и редактирование контента
📊 Статистика - просмотр аналитики бота
⚙️ Настройки - настройки бота

<b>🌐 Веб-интерфейсы:</b>
• Веб-панель: PUBLIC_ADMIN_URL
• Mini App: MINI_APP_URL

Выберите действие из меню ниже 👇
        """
        
        await message.answer(
            admin_text,
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Error handling admin button: {e}")
        await message.answer("❌ Ошибка загрузки админ панели.")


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