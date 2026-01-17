"""
Обработчики команды /start и главного меню
"""

import ipaddress
import logging
import socket
from urllib.parse import urlparse
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext

from ..keyboards.reply import create_main_menu_keyboard
from ..keyboards.inline import create_sections_keyboard, create_categories_keyboard
from ..services import UserService, SectionService, CategoryService, ContentService
from ..services.welcome_service import WelcomeService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


def _is_loopback_url(url: str) -> bool:
    """Проверка, что URL указывает на loopback адрес."""
    try:
        host = urlparse(url).hostname
        if not host:
            return False
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            resolved = socket.gethostbyname(host)
            return ipaddress.ip_address(resolved).is_loopback
    except Exception:
        return False


def register_start_handlers(
    router: Router,
    user_service: UserService,
    section_service: SectionService,
    category_service: CategoryService,
    config: InfoBotConfig,
    bot_integration_service=None
):
    """Регистрация обработчиков старта"""
    
    # Регистрируем обработчики callback кнопок приветствий
    register_welcome_callback_handlers(router)
    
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
            # Убеждаемся, что is_premium не None
            if is_premium is None:
                is_premium = False
            
            # Регистрация или обновление пользователя
            user = await user_service.get_or_create_user(
                telegram_id=user_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                is_bot=is_bot,
                language_code=language_code,
                    is_premium=is_premium,
                    can_join_groups=getattr(message.from_user, 'can_join_groups', None),
                    can_read_all_group_messages=getattr(message.from_user, 'can_read_all_group_messages', None),
                    supports_inline_queries=getattr(message.from_user, 'supports_inline_queries', None),
                    can_connect_to_business=getattr(message.from_user, 'can_connect_to_business', None),
                    added_to_attachment_menu=getattr(message.from_user, 'added_to_attachment_menu', None)
            )
            
            # Получение активных разделов
            sections = await section_service.get_active_sections()
            
            # Создание reply клавиатуры
            keyboard = await create_main_menu_keyboard(sections, user_id, config)
            
            # Отправка приветственного сообщения через сервис
            welcome_service = WelcomeService(user_service.db)
            await welcome_service.send_welcome_message(message, first_name, keyboard)
            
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
            await handle_admin_button(message, state, config)
        except Exception as e:
            logger.error(f"Error in admin_panel command: {e}")
            await message.answer("❌ Ошибка открытия админ панели.")
    
    # Обработчик кнопок разделов из reply клавиатуры
    @router.message(F.text, lambda m: m.text and not m.text.startswith('/'))
    async def handle_section_button(message: Message, state: FSMContext):
        """Обработка нажатия кнопок разделов из reply клавиатуры"""
        try:
            # Проверяем, не находимся ли мы в FSM состоянии
            current_state = await state.get_state()
            logger.info(f"handle_section_button: user {message.from_user.id}, state: {current_state}, text: '{message.text}'")
            if current_state and current_state.startswith("contact_request"):
                # Если находимся в FSM состоянии, не обрабатываем здесь
                logger.info(f"Skipping handle_section_button because FSM state is active: {current_state}")
                return
            
            user_id = message.from_user.id
            button_text = (message.text or "").strip()
            if not button_text:
                return
            
            logger.info(f"Button pressed: '{button_text}' by user {user_id}")
            
            # Сначала проверяем на избранное - если это избранное, не обрабатываем дальше
            if "Избранное" in button_text or "❤️" in button_text:
                # Пропускаем обработку - пусть обрабатывает favorites handler
                logger.info(f"Favorites button detected, skipping: '{button_text}'")
                return
            
            # Проверяем админ панель
            if button_text == "⚙️ Админ панель":
                await handle_admin_button(message, state, config)
                return
            
            # Получение всех разделов
            sections = await section_service.get_active_sections()
            logger.info(f"Found {len(sections)} sections")
            
            # Поиск раздела по тексту кнопки (с поддержкой эмодзи)
            selected_section = None
            for section in sections:
                # Проверяем разные варианты текста кнопки
                variants = {section.title.strip(), section.button_text.strip() if section.button_text else ""}
                if section.button_emoji:
                    variants.add(f"{section.button_emoji} {section.title}".strip())
                    variants.add(f"{section.button_emoji} {section.button_text}".strip() if section.button_text else "")
                if section.emoji:
                    variants.add(f"{section.emoji} {section.title}".strip())
                if button_text in variants:
                    selected_section = section
                    break
            
            if selected_section:
                logger.info(f"Section found: {selected_section.title}")
                # Получение только родительских категорий для раздела
                categories = await category_service.get_root_categories(selected_section.id)
                
                # Получение контента без категории для раздела с пагинацией
                from ..services import ContentService
                content_service = ContentService(user_service.db, config)
                
                # Получаем настройку сортировки контента
                sort_order = await content_service.get_content_sort_order()
                
                # Проверяем наличие контента без категории
                contents_nc, total_nc = await content_service.get_content_by_section_paginated(
                    selected_section.id, page=1, per_page=5, no_category=True, sort_by=sort_order
                )
                
                # Если есть категории — показываем их с пагинацией + кнопка "Без категории" при наличии контента
                if categories:
                    from aiogram.utils.keyboard import InlineKeyboardBuilder
                    from math import ceil
                    from ..utils.pagination import get_pagination_settings
                    from ..database.database import DatabaseService
                    
                    db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
                    await db_service.initialize()
                    pagination_settings = await get_pagination_settings(db_service)
                    per_page = pagination_settings.get("categories_per_page", 10)
                    categories_page, total = await category_service.get_root_categories_paginated(
                        selected_section.id, page=1, per_page=per_page
                    )
                    total_pages = ceil(max(total, 1) / per_page)
                    
                    builder = InlineKeyboardBuilder()

                    if contents_nc:
                        builder.button(
                            text="📄 Без категории",
                            callback_data=f"section_no_category:{selected_section.id}"
                        )
                    
                    for category in categories_page:
                        emoji = category.emoji if category.emoji else "📁"
                        builder.button(
                            text=f"{emoji} {category.title}",
                            callback_data=f"category:{category.id}"
                        )

                    # Пагинация категорий
                    if total_pages > 1:
                        builder.button(text="⬅️", callback_data=f"catpage:{selected_section.id}:1")
                        builder.button(text=f"1/{total_pages}", callback_data="noop")
                        if total_pages > 1:
                            builder.button(text="➡️", callback_data=f"catpage:{selected_section.id}:2")

                    # Кнопка назад
                    builder.button(
                        text="⬅️ Назад к разделам",
                        callback_data="back_to_sections"
                    )

                    builder.adjust(1)
                    await message.answer(
                        f"📂 <b>{selected_section.title}</b>\n\nВыберите категорию или контент без категории:",
                        reply_markup=builder.as_markup(),
                        parse_mode="HTML"
                    )
                    await db_service.close()
                elif contents_nc:
                    # Только контент без категории
                    await handle_section_selection(message, selected_section, user_service, section_service, category_service, config)
                else:
                    # Если нет ни категорий, ни контента
                    from aiogram.utils.keyboard import InlineKeyboardBuilder
                    builder = InlineKeyboardBuilder()
                    builder.button(
                        text="⬅️ Назад к разделам",
                        callback_data="back_to_sections"
                    )
                    builder.adjust(1)
                    await message.answer(
                        f"📂 <b>{selected_section.title}</b>\n\nВ этом разделе пока нет контента.",
                        reply_markup=builder.as_markup(),
                        parse_mode="HTML"
                    )
            else:
                # Неизвестная кнопка
                logger.info(f"Unknown button: '{button_text}'")
                await message.answer(
                    "❓ Не понимаю эту команду. Используйте /help для справки."
                )
                
        except Exception as e:
            logger.error(f"Error handling section button: {e}")
            await message.answer("❌ Ошибка обработки команды.")
    
    @router.callback_query(F.data == "favorites")
    async def handle_favorites_callback(callback: CallbackQuery):
        """Обработка callback для возврата к избранному"""
        try:
            await callback.answer()
            
            # Вызываем функцию обработки избранного
            await handle_favorites_button(callback.message)
            
        except Exception as e:
            logger.error(f"Error handling favorites callback: {e}")
            await callback.answer("❌ Ошибка загрузки избранного.")

    # Регистрация пагинации контента по разделу (без категории)
    @router.callback_query(F.data.startswith("section_content:"))
    async def handle_section_content_pagination(callback: CallbackQuery):
        """Обработка пагинации контента по разделу"""
        if callback.data.startswith("section_content:") and ":page:" in callback.data:
            await handle_section_content_page(callback)

