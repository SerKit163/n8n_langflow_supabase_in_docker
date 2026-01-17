"""
Обработчики избранного
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InputMediaPhoto, InputMediaVideo, InputMediaDocument
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from ..services import UserService, ContentService, FavoriteService
from ..core.config import InfoBotConfig
from ..keyboards.inline import create_content_keyboard

logger = logging.getLogger(__name__)


def register_favorites_handlers(
    router: Router,
    user_service: UserService,
    content_service: ContentService,
    favorite_service: FavoriteService,
    config: InfoBotConfig
):
    """Регистрация обработчиков избранного"""
    
    @router.message(Command("favorites"))
    async def favorites_command(message: Message, state: FSMContext):
        """Обработка команды /favorites"""
        try:
            await state.clear()
            
            user_id = message.from_user.id
            
            # Получение избранного пользователя
            favorites = await favorite_service.get_user_favorites(user_id)
            
            if not favorites:
                favorites_text = """
❤️ <b>Избранное</b>

У вас пока нет избранных материалов.

Добавляйте понравившийся контент в избранное, 
нажимая на кнопку 🤍 при просмотре материалов.
                """
                await message.answer(favorites_text, parse_mode="HTML")
            else:
                # Показываем первый пост из избранного
                content = favorites[0]
                await display_favorite_content(message, content, user_id, favorite_service, len(favorites), 0)
            
        except Exception as e:
            logger.error(f"Error in favorites command: {e}")
            await message.answer("❌ Ошибка загрузки избранного.")
    
    @router.message(lambda m: m.text and ("Избранное" in m.text or "❤️" in m.text))
    async def favorites_button_handler(message: Message):
        """Обработка кнопки избранного (с учетом возможных переносов строк)"""
        try:
            # Проверяем, что это действительно кнопка избранного
            button_text = (message.text or "").strip().replace("\n", " ")
            if "Избранное" not in button_text:
                return
            
            user_id = message.from_user.id
            from ..utils.pagination import get_pagination_settings
            from ..database.database import DatabaseService
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            pagination_settings = await get_pagination_settings(db_service)
            DEFAULT_PER_PAGE = pagination_settings.get("favorites_per_page", 5)
            page = 1
            
            # Получение избранного пользователя с пагинацией
            favorites_page, total = await favorite_service.get_user_favorites_paginated(
                user_id, page=page, per_page=DEFAULT_PER_PAGE
            )
            
            if not favorites_page:
                favorites_text = """
❤️ <b>Избранное</b>

У вас пока нет избранных материалов.

