"""
Обработчики callback запросов для категорий и контента
"""

import logging
import os
from aiogram import Router, F
from aiogram.types import CallbackQuery

from ..services import SectionService, CategoryService

logger = logging.getLogger(__name__)


async def safe_edit_text(callback: CallbackQuery, text: str, reply_markup=None, parse_mode="HTML", disable_web_page_preview: bool = False):
    """Безопасное редактирование текста сообщения с обработкой ошибки 'message is not modified'"""
    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
            disable_web_page_preview=disable_web_page_preview
        )
    except Exception as e:
        if "message is not modified" not in str(e):
            logger.error(f"Error editing message: {e}")
            raise
        # Игнорируем ошибку "message is not modified"


async def safe_edit_media(callback: CallbackQuery, media, reply_markup=None):
    """Безопасное редактирование медиа сообщения с обработкой ошибки 'message is not modified'"""
    try:
        await callback.message.edit_media(media=media, reply_markup=reply_markup)
    except Exception as e:
        if "message is not modified" not in str(e):
            logger.error(f"Error editing media: {e}")
            raise
        # Игнорируем ошибку "message is not modified"


def _is_valid_file_id(file_id: str) -> bool:
    """Проверка валидности file_id"""
    if not file_id:
        return False
    
    # Telegram file_id обычно начинается с определенных префиксов
    # и не содержит пути к файлам или эмодзи
    if file_id.startswith(('📁', '📄', '🎥', '🖼️')):
        return False
    
    if '/' in file_id or '\\' in file_id:
        return False
    
    # Минимальная длина file_id
    if len(file_id) < 10:
        return False
    
    return True