async def handle_section_selection(message: Message, section, user_service, section_service, category_service, config):
    """Обработка выбора раздела"""
    try:
        from ..utils.pagination import get_pagination_settings
        from ..database.database import DatabaseService
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        pagination_settings = await get_pagination_settings(db_service)
        DEFAULT_PER_PAGE = pagination_settings.get("content_per_page", 5)
        logger.info(f"Handling section selection: {section.title}")
        from ..services import ContentService, FavoriteService
        
        # Создание сервиса контента
        content_service = ContentService(user_service.db, config)
        favorite_service = FavoriteService(user_service.db, config)
        
        # Получение контента без категории для раздела (пагинация)
        page = 1
        sort_order = await content_service.get_content_sort_order()
        contents_without_category, total = await content_service.get_content_by_section_paginated(
            section.id, page=page, per_page=DEFAULT_PER_PAGE, no_category=True, sort_by=sort_order
        )
        logger.info(f"Found {len(contents_without_category)} contents (page {page}) without category for section {section.title}, total={total}")
        
        if not contents_without_category:
            await message.answer(
                f"📂 <b>{section.title}</b>\n\n"
                f"В этом разделе нет контента без категории.",
                parse_mode="HTML"
            )
            return
        
        # Отображение постов текущей страницы без категории
        for i, content in enumerate(contents_without_category):
            # Формирование текста сообщения
            is_media_only = getattr(content, 'is_media_only', False)
            text = ""
            if not is_media_only and content.title and content.title.strip():
                text = f"📄 <b>{content.title}</b>\n"
            
            if content.text:
                processed_text = content.text
                user = message.from_user
                processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
                processed_text = processed_text.replace('{last_name}', user.last_name or '')
                processed_text = processed_text.replace('{username}', user.username or '')
                processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
                processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
                processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
                text += f"\n{processed_text}"
            
            # Проверяем, есть ли контент в избранном
            user_id = message.from_user.id
            is_favorite = await favorite_service.is_favorite(user_id, content.id)
            
            # Создание клавиатуры с хлебными крошками
            from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
            from ..services import SectionService, CategoryService
            
            # Создаем сервисы для построения хлебных крошек
            section_service = SectionService(user_service.db, config)
            category_service = CategoryService(user_service.db, config)
            
            # Строим хлебные крошки
            breadcrumbs = await build_breadcrumbs(section.id, None, section_service, category_service)
            
            keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs)
            
            # Определяем режим парсинга
            parse_mode = getattr(content, 'parse_mode', 'HTML')
            if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
                parse_mode = 'HTML'
            disable_preview = getattr(content, 'disable_web_page_preview', False)
            
            # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
            caption = text if text.strip() else None
            
            # Отправка медиа или текста с обработкой ошибок
            if content.photo_file_id:
                try:
                    await message.answer_photo(
                        photo=content.photo_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
                except Exception as e:
                    logger.error(f"Error sending photo {content.photo_file_id}: {e}")
                    # Если фото не удалось отправить, отправляем только текст
                    await message.answer(
                        text=text + "\n\n⚠️ <i>Фото недоступно</i>",
                        reply_markup=keyboard,
                        parse_mode=parse_mode,
                        disable_web_page_preview=disable_preview
                    )
            elif content.video_file_id:
                try:
                    await message.answer_video(
                        video=content.video_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                )
                except Exception as e:
                    logger.error(f"Error sending video {content.video_file_id}: {e}")
                    # Если видео не удалось отправить, отправляем только текст
                    await message.answer(
                        text=(text if text.strip() else " ") + "\n\n⚠️ <i>Видео недоступно</i>",
                        reply_markup=keyboard,
                        parse_mode=parse_mode,
                        disable_web_page_preview=disable_preview
                    )
            elif content.document_file_id:
                try:
                    await message.answer_document(
                        document=content.document_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
                except Exception as e:
                    logger.error(f"Error sending document {content.document_file_id}: {e}")
                    # Если документ не удалось отправить, отправляем только текст
                    await message.answer(
                        text=(text if text.strip() else " ") + "\n\n⚠️ <i>Документ недоступен</i>",
                        reply_markup=keyboard,
                        parse_mode=parse_mode,
                        disable_web_page_preview=disable_preview
                    )
            elif content.audio_file_id:
                try:
                    await message.answer_audio(
                        audio=content.audio_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
                except Exception as e:
                    logger.error(f"Error sending audio {content.audio_file_id}: {e}")
                    # Если аудио не удалось отправить, отправляем только текст
                    await message.answer(
                        text=(text if text.strip() else " ") + "\n\n⚠️ <i>Аудио недоступно</i>",
                        reply_markup=keyboard,
                        parse_mode=parse_mode,
                        disable_web_page_preview=disable_preview
                    )
            elif content.voice_file_id:
                try:
                    await message.answer_voice(
                        voice=content.voice_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
                except Exception as e:
                    logger.error(f"Error sending voice {content.voice_file_id}: {e}")
                    # Если голосовое сообщение не удалось отправить, отправляем только текст
                    await message.answer(
                        text=(text if text.strip() else " ") + "\n\n⚠️ <i>Голосовое сообщение недоступно</i>",
                        reply_markup=keyboard,
                        parse_mode=parse_mode,
                        disable_web_page_preview=disable_preview
                    )
            else:
                await message.answer(
                    text=text if text.strip() else " ",
                    reply_markup=keyboard,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_preview
                )

        # Пагинация по контенту раздела
        from math import ceil
        total_pages = ceil(max(total, 1) / DEFAULT_PER_PAGE)
        if total_pages > 1:
            from ..keyboards.inline import create_pagination_keyboard
            pagination_kb = create_pagination_keyboard(
                current_page=page,
                total_pages=total_pages,
                prefix=f"section_content:{section.id}"
            )
            await message.answer(
                f"Страница {page}/{total_pages}",
                reply_markup=pagination_kb
            )
        
    except Exception as e:
        logger.error(f"Error handling section selection: {e}")
        await message.answer("❌ Ошибка загрузки раздела.")

async def handle_section_content_page(callback: CallbackQuery):
    """Пагинация контента по разделу (без категории)"""
    try:
        await callback.answer()
        # Формат: section_content:{section_id}:page:{page}
        data = callback.data.split(":")
        logger.info(f"Pagination callback data: {callback.data}, split: {data}")
        if len(data) != 4 or data[0] != "section_content" or data[2] != "page":
            logger.error(f"Invalid pagination callback data: {callback.data}")
            await callback.answer("❌ Ошибка формата пагинации")
            return
        section_id = int(data[1])
        page = int(data[3])
        from ..utils.pagination import get_pagination_settings
        from ..database.database import DatabaseService
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        pagination_settings = await get_pagination_settings(db_service)
        DEFAULT_PER_PAGE = pagination_settings.get("content_per_page", 5)

        from ..services import ContentService
        from ..core.config import InfoBotConfig
        from ..database.database import DatabaseService
        import os

        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        super_admin_id = admin_ids[0] if admin_ids else 649448149
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)

        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        content_service = ContentService(db_service, config)
        favorite_service = FavoriteService(db_service, config)
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)

        sort_order = await content_service.get_content_sort_order()
        contents_page, total = await content_service.get_content_by_section_paginated(
            section_id, page=page, per_page=DEFAULT_PER_PAGE, no_category=True, sort_by=sort_order
        )

        if not contents_page:
            await callback.message.edit_text("❌ Контент не найден для этой страницы.")
            await db_service.close()
            return

        # Очищаем текст на текущем сообщении и отправляем новые посты отдельными сообщениями
        # (Чтобы не плодить дубли, можно было бы редактировать, но посты могут быть медиа — проще отправить новые)
        for content in contents_page:
            is_media_only = getattr(content, 'is_media_only', False)
            text = ""
            if not is_media_only and content.title and content.title.strip():
                text = f"📄 <b>{content.title}</b>\n"
            if content.text:
                text += f"\n{content.text}" if text else content.text

            user_id = callback.from_user.id
            is_favorite = await favorite_service.is_favorite(user_id, content.id)

            from ..keyboards.inline import build_breadcrumbs, create_content_keyboard
            breadcrumbs = await build_breadcrumbs(section_id, None, section_service, category_service)
            keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs)

            # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
            caption = text if text.strip() else None
            
            if content.photo_file_id:
                await callback.message.answer_photo(
                    photo=content.photo_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            elif content.video_file_id:
                await callback.message.answer_video(
                    video=content.video_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            elif content.document_file_id:
                await callback.message.answer_document(
                    document=content.document_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            elif content.audio_file_id:
                await callback.message.answer_audio(
                    audio=content.audio_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            elif content.voice_file_id:
                await callback.message.answer_voice(
                    voice=content.voice_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            else:
                await callback.message.answer(
                    text=text if text.strip() else " ",
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )

        from math import ceil
        total_pages = ceil(max(total, 1) / DEFAULT_PER_PAGE)
        from ..keyboards.inline import create_pagination_keyboard
        pagination_kb = create_pagination_keyboard(
            current_page=page,
            total_pages=total_pages,
            prefix=f"section_content:{section_id}"
        )
        await callback.message.answer(
            f"Страница {page}/{total_pages}",
            reply_markup=pagination_kb
        )

        await db_service.close()
    except Exception as e:
        logger.error(f"Error in section content pagination: {e}")
        await callback.answer("❌ Ошибка пагинации контента.")
    
    # Обработчики навигации по контенту (вперёд/назад) по кнопкам ⬅️/➡️
    @router.callback_query(F.data.startswith("content:prev:"))
    async def content_prev_callback(callback: CallbackQuery):
        """Обработка кнопки предыдущего контента"""
        try:
            await callback.answer()
            parts = callback.data.split(":")
            if len(parts) != 3:
                await callback.answer("❌ Неверный формат кнопки")
                return

            content_id = int(parts[2])

            from ..services import ContentService, FavoriteService, SectionService, CategoryService
            from ..core.config import InfoBotConfig
            from ..database.database import DatabaseService
            import os

            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)

            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            content_service = ContentService(db_service, config)

            current_content = await content_service.get_content_by_id(content_id)
            if not current_content:
                await callback.answer("❌ Контент не найден")
                await db_service.close()
                return

            sort_order = await content_service.get_content_sort_order()
            # Получаем список контента в той же категории или разделе
            if current_content.category_id:
                contents = await content_service.get_content_by_category(current_content.category_id, sort_by=sort_order)
            else:
                contents = await content_service.get_content_by_section(current_content.section_id, sort_by=sort_order)

            if not contents:
                await callback.answer("❌ Контент не найден")
                await db_service.close()
                return

            current_index = next((i for i, c in enumerate(contents) if c.id == content_id), 0)
            prev_index = (current_index - 1) % len(contents)
            prev_content = contents[prev_index]

            # Отображаем выбранный контент
            await display_content(
                callback.message,
                prev_content,
                callback.from_user.id,
                content_service,
                len(contents),
                prev_index
            )

            await db_service.close()
        except Exception as e:
            logger.error(f"Error handling prev content: {e}", exc_info=True)
            await callback.answer("❌ Ошибка навигации")
    
    @router.callback_query(F.data.startswith("content:next:"))
    async def content_next_callback(callback: CallbackQuery):
        """Обработка кнопки следующего контента"""
        try:
            await callback.answer()
            parts = callback.data.split(":")
            if len(parts) != 3:
                await callback.answer("❌ Неверный формат кнопки")
                return

            content_id = int(parts[2])

            from ..services import ContentService
            from ..core.config import InfoBotConfig
            from ..database.database import DatabaseService
            import os

            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)

            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            content_service = ContentService(db_service, config)

            current_content = await content_service.get_content_by_id(content_id)
            if not current_content:
                await callback.answer("❌ Контент не найден")
                await db_service.close()
                return

            sort_order = await content_service.get_content_sort_order()
            if current_content.category_id:
                contents = await content_service.get_content_by_category(current_content.category_id, sort_by=sort_order)
            else:
                contents = await content_service.get_content_by_section(current_content.section_id, sort_by=sort_order)

            if not contents:
                await callback.answer("❌ Контент не найден")
                await db_service.close()
                return

            current_index = next((i for i, c in enumerate(contents) if c.id == content_id), 0)
            next_index = (current_index + 1) % len(contents)
            next_content = contents[next_index]

            await display_content(
                callback.message,
                next_content,
                callback.from_user.id,
                content_service,
                len(contents),
                next_index
            )

            await db_service.close()
        except Exception as e:
            logger.error(f"Error handling next content: {e}", exc_info=True)
            await callback.answer("❌ Ошибка навигации")


async def handle_favorites_button(message: Message):
    """Обработка кнопки избранного"""
    try:
        from ..services import FavoriteService
        from ..database.database import DatabaseService
        from ..core.config import InfoBotConfig
        from ..handlers.callback import _is_valid_file_id
        import os
        
        # Создаем сервисы
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        super_admin_id = admin_ids[0] if admin_ids else 649448149
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        favorite_service = FavoriteService(db_service, config)
        
        user_id = message.from_user.id
        favorites = await favorite_service.get_user_favorites(user_id)
        
        if not favorites:
            favorites_text = """
❤️ <b>Избранное</b>

У вас пока нет избранных материалов.

Добавляйте понравившийся контент в избранное, 
нажимая на кнопку ❤️ при просмотре материалов.
        """
            await message.answer(favorites_text, parse_mode="HTML")
        else:
            # Показываем все избранные посты
            from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
            from ..services import SectionService, CategoryService
            
            # Создаем дополнительные сервисы
            section_service = SectionService(db_service, config)
            category_service = CategoryService(db_service, config)
            
            for i, content in enumerate(favorites):
                # Проверяем, является ли контент избранным
                is_favorite = await favorite_service.is_favorite(user_id, content.id)
                
                # Строим хлебные крошки
                breadcrumbs = []
                if content.category_id:
                    # Получаем section_id из категории
                    category = await category_service.get_category_by_id(content.category_id)
                    if category:
                        breadcrumbs = await build_breadcrumbs(category.section_id, content.category_id, section_service, category_service)
                
                # Создаем клавиатуру с контекстом "favorites"
                keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs, context="favorites")
                
                # Формируем текст
                is_media_only = getattr(content, 'is_media_only', False)
                text = ""
                if not is_media_only and content.title and content.title.strip():
                    text = f"📄 <b>{content.title}</b>\n\n"
                if content.text:
                    text += content.text
                
                # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
                caption = text if text.strip() else None
                
                # Отправляем сообщение
                try:
                    if content.photo_file_id and _is_valid_file_id(content.photo_file_id):
                        await message.answer_photo(
                            photo=content.photo_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode="HTML"
                        )
                    elif content.video_file_id and _is_valid_file_id(content.video_file_id):
                        await message.answer_video(
                            video=content.video_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode="HTML"
                        )
                    elif content.document_file_id and _is_valid_file_id(content.document_file_id):
                        await message.answer_document(
                            document=content.document_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode="HTML"
                        )
                    elif content.audio_file_id and _is_valid_file_id(content.audio_file_id):
                        await message.answer_audio(
                            audio=content.audio_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode="HTML"
                        )
                    elif content.voice_file_id and _is_valid_file_id(content.voice_file_id):
                        await message.answer_voice(
                            voice=content.voice_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode="HTML"
                        )
                    else:
                        await message.answer(text if text.strip() else " ", reply_markup=keyboard, parse_mode="HTML")
                except Exception as media_error:
                    logger.warning(f"Error sending media for content {content.id}: {media_error}")
                    # Если не удалось отправить медиа, отправляем только текст
                    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
        await db_service.close()
        
    except Exception as e:
        logger.error(f"Error handling favorites button: {e}")
        await message.answer("❌ Ошибка загрузки избранного.")


async def handle_admin_button(message: Message, state: FSMContext, config: InfoBotConfig):
    """Обработка кнопки админ панели"""
    try:
        user_id = message.from_user.id
        logger.info(f"Admin button pressed by user {user_id}")
        
        if user_id not in config.get_all_admin_ids():
            logger.info(f"User {user_id} is not admin")
            await message.answer("❌ У вас нет прав администратора.")
            return
        
        logger.info(f"User {user_id} is admin, showing admin panel")
        
        await state.clear()
        
        mini_app_url = (config.mini_app.url or "").strip()
        is_public_https = mini_app_url.startswith("https://")
        is_local = _is_loopback_url(mini_app_url)
        can_open_mini_app = bool(mini_app_url) and is_public_https and not is_local

        admin_text = """
⚙️ <b>Админ панель</b>

Чтобы открыть админ-панель как Mini App:
1) Опубликуйте React-админку на HTTPS домене.
2) В BotFather настройте Web App:
   • /setdomain — укажите домен сайта
   • /setmenubutton — выберите кнопку “Админ панель” и вставьте URL
3) Укажите этот же URL в настройках мини-приложения админки.

Если Mini App уже подключена — используйте кнопку ниже.
        """
        
        if can_open_mini_app:
            builder = InlineKeyboardBuilder()
            builder.button(text="Открыть админ-панель", web_app=WebAppInfo(url=mini_app_url))
            await message.answer(admin_text, parse_mode="HTML", reply_markup=builder.as_markup())
        else:
            await message.answer(admin_text, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error handling admin button: {e}")
        await message.answer("❌ Ошибка загрузки админ панели.")


async def display_content(message, content, user_id: int, content_service, total_count: int, current_index: int):
    """Отображение контента"""
    try:
        # Получаем описание из text (для медиа-только контента это описание файла)
        text_content = content.text or ""
        is_media_only = getattr(content, 'is_media_only', False)
        
        # Формирование текста сообщения
        text = ""
        if not is_media_only and content.title and content.title.strip():
            text = f"<b>{content.title}</b>\n\n"
        
        # Обрабатываем теги пользователей в тексте
        if text_content and text_content.strip():
            processed_text = text_content
            user = message.from_user if hasattr(message, 'from_user') else None
            if user:
                processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
                processed_text = processed_text.replace('{last_name}', user.last_name or '')
                processed_text = processed_text.replace('{username}', user.username or '')
                processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
                processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
                processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
            text += processed_text
        
        # Убираем лишние переносы
        text = text.strip()

        # Определяем режим парсинга
        parse_mode = getattr(content, 'parse_mode', 'HTML')
        if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
            parse_mode = 'HTML'

        disable_preview = getattr(content, 'disable_web_page_preview', False)
        
        # Создание клавиатуры с хлебными крошками
        from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
        from ..services import SectionService, CategoryService
        from ..core.config import InfoBotConfig
        import os
        
        # Создаем сервисы для построения хлебных крошек
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        super_admin_id = admin_ids[0] if admin_ids else 649448149
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        section_service = SectionService(content_service.db, config)
        category_service = CategoryService(content_service.db, config)
        
        # Строим хлебные крошки
        breadcrumbs = await build_breadcrumbs(content.section_id, content.category_id, section_service, category_service)
        
        keyboard = create_content_keyboard(content, user_id, is_favorite=False, parent_category_id=None, breadcrumbs=breadcrumbs)
        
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
        
        # Отправка медиа или текста с обработкой ошибок (каждый файл отдельно, без группировки)
        # Для медиа-только контента caption содержит только описание (если есть), без title
        caption = text if text.strip() else None
        
        if content.photo_file_id:
            try:
                await message.answer_photo(
                photo=content.photo_file_id,
                    caption=caption,
                reply_markup=keyboard,
                    parse_mode=parse_mode
            )
            except Exception as e:
                logger.error(f"Error sending photo {content.photo_file_id}: {e}")
                # Если фото не удалось отправить, отправляем только текст
                await message.answer(
                    text=text + "\n\n⚠️ <i>Фото недоступно</i>",
                    reply_markup=keyboard,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_preview
                )
        elif content.video_file_id:
            try:
                await message.answer_video(
                video=content.video_file_id,
                    caption=caption,
                reply_markup=keyboard,
                    parse_mode=parse_mode
            )
            except Exception as e:
                logger.error(f"Error sending video {content.video_file_id}: {e}")
                # Если видео не удалось отправить, отправляем только текст
                await message.answer(
                    text=text + "\n\n⚠️ <i>Видео недоступно</i>",
                    reply_markup=keyboard,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_preview
                )
        elif content.document_file_id:
            try:
                await message.answer_document(
                document=content.document_file_id,
                    caption=caption,
                reply_markup=keyboard,
                    parse_mode=parse_mode
            )
            except Exception as e:
                logger.error(f"Error sending document {content.document_file_id}: {e}")
                # Если документ не удалось отправить, отправляем только текст
                await message.answer(
                    text=text + "\n\n⚠️ <i>Документ недоступен</i>",
                    reply_markup=keyboard,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_preview
                )
        elif content.audio_file_id:
            try:
                await message.answer_audio(
                    audio=content.audio_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=parse_mode
                )
            except Exception as e:
                logger.error(f"Error sending audio {content.audio_file_id}: {e}")
                # Если аудио не удалось отправить, отправляем только текст
                await message.answer(
                    text=text + "\n\n⚠️ <i>Аудио недоступно</i>",
                    reply_markup=keyboard,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_preview
                )
        elif content.voice_file_id:
            try:
                await message.answer_voice(
                    voice=content.voice_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=parse_mode
                )
            except Exception as e:
                logger.error(f"Error sending voice {content.voice_file_id}: {e}")
                # Если голосовое сообщение не удалось отправить, отправляем только текст
                await message.answer(
                    text=text + "\n\n⚠️ <i>Голосовое сообщение недоступно</i>",
                    reply_markup=keyboard,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_preview
                )
        else:
            await message.answer(
                text=text,
                reply_markup=keyboard,
                parse_mode=parse_mode,
                disable_web_page_preview=disable_preview
            )
                
    except Exception as e:
        logger.error(f"Error displaying content: {e}")
        await message.answer("❌ Ошибка отображения контента.")


def register_welcome_callback_handlers(router: Router):
    """Регистрация обработчиков callback кнопок приветствий"""
    
    @router.callback_query(lambda c: c.data.startswith('welcome_') and 
                          not c.data.startswith('welcome_contact_info:') and 
                          not c.data.startswith('welcome_contact_request:'))
    async def handle_welcome_callback(callback_query: CallbackQuery, state: FSMContext):
        """Обработчик callback кнопок приветствий (исключая contact_info и contact_request)"""
        try:
            await callback_query.answer()
            
            callback_data = callback_query.data
            logger.info(f"Welcome callback received: {callback_data}")
            
            # Обработка различных callback кнопок приветствий
            if callback_data == "welcome_help":
                await callback_query.message.answer(
                    "🆘 <b>Помощь</b>\n\n"
                    "Я - ваш информационный помощник. "
                    "Используйте меню ниже для навигации по разделам.",
                    parse_mode="HTML"
                )
            elif callback_data == "welcome_contact":
                await callback_query.message.answer(
                    "📞 <b>Контакты</b>\n\n"
                    "Для связи с администратором используйте кнопку 'Обратная связь' в меню.",
                    parse_mode="HTML"
                )
            elif callback_data == "welcome_info":
                await callback_query.message.answer(
                    "ℹ️ <b>Информация</b>\n\n"
                    "Этот бот содержит полезную информацию, организованную по разделам. "
                    "Выберите интересующий вас раздел из меню.",
                    parse_mode="HTML"
                )
            else:
                # Неизвестный callback
                await callback_query.message.answer(
                    "❓ Неизвестная команда. Используйте меню для навигации.",
                    parse_mode="HTML"
                )
                
        except Exception as e:
            logger.error(f"Error handling welcome callback: {e}")
            await callback_query.answer("❌ Произошла ошибка")


def register_media_handlers(router: Router, user_service: UserService, admin_service: AdminService, database_service=None):
    """Регистрация обработчиков для работы с медиафайлами"""
    
    @router.message()
    async def handle_media_messages(message: Message, state: FSMContext):
        """Обработка медиафайлов для получения File ID"""
        try:
            user_id = message.from_user.id
            
            # Проверяем, является ли пользователь админом или редактором
            is_admin = await admin_service.is_admin(user_id)
            
            if not is_admin:
                return  # Игнорируем сообщения от не-админов
            
            # Обрабатываем только медиафайлы
            if message.photo or message.video or message.document or message.audio or message.voice or message.video_note:
                logger.info(f"Processing media message from admin {user_id}: photo={bool(message.photo)}, video={bool(message.video)}, document={bool(message.document)}, audio={bool(message.audio)}, voice={bool(message.voice)}, video_note={bool(message.video_note)}")
                await process_media_for_file_id(message, user_id, database_service)
                
        except Exception as e:
            logger.error(f"Error handling media message: {e}")

    async def process_media_for_file_id(message: Message, user_id: int, database_service=None):
        """Обработка медиафайла для получения File ID"""
        try:
            # Проверяем, есть ли медиафайл в сообщении
            if message.photo:
                # Фото
                photo = message.photo[-1]  # Берем самое большое фото
                file_id = photo.file_id
                file_unique_id = photo.file_unique_id
                file_size = photo.file_size
                
                await message.answer(
                    f"📷 <b>File ID для фото:</b>\n\n"
                    f"<code>{file_id}</code>\n\n"
                    f"<b>Дополнительная информация:</b>\n"
                    f"• Unique ID: <code>{file_unique_id}</code>\n"
                    f"• Размер: {file_size or 'Неизвестно'} байт\n\n"
                    f"💡 <b>Как использовать:</b>\n"
                    f"Скопируйте File ID и вставьте в поле 'Photo File ID' в админ-панели.",
                    parse_mode="HTML"
                )
                
            elif message.video:
                # Видео
                video = message.video
                file_id = video.file_id
                file_unique_id = video.file_unique_id
                file_size = video.file_size
                duration = video.duration
                width = video.width
                height = video.height
                
                await message.answer(
                    f"🎥 <b>File ID для видео:</b>\n\n"
                    f"<code>{file_id}</code>\n\n"
                    f"<b>Дополнительная информация:</b>\n"
                    f"• Unique ID: <code>{file_unique_id}</code>\n"
                    f"• Размер: {file_size or 'Неизвестно'} байт\n"
                    f"• Длительность: {duration or 'Неизвестно'} сек\n"
                    f"• Разрешение: {width}x{height}\n\n"
                    f"💡 <b>Как использовать:</b>\n"
                    f"Скопируйте File ID и вставьте в поле 'Video File ID' в админ-панели.",
                    parse_mode="HTML"
                )
                
            elif message.document:
                # Документ
                document = message.document
                file_id = document.file_id
                file_unique_id = document.file_unique_id
                file_size = document.file_size
                file_name = document.file_name
                
                await message.answer(
                    f"📄 <b>File ID для документа:</b>\n\n"
                    f"<code>{file_id}</code>\n\n"
                    f"<b>Дополнительная информация:</b>\n"
                    f"• Unique ID: <code>{file_unique_id}</code>\n"
                    f"• Размер: {file_size or 'Неизвестно'} байт\n"
                    f"• Имя файла: {file_name or 'Неизвестно'}\n\n"
                    f"💡 <b>Как использовать:</b>\n"
                    f"Скопируйте File ID и вставьте в поле 'Document File ID' в админ-панели.",
                    parse_mode="HTML"
                )
                
            elif message.audio:
                # Аудио
                audio = message.audio
                file_id = audio.file_id
                file_unique_id = audio.file_unique_id
                file_size = audio.file_size
                duration = audio.duration
                title = audio.title
                performer = audio.performer
                
                await message.answer(
                    f"🎵 <b>File ID для аудио:</b>\n\n"
                    f"<code>{file_id}</code>\n\n"
                    f"<b>Дополнительная информация:</b>\n"
                    f"• Unique ID: <code>{file_unique_id}</code>\n"
                    f"• Размер: {file_size or 'Неизвестно'} байт\n"
                    f"• Длительность: {duration or 'Неизвестно'} сек\n"
                    f"• Название: {title or 'Неизвестно'}\n"
                    f"• Исполнитель: {performer or 'Неизвестно'}\n\n"
                    f"💡 <b>Как использовать:</b>\n"
                    f"Скопируйте File ID и вставьте в поле 'Audio File ID' в админ-панели.",
                    parse_mode="HTML"
                )
                
                
            elif message.voice:
                # Голосовое сообщение
                voice = message.voice
                file_id = voice.file_id
                file_unique_id = voice.file_unique_id
                file_size = voice.file_size
                duration = voice.duration
                
                # Проверяем, есть ли ожидающий запрос для голосового сообщения
                from ..api.database_api import DatabaseAPI
                if database_service:
                    db_api = DatabaseAPI(database_service.database_url)
                else:
                    db_api = DatabaseAPI()
                await db_api.initialize()
                
                # Пытаемся завершить ожидающий запрос
                success = await db_api.complete_pending_file_id(user_id, 'voice', file_id)
                
                if success:
                    await message.answer(
                        f"🎤 <b>File ID получен!</b>\n\n"
                        f"<code>{file_id}</code>\n\n"
                        f"✅ File ID автоматически отправлен в админ-панель.\n"
                        f"Проверьте поле 'Voice File ID' в форме приветствия.",
                        parse_mode="HTML"
                    )
                else:
                    await message.answer(
                        f"🎤 <b>File ID для голосового сообщения:</b>\n\n"
                        f"<code>{file_id}</code>\n\n"
                        f"<b>Дополнительная информация:</b>\n"
                        f"• Unique ID: <code>{file_unique_id}</code>\n"
                        f"• Размер: {file_size or 'Неизвестно'} байт\n"
                        f"• Длительность: {duration or 'Неизвестно'} сек\n\n"
                        f"💡 <b>Как использовать:</b>\n"
                        f"Скопируйте File ID и вставьте в поле 'Voice File ID' в админ-панели.",
                        parse_mode="HTML"
                    )
                
            elif message.video_note:
                # Видеосообщение
                video_note = message.video_note
                file_id = video_note.file_id
                file_unique_id = video_note.file_unique_id
                file_size = video_note.file_size
                duration = video_note.duration
                length = video_note.length
                
                logger.info(f"Processing video note from user {user_id}, file_id: {file_id}")
                
                # Проверяем, есть ли ожидающий запрос для видеосообщения
                from ..api.database_api import DatabaseAPI
                if database_service:
                    db_api = DatabaseAPI(database_service.database_url)
                else:
                    db_api = DatabaseAPI()
                await db_api.initialize()
                
                # Пытаемся завершить ожидающий запрос
                success = await db_api.complete_pending_file_id(user_id, 'video_note', file_id)
                
                logger.info(f"Video note pending request completion result: {success}")
                
                if success:
                    await message.answer(
                        f"📹 <b>File ID получен!</b>\n\n"
                        f"<code>{file_id}</code>\n\n"
                        f"✅ File ID автоматически отправлен в админ-панель.\n"
                        f"Проверьте поле 'Video Note File ID' в форме приветствия.",
                        parse_mode="HTML"
                    )
                else:
                    await message.answer(
                        f"📹 <b>File ID для видеосообщения:</b>\n\n"
                        f"<code>{file_id}</code>\n\n"
                        f"<b>Дополнительная информация:</b>\n"
                        f"• Unique ID: <code>{file_unique_id}</code>\n"
                        f"• Размер: {file_size or 'Неизвестно'} байт\n"
                        f"• Длительность: {duration or 'Неизвестно'} сек\n"
                        f"• Размер: {length}x{length} пикселей\n\n"
                        f"💡 <b>Как использовать:</b>\n"
                        f"Скопируйте File ID и вставьте в поле 'Video Note File ID' в админ-панели.",
                        parse_mode="HTML"
                    )
                
            else:
                # Нет медиафайла
                await message.answer(
                    "📎 <b>Получение File ID</b>\n\n"
                    "Отправьте медиафайл (фото, видео, документ, аудио, голос или видеосообщение) "
                    "и я покажу вам его File ID.\n\n"
                    "<b>Поддерживаемые типы файлов:</b>\n"
                    "• 📷 Фото\n"
                    "• 🎥 Видео\n"
                    "• 📄 Документы\n"
                    "• 🎵 Аудио\n"
                    "• 🎤 Голосовые сообщения\n"
                    "• 📹 Видеосообщения\n\n"
                    "💡 <b>Совет:</b> File ID нужен для использования медиафайлов в приветствиях и постах.",
                    parse_mode="HTML"
                )
                
        except Exception as e:
            logger.error(f"Error in get_file_id command: {e}")
            await message.answer("❌ Произошла ошибка при получении File ID.")