Добавляйте понравившийся контент в избранное, 
нажимая на кнопку 🤍 при просмотре материалов.
                """
                await message.answer(favorites_text, parse_mode="HTML")
            else:
                # Показываем посты первой страницы
                from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
                from ..services import SectionService, CategoryService
                from ..handlers.callback import _is_valid_file_id
                
                section_service = SectionService(favorite_service.db, config)
                category_service = CategoryService(favorite_service.db, config)
                
                for content in favorites_page:
                    # Проверяем, является ли контент избранным
                    is_favorite = await favorite_service.is_favorite(user_id, content.id)
                    
                    # Строим хлебные крошки
                    breadcrumbs = []
                    if content.category_id:
                        category = await category_service.get_category_by_id(content.category_id)
                        if category:
                            breadcrumbs = await build_breadcrumbs(category.section_id, content.category_id, section_service, category_service)
                    elif content.section_id:
                        breadcrumbs = await build_breadcrumbs(content.section_id, None, section_service, category_service)
                    
                    # Создаем клавиатуру с контекстом "favorites"
                    keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs, context="favorites")
                    
                    # Формируем текст
                    is_media_only = getattr(content, 'is_media_only', False)
                    text = ""
                    if not is_media_only and content.title and content.title.strip():
                        text = f"📄 <b>{content.title}</b>\n\n"
                    if content.text:
                        processed_text = content.text
                        user = message.from_user
                        processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
                        processed_text = processed_text.replace('{last_name}', user.last_name or '')
                        processed_text = processed_text.replace('{username}', user.username or '')
                        processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
                        processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
                        processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
                        text += processed_text
                    
                    # Определяем режим парсинга
                    parse_mode = getattr(content, 'parse_mode', 'HTML')
                    if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
                        parse_mode = 'HTML'
                    disable_preview = getattr(content, 'disable_web_page_preview', False)
                    
                    # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
                    caption = text if text.strip() else None
                    
                    # Отправляем контент
                    try:
                        if content.photo_file_id and _is_valid_file_id(content.photo_file_id):
                            await message.answer_photo(
                                photo=content.photo_file_id,
                                caption=caption,
                                reply_markup=keyboard,
                                parse_mode=parse_mode
                            )
                        elif content.video_file_id and _is_valid_file_id(content.video_file_id):
                            await message.answer_video(
                                video=content.video_file_id,
                                caption=caption,
                                reply_markup=keyboard,
                                parse_mode=parse_mode
                            )
                        elif content.document_file_id and _is_valid_file_id(content.document_file_id):
                            await message.answer_document(
                                document=content.document_file_id,
                                caption=caption,
                                reply_markup=keyboard,
                                parse_mode=parse_mode
                            )
                        elif content.audio_file_id and _is_valid_file_id(content.audio_file_id):
                            await message.answer_audio(
                                audio=content.audio_file_id,
                                caption=caption,
                                reply_markup=keyboard,
                                parse_mode=parse_mode
                            )
                        elif content.voice_file_id and _is_valid_file_id(content.voice_file_id):
                            await message.answer_voice(
                                voice=content.voice_file_id,
                                caption=caption,
                                reply_markup=keyboard,
                                parse_mode=parse_mode
                            )
                        else:
                            await message.answer(
                                text=text if text.strip() else " ",
                                reply_markup=keyboard,
                                parse_mode=parse_mode,
                                disable_web_page_preview=disable_preview
                            )
                    except Exception as media_error:
                        logger.warning(f"Error sending media for content {content.id}: {media_error}")
                        await message.answer(text if text.strip() else " ", reply_markup=keyboard, parse_mode=parse_mode)
                
                # Пагинация
                from math import ceil
                total_pages = ceil(max(total, 1) / DEFAULT_PER_PAGE)
                if total_pages > 1:
                    from ..keyboards.inline import create_pagination_keyboard
                    pagination_kb = create_pagination_keyboard(
                        current_page=page,
                        total_pages=total_pages,
                        prefix="favorite_page"
                    )
                    await message.answer(
                        f"Страница {page}/{total_pages}",
                        reply_markup=pagination_kb
                    )
            
        except Exception as e:
            logger.error(f"Error in favorites button handler: {e}", exc_info=True)
            await message.answer("❌ Ошибка загрузки избранного.")
    
    @router.callback_query(F.data.startswith("favorite:"))
    async def favorite_callback(callback: CallbackQuery):
        """Обработка добавления/удаления из избранного"""
        try:
            await callback.answer()
            
            # Парсим callback данные
            parts = callback.data.split(":")
            content_id = int(parts[1])
            context = parts[2] if len(parts) > 2 else None
            user_id = callback.from_user.id
            
            # Проверка, есть ли уже в избранном
            is_favorite = await favorite_service.is_favorite(user_id, content_id)
            
            if is_favorite:
                # Удаление из избранного
                success = await favorite_service.remove_from_favorites(user_id, content_id)
                if success:
                    # Получаем контент из БД для создания клавиатуры
                    from ..services import ContentService
                    from ..database.database import DatabaseService
                    from ..core.config import InfoBotConfig
                    import os
                    
                    bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
                    admin_ids = [649448149]
                    super_admin_id = admin_ids[0] if admin_ids else 649448149
                    config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
                    
                    db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
                    await db_service.initialize()
                    content_service = ContentService(db_service, config)
                    
                    content = await content_service.get_content_by_id(content_id)
                    if content:
                        # Определяем контекст навигации
                        if context == "favorites":
                            # Пользователь пришел из избранного
                            new_keyboard = create_content_keyboard(
                                content=content,
                                user_id=user_id,
                                is_favorite=False,
                                parent_category_id=None,  # Нет родительской категории
                                context="favorites"
                            )
                        elif content.category_id:
                            # Пользователь пришел из категории
                            from ..keyboards.inline import build_breadcrumbs
                            from ..services import SectionService, CategoryService
                            
                            # Создаем сервисы для построения хлебных крошек
                            section_service = SectionService(db_service, config)
                            category_service = CategoryService(db_service, config)
                            
                            # Строим хлебные крошки
                            breadcrumbs = await build_breadcrumbs(content.section_id, content.category_id, section_service, category_service)
                            
                            new_keyboard = create_content_keyboard(
                                content=content,
                                user_id=user_id,
                                is_favorite=False,
                                parent_category_id=None,
                                breadcrumbs=breadcrumbs
                            )
                        else:
                            # Пользователь пришел из раздела (пост без категории)
                            from ..keyboards.inline import build_breadcrumbs
                            from ..services import SectionService, CategoryService
                            
                            # Создаем сервисы для построения хлебных крошек
                            section_service = SectionService(db_service, config)
                            category_service = CategoryService(db_service, config)
                            
                            # Строим хлебные крошки
                            breadcrumbs = await build_breadcrumbs(content.section_id, None, section_service, category_service)
                            
                            new_keyboard = create_content_keyboard(
                                content=content,
                                user_id=user_id,
                                is_favorite=False,
                                parent_category_id=None,
                                breadcrumbs=breadcrumbs
                            )
                    else:
                        new_keyboard = callback.message.reply_markup
                    
                    if callback.message.photo:
                        media = InputMediaPhoto(
                            media=callback.message.photo[-1].file_id,
                            caption=callback.message.caption,
                            parse_mode="HTML"
                        )
                        await callback.message.edit_media(media=media, reply_markup=new_keyboard)
                    elif callback.message.video:
                        media = InputMediaVideo(
                            media=callback.message.video.file_id,
                            caption=callback.message.caption,
                            parse_mode="HTML"
                        )
                        await callback.message.edit_media(media=media, reply_markup=new_keyboard)
                    elif callback.message.document:
                        media = InputMediaDocument(
                            media=callback.message.document.file_id,
                            caption=callback.message.caption,
                            parse_mode="HTML"
                        )
                        await callback.message.edit_media(media=media, reply_markup=new_keyboard)
                    else:
                        await callback.message.edit_text(
                            text=callback.message.text,
                            reply_markup=new_keyboard,
                            parse_mode="HTML"
                        )
                else:
                    await callback.answer("❌ Ошибка удаления из избранного")
            else:
                # Добавление в избранное
                success = await favorite_service.add_to_favorites(user_id, content_id)
                if success:
                    # Получаем контент из БД для создания клавиатуры
                    from ..services import ContentService
                    from ..database.database import DatabaseService
                    from ..core.config import InfoBotConfig
                    import os
                    
                    bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
                    admin_ids = [649448149]
                    super_admin_id = admin_ids[0] if admin_ids else 649448149
                    config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
                    
                    db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
                    await db_service.initialize()
                    content_service = ContentService(db_service, config)
                    
                    content = await content_service.get_content_by_id(content_id)
                    if content:
                        # Определяем контекст навигации
                        if context == "favorites":
                            # Пользователь пришел из избранного
                            new_keyboard = create_content_keyboard(
                                content=content,
                                user_id=user_id,
                                is_favorite=True,
                                parent_category_id=None,  # Нет родительской категории
                                context="favorites"
                            )
                        elif content.category_id:
                            # Пользователь пришел из категории
                            from ..keyboards.inline import build_breadcrumbs
                            from ..services import SectionService, CategoryService
                            
                            # Создаем сервисы для построения хлебных крошек
                            section_service = SectionService(db_service, config)
                            category_service = CategoryService(db_service, config)
                            
                            # Строим хлебные крошки
                            breadcrumbs = await build_breadcrumbs(content.section_id, content.category_id, section_service, category_service)
                            
                            new_keyboard = create_content_keyboard(
                                content=content,
                                user_id=user_id,
                                is_favorite=True,
                                parent_category_id=None,
                                breadcrumbs=breadcrumbs
                            )
                        else:
                            # Пользователь пришел из раздела (пост без категории)
                            from ..keyboards.inline import build_breadcrumbs
                            from ..services import SectionService, CategoryService
                            
                            # Создаем сервисы для построения хлебных крошек
                            section_service = SectionService(db_service, config)
                            category_service = CategoryService(db_service, config)
                            
                            # Строим хлебные крошки
                            breadcrumbs = await build_breadcrumbs(content.section_id, None, section_service, category_service)
                            
                            new_keyboard = create_content_keyboard(
                                content=content,
                                user_id=user_id,
                                is_favorite=True,
                                parent_category_id=None,
                                breadcrumbs=breadcrumbs
                            )
                    else:
                        new_keyboard = callback.message.reply_markup
                    
                    if callback.message.photo:
                        media = InputMediaPhoto(
                            media=callback.message.photo[-1].file_id,
                            caption=callback.message.caption,
                            parse_mode="HTML"
                        )
                        await callback.message.edit_media(media=media, reply_markup=new_keyboard)
                    elif callback.message.video:
                        media = InputMediaVideo(
                            media=callback.message.video.file_id,
                            caption=callback.message.caption,
                            parse_mode="HTML"
                        )
                        await callback.message.edit_media(media=media, reply_markup=new_keyboard)
                    elif callback.message.document:
                        media = InputMediaDocument(
                            media=callback.message.document.file_id,
                            caption=callback.message.caption,
                            parse_mode="HTML"
                        )
                        await callback.message.edit_media(media=media, reply_markup=new_keyboard)
                    else:
                        await callback.message.edit_text(
                            text=callback.message.text,
                            reply_markup=new_keyboard,
                            parse_mode="HTML"
                        )
                else:
                    await callback.answer("❌ Ошибка добавления в избранное")
            
        except Exception as e:
            logger.error(f"Error in favorite callback: {e}")
            await callback.answer("❌ Ошибка работы с избранным")

    @router.callback_query(F.data.startswith("favorite_page:"))
    async def favorite_page_callback(callback: CallbackQuery):
        """Пагинация избранного по страницам"""
        try:
            await callback.answer()
            # Формат: favorite_page:page:{page}
            data = callback.data.split(":")
            logger.info(f"Favorite pagination callback data: {callback.data}, split: {data}")
            if len(data) != 3 or data[0] != "favorite_page" or data[1] != "page":
                logger.error(f"Invalid favorite pagination callback data: {callback.data}")
                await callback.answer("❌ Ошибка формата пагинации")
                return
            
            page = int(data[2])
            user_id = callback.from_user.id
            DEFAULT_PER_PAGE = 5

            # Получение избранного с пагинацией
            favorites_page, total = await favorite_service.get_user_favorites_paginated(
                user_id, page=page, per_page=DEFAULT_PER_PAGE
            )

            if not favorites_page:
                await callback.message.edit_text("❤️ Избранное пусто для этой страницы.")
                return

            # Отправляем посты страницы отдельными сообщениями
            from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
            from ..services import SectionService, CategoryService
            from ..handlers.callback import _is_valid_file_id
            
            section_service = SectionService(favorite_service.db, config)
            category_service = CategoryService(favorite_service.db, config)

            for content in favorites_page:
                # Проверяем, является ли контент избранным
                is_favorite = await favorite_service.is_favorite(user_id, content.id)
                
                # Строим хлебные крошки
                breadcrumbs = []
                if content.category_id:
                    category = await category_service.get_category_by_id(content.category_id)
                    if category:
                        breadcrumbs = await build_breadcrumbs(category.section_id, content.category_id, section_service, category_service)
                elif content.section_id:
                    breadcrumbs = await build_breadcrumbs(content.section_id, None, section_service, category_service)
                
                # Создаем клавиатуру с контекстом "favorites"
                keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs, context="favorites")
                
                # Формируем текст
                is_media_only = getattr(content, 'is_media_only', False)
                text = ""
                if not is_media_only and content.title and content.title.strip():
                    text = f"📄 <b>{content.title}</b>\n\n"
                if content.text:
                    processed_text = content.text
                    user = callback.from_user
                    processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
                    processed_text = processed_text.replace('{last_name}', user.last_name or '')
                    processed_text = processed_text.replace('{username}', user.username or '')
                    processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
                    processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
                    processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
                    text += processed_text
                
                # Определяем режим парсинга
                parse_mode = getattr(content, 'parse_mode', 'HTML')
                if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
                    parse_mode = 'HTML'
                disable_preview = getattr(content, 'disable_web_page_preview', False)
                
                # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
                caption = text if text.strip() else None
                
                # Отправляем контент
                try:
                    if content.photo_file_id and _is_valid_file_id(content.photo_file_id):
                        await callback.message.answer_photo(
                            photo=content.photo_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode=parse_mode
                        )
                    elif content.video_file_id and _is_valid_file_id(content.video_file_id):
                        await callback.message.answer_video(
                            video=content.video_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode=parse_mode
                        )
                    elif content.document_file_id and _is_valid_file_id(content.document_file_id):
                        await callback.message.answer_document(
                            document=content.document_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode=parse_mode
                        )
                    elif content.audio_file_id and _is_valid_file_id(content.audio_file_id):
                        await callback.message.answer_audio(
                            audio=content.audio_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode=parse_mode
                        )
                    elif content.voice_file_id and _is_valid_file_id(content.voice_file_id):
                        await callback.message.answer_voice(
                            voice=content.voice_file_id,
                            caption=caption,
                            reply_markup=keyboard,
                            parse_mode=parse_mode
                        )
                    else:
                        await callback.message.answer(
                            text=text if text.strip() else " ",
                            reply_markup=keyboard,
                            parse_mode=parse_mode,
                            disable_web_page_preview=disable_preview
                        )
                except Exception as media_error:
                    logger.warning(f"Error sending media for content {content.id}: {media_error}")
                    await callback.message.answer(text, reply_markup=keyboard, parse_mode=parse_mode)

            # Пагинация
            from math import ceil
            total_pages = ceil(max(total, 1) / DEFAULT_PER_PAGE)
            from ..keyboards.inline import create_pagination_keyboard
            pagination_kb = create_pagination_keyboard(
                current_page=page,
                total_pages=total_pages,
                prefix="favorite_page"
            )
            await callback.message.answer(
                f"Страница {page}/{total_pages}",
                reply_markup=pagination_kb
            )

        except Exception as e:
            logger.error(f"Error in favorite_page_callback: {e}", exc_info=True)
            await callback.answer("❌ Ошибка пагинации избранного")


async def display_favorite_content(message: Message, content, user_id: int, favorite_service: FavoriteService, total_count: int, current_index: int):
    """Отображение контента из избранного"""
    try:
        is_media_only = getattr(content, 'is_media_only', False)
        # Для медиа-только контента не показываем title
        text = ""
        if not is_media_only:
            if content.title and content.title.strip():
                text = f"<b>{content.title}</b>\n\n"
        
        # Обрабатываем теги пользователей в тексте
        if content.text:
            processed_text = content.text
            # Заменяем теги на реальные данные пользователя
            user = message.from_user
            processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
            processed_text = processed_text.replace('{last_name}', user.last_name or '')
            processed_text = processed_text.replace('{username}', user.username or '')
            processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
            processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
            processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
            text += processed_text
        
        # Определяем режим парсинга из настроек контента
        parse_mode = getattr(content, 'parse_mode', 'HTML')
        if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
            parse_mode = 'HTML'
        
        # Создаем клавиатуру с правильным состоянием избранного
        is_favorite = await favorite_service.is_favorite(user_id, content.id)
        keyboard = create_content_keyboard(content, user_id, is_favorite)
        
        # Добавляем навигацию если есть несколько постов
        if total_count > 1:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            
            builder = InlineKeyboardBuilder()
            
            # Кнопка избранного
            favorite_text = "❤️ Избранное" if is_favorite else "🤍 Избранное"
            builder.button(
                text=favorite_text,
                callback_data=f"favorite:{content.id}"
            )
            
            # Навигация
            if current_index > 0:
                builder.button(
                    text="⬅️",
                    callback_data=f"favorite_prev:{content.id}"
                )
            
            builder.button(
                text=f"{current_index + 1}/{total_count}",
                callback_data="noop"
            )
            
            if current_index < total_count - 1:
                builder.button(
                    text="➡️",
                    callback_data=f"favorite_next:{content.id}"
                )
            
            # Кнопка "Назад к разделам"
            builder.button(
                text="⬅️ Назад к разделам",
                callback_data="back_to_sections"
            )
            
            builder.adjust(1, 3, 1)
            keyboard = builder.as_markup()
        
        # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
        caption = text if text.strip() else None
        
        # Отправляем контент с обработкой ошибок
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
                    text=(text if text.strip() else " ") + "\n\n⚠️ <i>Фото недоступно</i>",
                    reply_markup=keyboard,
                    parse_mode=parse_mode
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
                    parse_mode=parse_mode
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
                    parse_mode=parse_mode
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
                    parse_mode=parse_mode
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
                    parse_mode=parse_mode
                )
        else:
            await message.answer(
                text=text if text.strip() else " ",
                reply_markup=keyboard,
                parse_mode=parse_mode
            )
                
    except Exception as e:
        logger.error(f"Error displaying favorite content: {e}")
        await message.answer("❌ Ошибка отображения контента.")