async def _send_content_message(
    callback: CallbackQuery, 
    content, 
    section, 
    section_service, 
    category_service, 
    favorite_service, 
    is_first: bool = False
):
    """Вспомогательная функция для отправки контента"""
    try:
        is_media_only = getattr(content, 'is_media_only', False)
        text = ""
        if not is_media_only and content.title and content.title.strip():
            text = f"📄 <b>{content.title}</b>\n"
        if content.text:
            processed_text = content.text
            user = callback.from_user
            processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
            processed_text = processed_text.replace('{last_name}', user.last_name or '')
            processed_text = processed_text.replace('{username}', user.username or '')
            processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
            processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
            processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
            text += f"\n{processed_text}"

        user_id = callback.from_user.id
        is_favorite = await favorite_service.is_favorite(user_id, content.id)
        
        from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
        breadcrumbs = await build_breadcrumbs(section.id, None, section_service, category_service)
        keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs)
        
        # Определяем режим парсинга
        parse_mode = getattr(content, 'parse_mode', 'HTML')
        if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
            parse_mode = 'HTML'
        disable_preview = getattr(content, 'disable_web_page_preview', False)
        
        # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
        caption = text if text.strip() else None

        # Проверяем, есть ли медиа в исходном сообщении
        has_media_in_original = (
            callback.message.photo or 
            callback.message.video or 
            callback.message.document or 
            callback.message.audio or 
            callback.message.voice or
            callback.message.video_note
        )
        
        if content.photo_file_id and _is_valid_file_id(content.photo_file_id):
            if is_first and has_media_in_original:
                # Редактируем исходное сообщение только если оно было медиа
                try:
                    from aiogram.types import InputMediaPhoto
                    media = InputMediaPhoto(media=content.photo_file_id, caption=caption, parse_mode=parse_mode)
                    await safe_edit_media(callback, media, keyboard)
                except Exception as e:
                    logger.warning(f"Cannot edit media, sending new message: {e}")
                    await callback.message.answer_photo(
                        photo=content.photo_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
            else:
                await callback.message.answer_photo(
                    photo=content.photo_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=parse_mode
                )
        elif content.video_file_id and _is_valid_file_id(content.video_file_id):
            if is_first and has_media_in_original:
                try:
                    from aiogram.types import InputMediaVideo
                    media = InputMediaVideo(media=content.video_file_id, caption=caption, parse_mode=parse_mode)
                    await safe_edit_media(callback, media, keyboard)
                except Exception as e:
                    logger.warning(f"Cannot edit media, sending new message: {e}")
                    await callback.message.answer_video(
                        video=content.video_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
            else:
                await callback.message.answer_video(
                    video=content.video_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=parse_mode
                )
        elif content.document_file_id and _is_valid_file_id(content.document_file_id):
            if is_first and has_media_in_original:
                try:
                    from aiogram.types import InputMediaDocument
                    media = InputMediaDocument(media=content.document_file_id, caption=caption, parse_mode=parse_mode)
                    await safe_edit_media(callback, media, keyboard)
                except Exception as e:
                    logger.warning(f"Cannot edit media, sending new message: {e}")
                    await callback.message.answer_document(
                        document=content.document_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
            else:
                await callback.message.answer_document(
                    document=content.document_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=parse_mode
                )
        elif content.audio_file_id and _is_valid_file_id(content.audio_file_id):
            if is_first and has_media_in_original:
                try:
                    from aiogram.types import InputMediaAudio
                    media = InputMediaAudio(media=content.audio_file_id, caption=caption, parse_mode=parse_mode)
                    await safe_edit_media(callback, media, keyboard)
                except Exception as e:
                    logger.warning(f"Cannot edit media, sending new message: {e}")
                    await callback.message.answer_audio(
                        audio=content.audio_file_id,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
            else:
                await callback.message.answer_audio(
                    audio=content.audio_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=parse_mode
                )
        elif content.voice_file_id and _is_valid_file_id(content.voice_file_id):
            # Для голосовых сообщений всегда отправляем новое сообщение
            await callback.message.answer_voice(
                voice=content.voice_file_id,
                caption=caption,
                reply_markup=keyboard,
                parse_mode=parse_mode
            )
        else:
            # Текстовое сообщение
            if is_first:
                # Редактируем исходное сообщение для первого текстового контента
                await safe_edit_text(callback, text if text.strip() else " ", keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
            else:
                await callback.message.answer(
                    text=text if text.strip() else " ",
                    reply_markup=keyboard,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_preview
                )
    except Exception as e:
        logger.error(f"Error sending content message: {e}", exc_info=True)
        raise


def register_callback_handlers(router: Router, section_service: SectionService, category_service: CategoryService, content_service=None, config=None, db_service=None):
    """Регистрация обработчиков callback запросов"""
    
    # ВАЖНО: Более специфичные обработчики должны быть зарегистрированы раньше
    # section_no_category должен быть ПЕРЕД section:, чтобы правильно обрабатываться
    
    @router.callback_query(F.data.startswith("section_no_category:"))
    async def handle_section_no_category(callback: CallbackQuery):
        """Обработка выбора контента без категории для раздела"""
        try:
            logger.info(f"🔵 section_no_category callback received: {callback.data}")
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            logger.info(f"✅ Processing section_no_category callback for section_id: {section_id}")
            
            # Создаем экземпляры сервисов
            from ..services import ContentService, SectionService, FavoriteService, CategoryService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            section_service = SectionService(db_service, config)
            content_service = ContentService(db_service, config)
            
            # Получение раздела
            section = await section_service.get_section_by_id(section_id)
            if not section:
                logger.error(f"Section {section_id} not found")
                await callback.message.edit_text("❌ Раздел не найден.")
                return
            
            logger.info(f"Section found: {section.title}")
            
            # Получаем настройки пагинации
            from ..utils.pagination import get_pagination_settings
            pagination_settings = await get_pagination_settings(db_service)
            # Если пагинация отключена (None), показываем все элементы (используем большое число)
            DEFAULT_PER_PAGE = pagination_settings.get("content_per_page") or 10000
            # Получаем настройку сортировки контента
            sort_order = await content_service.get_content_sort_order()
            
            logger.info(f"Fetching content without category for section {section_id}, page=1, per_page={DEFAULT_PER_PAGE}, no_category=True")
            
            # Получаем контент без категории для раздела (пагинация)
            contents_page, total = await content_service.get_content_by_section_paginated(
                section_id, page=1, per_page=DEFAULT_PER_PAGE, no_category=True, sort_by=sort_order
            )
            contents_without_category = contents_page
            
            logger.info(f"Found {len(contents_without_category)} contents without category (total: {total})")
            
            if not contents_without_category:
                logger.warning(f"No content without category found for section {section_id}")
                new_text = f"📂 <b>{section.title}</b>\n\nВ этом разделе нет контента без категории."
                
                # Создаем клавиатуру с кнопкой "Назад к разделам"
                from aiogram.utils.keyboard import InlineKeyboardBuilder
                builder = InlineKeyboardBuilder()
                builder.button(
                    text="⬅️ Назад к разделам",
                    callback_data="back_to_sections"
                )
                builder.adjust(1)
                keyboard = builder.as_markup()
                
                await safe_edit_text(callback, new_text, keyboard)
                return
            
            # Создаем сервисы для обработки контента
            favorite_service = FavoriteService(db_service, config)
            category_service = CategoryService(db_service, config)
                
            # Отображаем первое сообщение с редактированием исходного
            # Остальные отправляем как новые сообщения
            first_content = contents_without_category[0]
            remaining_contents = contents_without_category[1:]
            
            # Обрабатываем первое сообщение
            logger.info(f"Processing first content (ID: {first_content.id}, title: {first_content.title})")
            await _send_content_message(
                callback, first_content, section, section_service, category_service, 
                favorite_service, is_first=True
            )
            
            # Обрабатываем остальные сообщения
            for i, content in enumerate(remaining_contents):
                logger.info(f"Processing content {i+2}/{len(contents_without_category)} (ID: {content.id}, title: {content.title})")
                await _send_content_message(
                    callback, content, section, section_service, category_service,
                    favorite_service, is_first=False
                )
                # Небольшая задержка между сообщениями
                import asyncio
                await asyncio.sleep(0.3)

            # Пагинация
            from math import ceil
            total_pages = ceil(max(total, 1) / DEFAULT_PER_PAGE)
            if total_pages > 1:
                from ..keyboards.inline import create_pagination_keyboard
                pagination_kb = create_pagination_keyboard(
                    current_page=1,
                    total_pages=total_pages,
                    prefix=f"section_content:{section_id}"
                    )
                await callback.message.answer(
                    f"Страница 1/{total_pages}",
                    reply_markup=pagination_kb
                )
            
            logger.info(f"✅ Successfully displayed {len(contents_without_category)} contents without category")
            
            # Закрываем соединение с БД (создано внутри функции)
            await db_service.close()
            
        except Exception as e:
            logger.error(f"❌ Error handling section no category: {e}", exc_info=True)
            await callback.answer("❌ Ошибка загрузки контента без категории.")
            try:
                if 'db_service' in locals():
                    await db_service.close()
            except:
                pass
    
    @router.callback_query(F.data.startswith("category:"))
    async def handle_category_callback(callback: CallbackQuery):
        """Обработка выбора категории"""
        try:
            await callback.answer()
            category_id = int(callback.data.split(":")[1])
            
            # Получение контента категории
            from ..services import ContentService, CategoryService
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
            
            # Создаем экземпляр CategoryService
            category_service = CategoryService(db_service, config)
            
            # Получение категории
            category = await category_service.get_category_by_id(category_id)
            if not category:
                await callback.message.edit_text("❌ Категория не найдена.")
                return
            
            # Проверяем, есть ли у категории подкатегории (с пагинацией)
            from ..utils.pagination import get_pagination_settings
            pagination_settings = await get_pagination_settings(db_service)
            # Если пагинация отключена (None), показываем все элементы (используем большое число)
            DEFAULT_CAT_PER_PAGE = pagination_settings.get("categories_per_page") or 10000
            subcategories_page, total_subcats = await category_service.get_child_categories_paginated(
                category_id, page=1, per_page=DEFAULT_CAT_PER_PAGE
            )
            
            if subcategories_page:
                # Если есть подкатегории, показываем их с пагинацией
                from aiogram.utils.keyboard import InlineKeyboardBuilder
                from math import ceil
                builder = InlineKeyboardBuilder()
                
                # Кнопки подкатегорий
                for subcat in subcategories_page:
                    emoji = subcat.emoji if subcat.emoji else "📁"
                    builder.button(
                        text=f"{emoji} {subcat.title}",
                        callback_data=f"category:{subcat.id}"
                    )
                
                # Пагинация подкатегорий
                total_pages = ceil(max(total_subcats, 1) / DEFAULT_CAT_PER_PAGE)
                if total_pages > 1:
                    builder.button(text="⬅️", callback_data=f"subcatpage:{category_id}:1")
                    builder.button(text=f"1/{total_pages}", callback_data="noop")
                    if total_pages > 1:
                        builder.button(text="➡️", callback_data=f"subcatpage:{category_id}:2")
                
                # Кнопка "Назад"
                if category.parent_id:
                    builder.button(
                        text="⬅️ Назад",
                        callback_data=f"category:{category.parent_id}"
                    )
                else:
                    builder.button(
                        text="⬅️ Назад к разделам",
                        callback_data="back_to_sections"
                    )
                
                builder.adjust(1)
                keyboard = builder.as_markup()
                new_text = f"📁 <b>{category.title}</b>\n\nВыберите подкатегорию:"
                
                # Безопасное редактирование сообщения
                await safe_edit_text(callback, new_text, keyboard)
            else:
                # Если подкатегорий нет, показываем контент с пагинацией
                from ..utils.pagination import get_pagination_settings
                pagination_settings = await get_pagination_settings(db_service)
                # Если пагинация отключена (None), показываем все элементы (используем большое число)
                DEFAULT_PER_PAGE = pagination_settings.get("content_per_page") or 10000
                sort_order = await content_service.get_content_sort_order()
                contents_page, total = await content_service.get_content_by_category_paginated(
                    category_id, page=1, per_page=DEFAULT_PER_PAGE, sort_by=sort_order
                )
                
                if not contents_page:
                    new_text = f"📁 <b>{category.title}</b>\n\nВ этой категории пока нет контента."
                    
                    # Создаем клавиатуру с кнопкой "Назад"
                    from aiogram.utils.keyboard import InlineKeyboardBuilder
                    builder = InlineKeyboardBuilder()
                    
                    if category.parent_id:
                        # Если есть родительская категория, возвращаемся к ней
                        builder.button(
                            text="⬅️ Назад",
                            callback_data=f"category:{category.parent_id}"
                        )
                    else:
                        # Если нет родительской категории, возвращаемся к разделам
                        builder.button(
                            text="⬅️ Назад к разделам",
                            callback_data="back_to_sections"
                        )
                    
                    builder.adjust(1)
                    keyboard = builder.as_markup()
                    
                    await safe_edit_text(callback, new_text, keyboard)
                    return
                
                # Отображение постов первой страницы категории
                for i, content in enumerate(contents_page):
                    # Формирование текста сообщения
                    is_media_only = getattr(content, 'is_media_only', False)
                    text = ""
                    if not is_media_only and content.title and content.title.strip():
                        text = f"📄 <b>{content.title}</b>\n"
                    
                    if content.text:
                        processed_text = content.text
                        user = callback.from_user
                        processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
                        processed_text = processed_text.replace('{last_name}', user.last_name or '')
                        processed_text = processed_text.replace('{username}', user.username or '')
                        processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
                        processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
                        processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
                        text += f"\n{processed_text}"
                    
                    # Определяем режим парсинга
                    parse_mode = getattr(content, 'parse_mode', 'HTML')
                    if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
                        parse_mode = 'HTML'
                    disable_preview = getattr(content, 'disable_web_page_preview', False)
                    
                    # Проверяем, есть ли контент в избранном
                    from ..services import FavoriteService
                    favorite_service = FavoriteService(db_service, config)
                    user_id = callback.from_user.id
                    is_favorite = await favorite_service.is_favorite(user_id, content.id)
                    
                    # Создание клавиатуры с хлебными крошками
                    from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
                    from ..services import SectionService, CategoryService
                    
                    # Создаем сервисы для построения хлебных крошек
                    section_service = SectionService(db_service, config)
                    category_service = CategoryService(db_service, config)
                    
                    # Строим хлебные крошки
                    breadcrumbs = await build_breadcrumbs(category.section_id, category.id, section_service, category_service)
                    
                    keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs)
                    
                    # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
                    caption = text if text.strip() else None
                    
                    # Отправка медиа или текста с обработкой ошибок
                    if content.photo_file_id and _is_valid_file_id(content.photo_file_id):
                        try:
                            from aiogram.types import InputMediaPhoto
                            media = InputMediaPhoto(media=content.photo_file_id, caption=caption, parse_mode=parse_mode)
                            if i == 0:
                                await safe_edit_media(callback, media, keyboard)
                            else:
                                await callback.message.answer_photo(
                                    photo=content.photo_file_id,
                                    caption=caption,
                                    reply_markup=keyboard,
                                    parse_mode="HTML"
                                )
                        except Exception as e:
                            logger.error(f"Error sending photo {content.photo_file_id}: {e}")
                            # Если фото не удалось отправить, отправляем только текст
                            if i == 0:
                                await safe_edit_text(callback, text + "\n\n⚠️ <i>Фото недоступно</i>", keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
                            else:
                                await callback.message.answer(
                                    text=text + "\n\n⚠️ <i>Фото недоступно</i>",
                                    reply_markup=keyboard,
                                    parse_mode=parse_mode,
                                    disable_web_page_preview=disable_preview
                                )
                    elif content.video_file_id and _is_valid_file_id(content.video_file_id):
                        try:
                            from aiogram.types import InputMediaVideo
                            media = InputMediaVideo(media=content.video_file_id, caption=caption, parse_mode=parse_mode)
                            if i == 0:
                                await safe_edit_media(callback, media, keyboard)
                            else:
                                await callback.message.answer_video(
                                    video=content.video_file_id,
                                    caption=caption,
                                    reply_markup=keyboard,
                                    parse_mode="HTML"
                                )
                        except Exception as e:
                            logger.error(f"Error sending video {content.video_file_id}: {e}")
                            # Если видео не удалось отправить, отправляем только текст
                            error_text = (text if text.strip() else " ") + "\n\n⚠️ <i>Видео недоступно</i>"
                            if i == 0:
                                await safe_edit_text(callback, error_text, keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
                            else:
                                await callback.message.answer(
                                    text=error_text,
                                    reply_markup=keyboard,
                                    parse_mode=parse_mode,
                                    disable_web_page_preview=disable_preview
                                )
                    elif content.document_file_id and _is_valid_file_id(content.document_file_id):
                        try:
                            from aiogram.types import InputMediaDocument
                            media = InputMediaDocument(media=content.document_file_id, caption=caption, parse_mode=parse_mode)
                            if i == 0:
                                await safe_edit_media(callback, media, keyboard)
                            else:
                                await callback.message.answer_document(
                                    document=content.document_file_id,
                                    caption=caption,
                                    reply_markup=keyboard,
                                    parse_mode="HTML"
                                )
                        except Exception as e:
                            logger.error(f"Error sending document {content.document_file_id}: {e}")
                            # Если документ не удалось отправить, отправляем только текст
                            error_text = (text if text.strip() else " ") + "\n\n⚠️ <i>Документ недоступен</i>"
                            if i == 0:
                                await safe_edit_text(callback, error_text, keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
                            else:
                                await callback.message.answer(
                                    text=error_text,
                                    reply_markup=keyboard,
                                    parse_mode=parse_mode,
                                    disable_web_page_preview=disable_preview
                                )
                    elif content.audio_file_id and _is_valid_file_id(content.audio_file_id):
                        try:
                            from aiogram.types import InputMediaAudio
                            media = InputMediaAudio(media=content.audio_file_id, caption=caption, parse_mode=parse_mode)
                            if i == 0:
                                await safe_edit_media(callback, media, keyboard)
                            else:
                                await callback.message.answer_audio(
                                    audio=content.audio_file_id,
                                    caption=caption,
                                    reply_markup=keyboard,
                                    parse_mode="HTML"
                                )
                        except Exception as e:
                            logger.error(f"Error sending audio {content.audio_file_id}: {e}")
                            # Если аудио не удалось отправить, отправляем только текст
                            error_text = (text if text.strip() else " ") + "\n\n⚠️ <i>Аудио недоступно</i>"
                            if i == 0:
                                await safe_edit_text(callback, error_text, keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
                            else:
                                await callback.message.answer(
                                    text=error_text,
                                    reply_markup=keyboard,
                                    parse_mode=parse_mode,
                                    disable_web_page_preview=disable_preview
                                )
                    elif content.voice_file_id and _is_valid_file_id(content.voice_file_id):
                        try:
                            from aiogram.types import InputMediaVoice
                            media = InputMediaVoice(media=content.voice_file_id, caption=caption, parse_mode=parse_mode)
                            if i == 0:
                                await safe_edit_media(callback, media, keyboard)
                            else:
                                await callback.message.answer_voice(
                                    voice=content.voice_file_id,
                                    caption=caption,
                                    reply_markup=keyboard,
                                    parse_mode="HTML"
                                )
                        except Exception as e:
                            logger.error(f"Error sending voice {content.voice_file_id}: {e}")
                            # Если голосовое сообщение не удалось отправить, отправляем только текст
                            error_text = (text if text.strip() else " ") + "\n\n⚠️ <i>Голосовое сообщение недоступно</i>"
                            if i == 0:
                                await safe_edit_text(callback, error_text, keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
                            else:
                                await callback.message.answer(
                                    text=error_text,
                                    reply_markup=keyboard,
                                    parse_mode=parse_mode,
                                    disable_web_page_preview=disable_preview
                                )
                    else:
                        if i == 0:
                            await safe_edit_text(callback, text if text.strip() else " ", keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
                        else:
                            await callback.message.answer(
                                text=text,
                                reply_markup=keyboard,
                                parse_mode=parse_mode,
                                disable_web_page_preview=disable_preview
                            )
                
                # Пагинация постов категории
                from math import ceil
                total_pages = ceil(max(total, 1) / DEFAULT_PER_PAGE)
                if total_pages > 1:
                    from ..keyboards.inline import create_pagination_keyboard
                    pagination_kb = create_pagination_keyboard(
                        current_page=1,
                        total_pages=total_pages,
                        prefix=f"category_content:{category_id}"
                    )
                    await callback.message.answer(
                        f"Страница 1/{total_pages}",
                        reply_markup=pagination_kb
                            )
            
        except Exception as e:
            logger.error(f"Error handling category callback: {e}")
            await callback.answer("❌ Ошибка загрузки категории.")
    
    @router.callback_query(F.data.startswith("subcatpage:"))
    async def handle_subcategory_page(callback: CallbackQuery):
        """Пагинация подкатегорий"""
        try:
            await callback.answer()
            # Формат: subcatpage:{category_id}:{page}
            data = callback.data.split(":")
            if len(data) != 3:
                logger.error(f"Invalid subcategory pagination callback data: {callback.data}")
                return
            category_id = int(data[1])
            page = int(data[2])
            # Получаем настройки пагинации
            from ..utils.pagination import get_pagination_settings
            pagination_settings = await get_pagination_settings(db_service)
            # Если пагинация отключена (None), показываем все элементы (используем большое число)
            DEFAULT_CAT_PER_PAGE = pagination_settings.get("categories_per_page") or 10000

            from ..services import CategoryService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            from math import ceil

            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)

            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            category_service = CategoryService(db_service, config)

            # Получаем родительскую категорию
            category = await category_service.get_category_by_id(category_id)
            if not category:
                await callback.message.edit_text("❌ Категория не найдена.")
                await db_service.close()
                return

            # Получаем подкатегории с пагинацией
            subcategories_page, total = await category_service.get_child_categories_paginated(
                category_id, page=page, per_page=DEFAULT_CAT_PER_PAGE
            )

            if not subcategories_page:
                await callback.message.edit_text(f"📁 <b>{category.title}</b>\n\nПодкатегорий нет.", parse_mode="HTML")
                await db_service.close()
                return

            # Создаем клавиатуру
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()

            # Кнопки подкатегорий
            for subcat in subcategories_page:
                emoji = subcat.emoji if subcat.emoji else "📁"
                builder.button(
                    text=f"{emoji} {subcat.title}",
                    callback_data=f"category:{subcat.id}"
                )

            # Пагинация подкатегорий
            total_pages = ceil(max(total, 1) / DEFAULT_CAT_PER_PAGE)
            if total_pages > 1:
                if page > 1:
                    builder.button(text="⬅️", callback_data=f"subcatpage:{category_id}:{page-1}")
                builder.button(text=f"{page}/{total_pages}", callback_data="noop")
                if page < total_pages:
                    builder.button(text="➡️", callback_data=f"subcatpage:{category_id}:{page+1}")

            # Кнопка "Назад"
            if category.parent_id:
                builder.button(
                    text="⬅️ Назад",
                    callback_data=f"category:{category.parent_id}"
                )
            else:
                builder.button(
                    text="⬅️ Назад к разделам",
                    callback_data="back_to_sections"
                )

            builder.adjust(1)
            keyboard = builder.as_markup()
            new_text = f"📁 <b>{category.title}</b>\n\nВыберите подкатегорию:"
            
            await safe_edit_text(callback, new_text, keyboard)
            await db_service.close()
        except Exception as e:
            logger.error(f"Error in subcategory pagination: {e}")
            await callback.answer("❌ Ошибка пагинации подкатегорий")
    
    @router.callback_query(F.data.startswith("category_content:"))
    async def handle_category_content_page(callback: CallbackQuery):
        """Пагинация постов в категории"""
        try:
            await callback.answer()
            # Формат: category_content:{category_id}:page:{page}
            data = callback.data.split(":")
            logger.info(f"Category content pagination callback data: {callback.data}, split: {data}")
            if len(data) != 4 or data[0] != "category_content" or data[2] != "page":
                logger.error(f"Invalid category content pagination callback data: {callback.data}")
                await callback.answer("❌ Ошибка формата пагинации")
                return
            
            category_id = int(data[1])
            page = int(data[3])
            from ..utils.pagination import get_pagination_settings
            pagination_settings = await get_pagination_settings(db_service)
            # Если пагинация отключена (None), показываем все элементы (используем большое число)
            DEFAULT_PER_PAGE = pagination_settings.get("content_per_page") or 10000

            from ..services import ContentService, CategoryService, FavoriteService, SectionService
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
            category_service = CategoryService(db_service, config)
            favorite_service = FavoriteService(db_service, config)
            section_service = SectionService(db_service, config)

            # Получаем категорию
            category = await category_service.get_category_by_id(category_id)
            if not category:
                await callback.message.edit_text("❌ Категория не найдена.")
                await db_service.close()
                return

            # Получаем настройку сортировки контента
            sort_order = await content_service.get_content_sort_order()
            # Получаем посты с пагинацией
            contents_page, total = await content_service.get_content_by_category_paginated(
                category_id, page=page, per_page=DEFAULT_PER_PAGE, sort_by=sort_order
            )

            if not contents_page:
                await callback.message.edit_text(f"📁 <b>{category.title}</b>\n\nКонтент не найден для этой страницы.", parse_mode="HTML")
                await db_service.close()
                return

            # Отправляем посты страницы отдельными сообщениями
            from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
            from ..handlers.callback import _is_valid_file_id

            for content in contents_page:
                is_media_only = getattr(content, 'is_media_only', False)
                text = ""
                if not is_media_only and content.title and content.title.strip():
                    text = f"📄 <b>{content.title}</b>\n"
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

                user_id = callback.from_user.id
                is_favorite = await favorite_service.is_favorite(user_id, content.id)
                breadcrumbs = await build_breadcrumbs(category.section_id, category.id, section_service, category_service)
                keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs)

                # Определяем режим парсинга
                parse_mode = getattr(content, 'parse_mode', 'HTML')
                if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
                    parse_mode = 'HTML'
                disable_preview = getattr(content, 'disable_web_page_preview', False)

                # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
                caption = text if text.strip() else None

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

            # Пагинация
            from math import ceil
            total_pages = ceil(max(total, 1) / DEFAULT_PER_PAGE)
            from ..keyboards.inline import create_pagination_keyboard
            pagination_kb = create_pagination_keyboard(
                current_page=page,
                total_pages=total_pages,
                prefix=f"category_content:{category_id}"
            )
            await callback.message.answer(
                f"Страница {page}/{total_pages}",
                reply_markup=pagination_kb
            )

            await db_service.close()
        except Exception as e:
            logger.error(f"Error in category content pagination: {e}", exc_info=True)
            await callback.answer("❌ Ошибка пагинации постов категории")
    
    @router.callback_query(F.data.startswith("section:"))
    async def handle_section_callback(callback: CallbackQuery):
        """Обработка выбора раздела через callback"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            # Создаем экземпляры сервисов
            from ..services import CategoryService, SectionService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            section_service = SectionService(db_service, config)
            category_service = CategoryService(db_service, config)
            
            # Получение раздела
            section = await section_service.get_section_by_id(section_id)
            if not section:
                await callback.message.edit_text("❌ Раздел не найден.")
                return
            
            # Получение только корневых категорий для раздела
            categories = await category_service.get_root_categories(section_id)
            
            if categories:
                # Если есть категории, показываем их
                from ..keyboards.inline import create_categories_keyboard
                keyboard = create_categories_keyboard(categories)
                new_text = f"📂 <b>{section.title}</b>\n\nВыберите категорию:"
                
                # Безопасное редактирование сообщения
                await safe_edit_text(callback, new_text, keyboard)
            else:
                # Если категорий нет, показываем контент напрямую
                await handle_section_selection_callback(callback, section)
            
        except Exception as e:
            logger.error(f"Error handling section callback: {e}")
            await callback.answer("❌ Ошибка загрузки раздела.")
    
    @router.callback_query(F.data.startswith("section_categories:"))
    async def handle_section_categories(callback: CallbackQuery):
        """Обработка выбора категорий для раздела"""
        try:
            await callback.answer()
            section_id = int(callback.data.split(":")[1])
            
            # Создаем экземпляры сервисов
            from ..services import CategoryService, SectionService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            section_service = SectionService(db_service, config)
            category_service = CategoryService(db_service, config)
            
            # Получение раздела
            section = await section_service.get_section_by_id(section_id)
            if not section:
                await callback.message.edit_text("❌ Раздел не найден.")
                return
            
            # Получение только родительских категорий для раздела
            categories = await category_service.get_root_categories(section_id)
            
            if not categories:
                new_text = f"📂 <b>{section.title}</b>\n\nВ этом разделе нет категорий."
                
                # Создаем клавиатуру с кнопкой "Назад к разделам"
                from aiogram.utils.keyboard import InlineKeyboardBuilder
                builder = InlineKeyboardBuilder()
                builder.button(
                    text="⬅️ Назад к разделам",
                    callback_data="back_to_sections"
                )
                builder.adjust(1)
                keyboard = builder.as_markup()
                
                await safe_edit_text(callback, new_text, keyboard)
                return
            
            # Показываем категории
            from ..keyboards.inline import create_categories_keyboard
            keyboard = create_categories_keyboard(categories)
            new_text = f"📂 <b>{section.title}</b>\n\nВыберите категорию:"
            
            await safe_edit_text(callback, new_text, keyboard)
            
        except Exception as e:
            logger.error(f"Error handling section categories: {e}")
            await callback.answer("❌ Ошибка загрузки категорий.")
    
    @router.callback_query(F.data == "back_to_sections")
    async def handle_back_to_sections(callback: CallbackQuery):
        """Возврат к разделам"""
        try:
            await callback.answer()
            
            # Создаем экземпляр SectionService
            from ..services import SectionService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            section_service = SectionService(db_service, config)
            
            # Получение активных разделов
            sections = await section_service.get_active_sections()
            
            if sections:
                # Создание reply клавиатуры разделов
                from ..keyboards.reply import create_main_menu_keyboard
                keyboard = await create_main_menu_keyboard(sections, callback.from_user.id, config)
                
                sections_text = "📂 <b>Выберите раздел из меню ниже:</b>\n\n"
                for section in sections:
                    emoji = f"{section.emoji} " if section.emoji else ""
                    sections_text += f"{emoji}<b>{section.title}</b>\n"
                    if section.description:
                        sections_text += f"<i>{section.description}</i>\n"
                    sections_text += "\n"
                
                await callback.message.edit_text(
                    sections_text,
                    parse_mode="HTML"
                )
                
                # Отправляем новое сообщение с reply клавиатурой
                await callback.message.answer(
                    "Используйте кнопки меню для выбора раздела:",
                    reply_markup=keyboard
                )
            else:
                new_text = "📂 <b>Разделы</b>\n\nПока нет доступных разделов."
                if callback.message.text != new_text:
                    await callback.message.edit_text(
                        new_text,
                        parse_mode="HTML"
                    )
            
        except Exception as e:
            logger.error(f"Error handling back to sections: {e}")
            await callback.answer("❌ Ошибка возврата к разделам.")


async def handle_section_selection_callback(callback: CallbackQuery, section):
    """Обработка выбора раздела через callback"""
    try:
        logger.info(f"Handling section selection callback: {section.title}")
        from ..services import ContentService
        from ..database.database import DatabaseService
        from ..core.config import InfoBotConfig
        
        # Создание сервиса контента
        import os
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        super_admin_id = admin_ids[0] if admin_ids else 649448149
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        content_service = ContentService(db_service, config)
        
        # Получаем настройку сортировки контента
        sort_order = await content_service.get_content_sort_order()
        # Получение контента раздела
        contents = await content_service.get_content_by_section(section.id, sort_by=sort_order)
        logger.info(f"Found {len(contents)} contents for section {section.title}")
        
        if not contents:
            new_text = f"📂 <b>{section.title}</b>\n\nВ этом разделе пока нет контента."
            
            # Создаем клавиатуру с кнопкой "Назад к разделам"
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            
            builder.button(
                text="⬅️ Назад к разделам",
                callback_data="back_to_sections"
            )
            
            builder.adjust(1)
            keyboard = builder.as_markup()
            
            await safe_edit_text(callback, new_text, keyboard)
            return
        
        # Отображение первого контента
        content = contents[0]
        await display_content_callback(callback, content, callback.from_user.id, content_service, len(contents), 0, None, section.id)
        
    except Exception as e:
        logger.error(f"Error handling section selection callback: {e}")
        await callback.message.edit_text("❌ Ошибка загрузки раздела.")


async def display_content_callback(callback, content, user_id: int, content_service, total_count: int, current_index: int, parent_category_id: int = None, section_id: int = None):
    """Отображение контента через callback с хлебными крошками"""
    try:
        is_media_only = getattr(content, 'is_media_only', False)
        # Для медиа-только контента не показываем title
        text = ""
        if not is_media_only:
            if content.title and content.title.strip():
                text = f"<b>{content.title}</b>\n"

        # Категория (если есть) - только для обычного контента, не медиа-только
        if not is_media_only and content.category:
            text += f"🏷️ <i>Категория: {content.category.title}</i>\n\n"
        elif not is_media_only:
            text += "\n"

        # Обрабатываем теги пользователей
        if content.text:
            processed_text = content.text
            user = callback.from_user if hasattr(callback, 'from_user') else None
            if user:
                processed_text = processed_text.replace('{first_name}', user.first_name or 'Пользователь')
                processed_text = processed_text.replace('{last_name}', user.last_name or '')
                processed_text = processed_text.replace('{username}', user.username or '')
                processed_text = processed_text.replace('{full_name}', f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь')
                processed_text = processed_text.replace('{mention}', f"@{user.username}" if user.username else user.first_name or 'Пользователь')
                processed_text = processed_text.replace('{@username}', f"@{user.username}" if user.username else '')
            text += processed_text

        # Режим парсинга и превью
        parse_mode = getattr(content, 'parse_mode', 'HTML')
        if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
            parse_mode = 'HTML'
        disable_preview = getattr(content, 'disable_web_page_preview', False)
        
        # Создание клавиатуры с проверкой избранного
        from ..keyboards.inline import create_content_keyboard, build_breadcrumbs
        from ..services import FavoriteService, SectionService, CategoryService
        from ..core.config import InfoBotConfig
        from ..database.database import DatabaseService
        
        # Создаем сервисы
        bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
        admin_ids = [649448149]
        super_admin_id = admin_ids[0] if admin_ids else 649448149
        config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
        
        db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
        await db_service.initialize()
        favorite_service = FavoriteService(db_service, config)
        section_service = SectionService(db_service, config)
        category_service = CategoryService(db_service, config)
        
        # Проверяем, есть ли контент в избранном
        is_favorite = await favorite_service.is_favorite(user_id, content.id)
        
        # Строим хлебные крошки
        breadcrumbs = []
        if section_id and content.category_id:
            breadcrumbs = await build_breadcrumbs(section_id, content.category_id, section_service, category_service)
        
        keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id, breadcrumbs)
        
        # Кнопка "Назад" в зависимости от контекста
        if parent_category_id:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(
                text="⬅️ Назад",
                callback_data=f"category:{parent_category_id}"
            )
            builder.adjust(1)
            keyboard = builder.as_markup()
        elif section_id:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(
                text="⬅️ Назад к разделам",
                callback_data="back_to_sections"
            )
            builder.adjust(1)
            keyboard = builder.as_markup()
        
        # Обновление сообщения
        # Для медиа-только контента caption содержит только описание (если есть), без title и иконки
        caption = text if text.strip() else None
        
        if content.photo_file_id and _is_valid_file_id(content.photo_file_id):
            from aiogram.types import InputMediaPhoto
            media = InputMediaPhoto(media=content.photo_file_id, caption=caption, parse_mode=parse_mode)
            await safe_edit_media(callback, media, keyboard)
        elif content.video_file_id and _is_valid_file_id(content.video_file_id):
            from aiogram.types import InputMediaVideo
            media = InputMediaVideo(media=content.video_file_id, caption=caption, parse_mode=parse_mode)
            await safe_edit_media(callback, media, keyboard)
        elif content.document_file_id and _is_valid_file_id(content.document_file_id):
            from aiogram.types import InputMediaDocument
            media = InputMediaDocument(media=content.document_file_id, caption=caption, parse_mode=parse_mode)
            await safe_edit_media(callback, media, keyboard)
        else:
            # Безопасное редактирование сообщения
            await safe_edit_text(callback, text if text.strip() else " ", keyboard, parse_mode=parse_mode, disable_web_page_preview=disable_preview)
                
    except Exception as e:
        logger.error(f"Error displaying content callback: {e}")
        await callback.answer("❌ Ошибка отображения контента.")
