"""
Обработчики контента
"""

import logging
from typing import Optional
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from ..keyboards.inline import create_content_keyboard, create_pagination_keyboard, create_categories_keyboard
from ..services import UserService, ContentService, SectionService, AnalyticsService
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)


def validate_russian_phone(phone: str) -> bool:
    """
    Валидация российского номера телефона
    Принимает форматы:
    - +79271234567 (11 цифр после +7)
    - 89271234567 (11 цифр, начинается с 8)
    - 9271234567 (10 цифр, начинается с 9)
    """
    import re
    
    # Убираем все пробелы, дефисы и скобки
    phone = re.sub(r'[\s\-\(\)]', '', phone.strip())
    
    # Проверяем форматы
    # Формат: +7XXXXXXXXXX (11 цифр после +7)
    if re.match(r'^\+7\d{10}$', phone):
        return True
    
    # Формат: 8XXXXXXXXXX (11 цифр, начинается с 8)
    if re.match(r'^8\d{10}$', phone):
        return True
    
    # Формат: 9XXXXXXXXX (10 цифр, начинается с 9)
    if re.match(r'^9\d{9}$', phone):
        return True
    
    return False


def normalize_russian_phone(phone: str) -> str:
    """
    Нормализация российского номера телефона к формату +7XXXXXXXXXX
    """
    import re
    
    # Убираем все пробелы, дефисы и скобки
    phone = re.sub(r'[\s\-\(\)]', '', phone.strip())
    
    # Приводим к формату +7XXXXXXXXXX
    if phone.startswith('+7'):
        return phone
    elif phone.startswith('8'):
        # Заменяем 8 на +7
        return '+7' + phone[1:]
    elif phone.startswith('9'):
        # Добавляем +7 в начало
        return '+7' + phone
    
    return phone


def register_content_handlers(
    router: Router,
    user_service: UserService,
    content_service: ContentService,
    section_service: SectionService,
    config: InfoBotConfig
):
    """Регистрация обработчиков контента"""
    
    def _build_categories_page(categories, section_id: int, page: int, per_page: int = 10):
        """Создаем клавиатуру категорий с пагинацией"""
        start = (page - 1) * per_page
        end = start + per_page
        page_items = categories[start:end]
        kb = create_categories_keyboard(page_items)
        # Добавляем пагинацию
        total_pages = (len(categories) + per_page - 1) // per_page or 1
        if total_pages > 1:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            if page > 1:
                builder.button(text="⬅️", callback_data=f"catpage:{section_id}:{page-1}")
            builder.button(text=f"{page}/{total_pages}", callback_data="noop")
            if page < total_pages:
                builder.button(text="➡️", callback_data=f"catpage:{section_id}:{page+1}")
            builder.adjust(3)
            # комбинируем
            from aiogram.utils.keyboard import InlineKeyboardMarkup
            kb.inline_keyboard += builder.export().inline_keyboard
        return kb

    async def _show_section_no_category(message_or_callback, section, page: int = 1, per_page: Optional[int] = None):
        """Отображение контента раздела без категории с пагинацией"""
        sort_order = await content_service.get_content_sort_order()
        contents_page, total = await content_service.get_content_by_section_paginated(
            section.id, page=page, per_page=per_page, no_category=True, sort_by=sort_order
        )
        if not contents_page:
            text = f"📂 <b>{section.title}</b>\n\nВ этом разделе нет контента без категории."
            await message_or_callback.answer(text, parse_mode="HTML") if hasattr(message_or_callback, "answer") else message_or_callback.message.answer(text, parse_mode="HTML")
            return

        from math import ceil
        total_pages = ceil(max(total, 1) / per_page)

        for content in contents_page:
            text = f"<b>{content.title}</b>\n" if content.title and content.title.strip() else ""
            if content.text and content.text.strip():
                text += f"\n{content.text}" if text else content.text

            from ..services import FavoriteService
            favorite_service = FavoriteService(user_service.db, config)
            user_id = message_or_callback.from_user.id if hasattr(message_or_callback, "from_user") else message_or_callback.chat.id
            is_favorite = await favorite_service.is_favorite(user_id, content.id)

            from ..keyboards.inline import build_breadcrumbs
            breadcrumbs = await build_breadcrumbs(section.id, None, section_service, None)
            keyboard = create_content_keyboard(content, user_id, is_favorite, parent_category_id=None, breadcrumbs=breadcrumbs)

            if content.photo_file_id:
                await message_or_callback.message.answer_photo(photo=content.photo_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML") if hasattr(message_or_callback, "message") else message_or_callback.answer_photo(photo=content.photo_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML")
            elif content.video_file_id:
                await message_or_callback.message.answer_video(video=content.video_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML") if hasattr(message_or_callback, "message") else message_or_callback.answer_video(video=content.video_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML")
            elif content.document_file_id:
                await message_or_callback.message.answer_document(document=content.document_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML") if hasattr(message_or_callback, "message") else message_or_callback.answer_document(document=content.document_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML")
            elif content.audio_file_id:
                await message_or_callback.message.answer_audio(audio=content.audio_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML") if hasattr(message_or_callback, "message") else message_or_callback.answer_audio(audio=content.audio_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML")
            elif content.voice_file_id:
                await message_or_callback.message.answer_voice(voice=content.voice_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML") if hasattr(message_or_callback, "message") else message_or_callback.answer_voice(voice=content.voice_file_id, caption=text, reply_markup=keyboard, parse_mode="HTML")
            else:
                await message_or_callback.message.answer(text=text, reply_markup=keyboard, parse_mode="HTML") if hasattr(message_or_callback, "message") else message_or_callback.answer(text=text, reply_markup=keyboard, parse_mode="HTML")

        if total_pages > 1:
            pagination_kb = create_pagination_keyboard(
                current_page=page,
                total_pages=total_pages,
                prefix=f"section_content:{section.id}"
            )
            await message_or_callback.message.answer(f"Страница {page}/{total_pages}", reply_markup=pagination_kb) if hasattr(message_or_callback, "message") else message_or_callback.answer(f"Страница {page}/{total_pages}", reply_markup=pagination_kb)
    
    @router.callback_query(F.data.startswith("section:"))
    async def section_callback(callback: CallbackQuery):
        """Обработка выбора раздела"""
        try:
            await callback.answer()
            
            section_id = int(callback.data.split(":")[1])
            user_id = callback.from_user.id
            
            # Получение раздела
            section = await section_service.get_section_by_id(section_id)
            if not section:
                await callback.message.edit_text("❌ Раздел не найден.")
                return
            
            # Получение только родительских категорий для раздела
            from ..services import CategoryService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            
            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            config = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            category_service = CategoryService(db_service, config)
            
            categories = await category_service.get_root_categories(section_id)
            
            # Получаем настройку сортировки контента
            sort_order = await content_service.get_content_sort_order()
            # Получаем контент без категории для раздела (пагинация handled отдельно)
            contents_without_category, total_nc = await content_service.get_content_by_section_paginated(
                section_id, page=1, per_page=5, no_category=True, sort_by=sort_order
            )
            
            if categories and contents_without_category:
                from aiogram.utils.keyboard import InlineKeyboardBuilder
                from math import ceil
                builder = InlineKeyboardBuilder()
                
                # Кнопка "Без категории"
                builder.button(
                    text="📄 Без категории",
                    callback_data=f"section_no_category:{section_id}"
                )
                
                # Кнопки для каждой категории (первая страница)
                from ..utils.pagination import get_pagination_settings
                from ..database.database import DatabaseService
                db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
                await db_service.initialize()
                pagination_settings = await get_pagination_settings(db_service)
                per_page = pagination_settings.get("categories_per_page", 10)
                total_pages = ceil(len(categories) / per_page) if categories else 1
                for category in categories[:per_page]:
                    emoji = category.emoji if category.emoji else "📁"
                    builder.button(
                        text=f"{emoji} {category.title}",
                        callback_data=f"category:{category.id}"
                    )
                
                # Пагинация категорий
                if total_pages > 1:
                    builder.button(text="⬅️", callback_data=f"catpage:{section_id}:1")
                    builder.button(text=f"1/{total_pages}", callback_data="noop")
                    builder.button(text="➡️", callback_data=f"catpage:{section_id}:2")
                
                # Кнопка "Назад"
                builder.button(
                    text="⬅️ Назад к разделам",
                    callback_data="back_to_sections"
                )
                
                builder.adjust(1)
                keyboard = builder.as_markup()
                
                await callback.message.edit_text(
                    f"📂 <b>{section.title}</b>\n\n"
                    f"Выберите категорию или контент без категории:",
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            elif categories:
                # Если есть только категории, показываем их
                from aiogram.utils.keyboard import InlineKeyboardBuilder
                from math import ceil
                builder = InlineKeyboardBuilder()
                
                per_page = 10
                total_pages = ceil(len(categories) / per_page) if categories else 1
                for category in categories[:per_page]:
                    emoji = category.emoji if category.emoji else "📁"
                    builder.button(
                        text=f"{emoji} {category.title}",
                        callback_data=f"category:{category.id}"
                    )
                
                # Пагинация категорий
                if total_pages > 1:
                    builder.button(text="⬅️", callback_data=f"catpage:{section_id}:1")
                    builder.button(text=f"1/{total_pages}", callback_data="noop")
                    builder.button(text="➡️", callback_data=f"catpage:{section_id}:2")
                
                # Кнопка "Назад"
                builder.button(
                    text="⬅️ Назад к разделам",
                    callback_data="back_to_sections"
                )
                
                builder.adjust(1)
                keyboard = builder.as_markup()
                
                await callback.message.edit_text(
                    f"📂 <b>{section.title}</b>\n\n"
                    f"Выберите категорию:",
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            elif contents_without_category:
                # Если есть только контент без категории, показываем его сразу
                await _show_section_no_category(callback, section, page=1, per_page=5)
            else:
                # Если нет ни категорий, ни контента
                await callback.message.edit_text(
                    f"📂 <b>{section.title}</b>\n\n"
                    f"В этом разделе пока нет контента.",
                    parse_mode="HTML"
                )
            
            await db_service.close()
            
        except Exception as e:
            logger.error(f"Error in section callback: {e}")
            await callback.message.edit_text("❌ Ошибка загрузки раздела.")

    @router.callback_query(F.data.startswith("catpage:"))
    async def category_page_callback(callback: CallbackQuery):
        """Пагинация списка категорий"""
        try:
            await callback.answer()
            _, section_id, page = callback.data.split(":")
            section_id = int(section_id)
            page = int(page)
            per_page = 10

            # Получение категорий
            from ..services import CategoryService, ContentService
            from ..database.database import DatabaseService
            from ..core.config import InfoBotConfig
            import os
            from math import ceil

            bot_token = os.getenv("TELEGRAM_TOKEN", "test_token")
            admin_ids = [649448149]
            super_admin_id = admin_ids[0] if admin_ids else 649448149
            cfg = InfoBotConfig(bot_token=bot_token, super_admin_id=super_admin_id, admin_telegram_ids=admin_ids)

            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            category_service = CategoryService(db_service, cfg)
            section_service = SectionService(db_service, cfg)
            content_service = ContentService(db_service, cfg)

            section = await section_service.get_section_by_id(section_id)
            if not section:
                await callback.message.edit_text("❌ Раздел не найден.")
                await db_service.close()
                return

            # Получаем категории с пагинацией
            categories_page, total = await category_service.get_root_categories_paginated(
                section_id, page=page, per_page=per_page
            )

            if not categories_page:
                await callback.message.edit_text(f"📂 <b>{section.title}</b>\n\nКатегорий нет.", parse_mode="HTML")
                await db_service.close()
                return

            # Проверяем наличие контента без категории
            from ..utils.pagination import get_pagination_settings
            pagination_settings = await get_pagination_settings(db_service)
            content_per_page = pagination_settings.get("content_per_page", 5)
            sort_order = await content_service.get_content_sort_order()
            contents_nc, total_nc = await content_service.get_content_by_section_paginated(
                section_id, page=1, per_page=content_per_page, no_category=True, sort_by=sort_order
            )

            # Создаем клавиатуру
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()

            # Кнопка "Без категории" если есть контент
            if contents_nc:
                builder.button(
                    text="📄 Без категории",
                    callback_data=f"section_no_category:{section_id}"
                )

            # Кнопки категорий
            for category in categories_page:
                emoji = category.emoji if category.emoji else "📁"
                builder.button(
                    text=f"{emoji} {category.title}",
                    callback_data=f"category:{category.id}"
                )

            # Пагинация категорий
            total_pages = ceil(max(total, 1) / per_page)
            if total_pages > 1:
                if page > 1:
                    builder.button(text="⬅️", callback_data=f"catpage:{section_id}:{page-1}")
                builder.button(text=f"{page}/{total_pages}", callback_data="noop")
                if page < total_pages:
                    builder.button(text="➡️", callback_data=f"catpage:{section_id}:{page+1}")

            # Кнопка назад
            builder.button(
                text="⬅️ Назад к разделам",
                callback_data="back_to_sections"
            )

            builder.adjust(1)
            text = f"📂 <b>{section.title}</b>\n\nВыберите категорию или контент без категории:"
            await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
            await db_service.close()
        except Exception as e:
            logger.error(f"Error in category pagination: {e}")
            await callback.answer("❌ Ошибка пагинации категорий")
    
    
    @router.callback_query(F.data == "back_to_sections")
    async def back_to_sections_callback(callback: CallbackQuery):
        """Возврат к списку разделов"""
        try:
            await callback.answer()
            
            # Получение активных разделов
            sections = await section_service.get_active_sections()
            
            if not sections:
                await callback.message.edit_text(
                    "📂 <b>Разделы</b>\n\n"
                    "Пока нет доступных разделов.",
                    parse_mode="HTML"
                )
                return
            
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
            
        except Exception as e:
            logger.error(f"Error in back to sections callback: {e}")
    
    @router.callback_query(F.data.startswith("contact_request:"))
    async def contact_request_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка кнопки 'Оставить заявку' для контента - запуск FSM вопросника"""
        try:
            await callback.answer()
            
            # Парсим ID контента
            content_id = int(callback.data.split(":")[1])
            user_id = callback.from_user.id
            
            # Получаем контент
            content = await content_service.get_content_by_id(content_id)
            if not content:
                await callback.message.answer("❌ Контент не найден.")
                return
            
            # Сохраняем данные контента в состояние
            contact_text = getattr(content, 'contact_button_text', None) or "📞 Связаться с нами"
            contact_info = getattr(content, 'contact_info', None) or ""
            contact_request_name = getattr(content, 'contact_request_name', True)
            contact_request_phone = getattr(content, 'contact_request_phone', True)
            contact_request_message = getattr(content, 'contact_request_message', True)
            
            # Сохраняем настройки в состояние
            await state.update_data(
                content_id=content_id,
                welcome_id=None,  # Это заявка из контента
                contact_text=contact_text,
                contact_info=contact_info,
                contact_request_name=contact_request_name,
                contact_request_phone=contact_request_phone,
                contact_request_message=contact_request_message,
                collected_data={}
            )
            
            # Определяем, какие данные нужно собрать
            collected_data = {}
            
            # Начинаем FSM вопросник в зависимости от настроек
            if contact_request_name:
                await state.set_state("contact_request_name")
                await callback.message.answer(
                    f"{contact_text}\n\n"
                    "Для связи с нами нам нужна дополнительная информация.\n\n"
                    "👤 <b>Введите ваше имя:</b>",
                    parse_mode="HTML"
                )
            elif contact_request_phone:
                await state.set_state("contact_request_phone")
                await callback.message.answer(
                    f"{contact_text}\n\n"
                    "Для связи с нами нам нужна дополнительная информация.\n\n"
                    "📱 <b>Введите ваш номер телефона:</b>",
                    parse_mode="HTML"
                )
            elif contact_request_message:
                await state.set_state("contact_request_message")
                await callback.message.answer(
                    f"{contact_text}\n\n"
                    "Для связи с нами нам нужна дополнительная информация.\n\n"
                    "💬 <b>Напишите ваш вопрос или сообщение:</b>",
                    parse_mode="HTML"
                )
            else:
                # Если ничего не нужно собирать, отправляем информацию и завершаем
                await callback.message.answer(
                    f"{contact_text}\n\n{contact_info}",
                    parse_mode="HTML"
                )
                await state.clear()
            
        except Exception as e:
            logger.error(f"Error in contact request callback: {e}")
            await callback.message.answer("❌ Ошибка обработки заявки.")
            await state.clear()
    
    @router.callback_query(F.data.startswith("welcome_contact_request:"))
    async def welcome_contact_request_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка кнопки 'Оставить заявку' для приветствия - запуск FSM вопросника"""
        try:
            await callback.answer()
            
            # Парсим ID приветствия
            welcome_id = int(callback.data.split(":")[1])
            user_id = callback.from_user.id
            
            # Получаем приветствие из базы данных
            from ..database.database import DatabaseService
            from ..database.models import WelcomeMessage
            from sqlalchemy import select
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            
            try:
                async with db_service.get_session() as session:
                    query = select(WelcomeMessage).where(WelcomeMessage.id == welcome_id)
                    result = await session.execute(query)
                    welcome_msg = result.scalar_one_or_none()
                    
                    if not welcome_msg:
                        await callback.message.answer("❌ Приветственное сообщение не найдено.")
                        return
                    
                    # Сохраняем данные приветствия в состояние
                    contact_text = getattr(welcome_msg, 'contact_button_text', None) or "📞 Связаться с нами"
                    contact_info = getattr(welcome_msg, 'contact_info', None) or ""
                    contact_request_name = getattr(welcome_msg, 'contact_request_name', True)
                    contact_request_phone = getattr(welcome_msg, 'contact_request_phone', True)
                    contact_request_message = getattr(welcome_msg, 'contact_request_message', True)
                    
                    # Сохраняем настройки в состояние
                    await state.update_data(
                        content_id=None,  # Это заявка из приветствия
                        welcome_id=welcome_id,
                        contact_text=contact_text,
                        contact_info=contact_info,
                        contact_request_name=contact_request_name,
                        contact_request_phone=contact_request_phone,
                        contact_request_message=contact_request_message,
                        collected_data={}
                    )
                    
                    # Начинаем FSM вопросник в зависимости от настроек
                    if contact_request_name:
                        await state.set_state("contact_request_name")
                        await callback.message.answer(
                            f"{contact_text}\n\n"
                            "Для связи с нами нам нужна дополнительная информация.\n\n"
                            "👤 <b>Введите ваше имя:</b>",
                            parse_mode="HTML"
                        )
                    elif contact_request_phone:
                        await state.set_state("contact_request_phone")
                        await callback.message.answer(
                            f"{contact_text}\n\n"
                            "Для связи с нами нам нужна дополнительная информация.\n\n"
                            "📱 <b>Введите ваш номер телефона:</b>",
                            parse_mode="HTML"
                        )
                    elif contact_request_message:
                        await state.set_state("contact_request_message")
                        await callback.message.answer(
                            f"{contact_text}\n\n"
                            "Для связи с нами нам нужна дополнительная информация.\n\n"
                            "💬 <b>Напишите ваш вопрос или сообщение:</b>",
                            parse_mode="HTML"
                        )
                    else:
                        # Если ничего не нужно собирать, отправляем информацию и завершаем
                        await callback.message.answer(
                            f"{contact_text}\n\n{contact_info}",
                            parse_mode="HTML"
                        )
                        await state.clear()
            finally:
                await db_service.close()
            
        except Exception as e:
            logger.error(f"Error in welcome contact request callback: {e}")
            await callback.message.answer("❌ Ошибка обработки заявки.")
            await state.clear()
    
    @router.callback_query(F.data.startswith("order:"))
    async def order_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка кнопки 'Заказать' - запрос подтверждения согласия"""
        try:
            await callback.answer()
            
            # Парсим ID контента
            content_id = int(callback.data.split(":")[1])
            user_id = callback.from_user.id
            
            # Получаем контент
            content = await content_service.get_content_by_id(content_id)
            if not content:
                await callback.message.answer("❌ Контент не найден.")
                return
            
            # Сохраняем content_id в состояние для дальнейшей обработки
            await state.update_data(order_content_id=content_id)
            
            # Формируем сообщение с подтверждением
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            
            # Используем кастомное сообщение из базы данных, если оно есть, иначе используем значение по умолчанию
            default_message = (
                "📞 <b>Связаться с нами</b>\n\n"
                "Для связи с вами администраторам потребуется доступ к вашему профилю Telegram.\n\n"
                "Вы согласны поделиться ссылкой на ваш аккаунт?"
            )
            confirmation_text = getattr(content, 'order_confirmation_message', None) or default_message
            
            # Создаем клавиатуру с кнопками ДА/НЕТ
            builder = InlineKeyboardBuilder()
            builder.button(text="✅ ДА", callback_data=f"order_confirm:{content_id}")
            builder.button(text="❌ НЕТ", callback_data=f"order_cancel:{content_id}")
            builder.adjust(2)
            
            await callback.message.answer(
                confirmation_text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Error in order callback: {e}")
            await callback.message.answer("❌ Ошибка обработки запроса.")
            await state.clear()
    
    @router.callback_query(F.data.startswith("order_confirm:"))
    async def order_confirm_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка подтверждения заказа"""
        try:
            await callback.answer("✅ Заявка отправлена! Администратор свяжется с вами.")
            
            # Парсим ID контента
            content_id = int(callback.data.split(":")[1])
            user = callback.from_user
            
            # Получаем контент
            content = await content_service.get_content_by_id(content_id)
            if not content:
                await callback.message.answer("❌ Контент не найден.")
                await state.clear()
                return
            
            # Формируем сообщение для пользователя
            # Используем кастомное сообщение из базы данных, если оно есть, иначе используем значение по умолчанию
            default_message = (
                "✅ <b>Спасибо!</b>\n\n"
                "Мы получили вашу заявку. Администратор свяжется с вами в ближайшее время для уточнения деталей."
            )
            thank_you_message = getattr(content, 'order_thank_you_message', None) or default_message
            
            await callback.message.answer(thank_you_message, parse_mode="HTML")
            
            # Отправляем уведомление админам
            await notify_admins_about_order(callback.message, content_id, user)
            
            # Очищаем состояние
            await state.clear()
            
        except Exception as e:
            logger.error(f"Error in order confirm callback: {e}")
            await callback.message.answer("❌ Ошибка отправки заявки.")
            await state.clear()
    
    @router.callback_query(F.data.startswith("order_cancel:"))
    async def order_cancel_callback(callback: CallbackQuery, state: FSMContext):
        """Обработка отмены заказа"""
        try:
            await callback.answer("Заявка отменена.")
            await callback.message.answer("❌ Заявка отменена.")
            await state.clear()
        except Exception as e:
            logger.error(f"Error in order cancel callback: {e}")
            await state.clear()
    
    async def notify_admins_about_order(message: Message, content_id: int, user):
        """Уведомление администраторов о новой заявке на связь"""
        try:
            from ..database.database import DatabaseService
            from ..database.models import Admin, Section, Category
            from sqlalchemy import select
            
            # Получаем контент для информации о заказе
            content = await content_service.get_content_by_id(content_id)
            if not content:
                logger.error(f"Content {content_id} not found for order notification")
                return
            
            content_title = content.title if hasattr(content, 'title') and content.title else "Не указано"
            content_text = content.text if hasattr(content, 'text') and content.text else None
            
            # Получаем информацию о разделе и категории, а также список админов
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            
            section_title = "Не указано"
            category_title = None
            
            try:
                async with db_service.get_session() as session:
                    # Получаем раздел
                    if hasattr(content, 'section_id') and content.section_id:
                        section_result = await session.execute(
                            select(Section).where(Section.id == content.section_id)
                        )
                        section = section_result.scalar_one_or_none()
                        if section:
                            section_title = section.title
                    
                    # Получаем категорию
                    if hasattr(content, 'category_id') and content.category_id:
                        category_result = await session.execute(
                            select(Category).where(Category.id == content.category_id)
                        )
                        category = category_result.scalar_one_or_none()
                        if category:
                            category_title = category.title
                    
                    # Формируем сообщение для админов
                    admin_message = "📞 <b>Новая заявка на связь</b>\n\n"
                    admin_message += f"👤 <b>Пользователь:</b> "
                    admin_message += f"{user.first_name or 'Не указано'}"
                    if user.last_name:
                        admin_message += f" {user.last_name}"
                    admin_message += "\n"
                    if user.username:
                        admin_message += f"@{user.username}\n"
                    admin_message += f"🔗 <a href=\"tg://user?id={user.id}\">Связаться</a>\n"
                    
                    admin_message += f"\n📄 <b>Интересующий контент:</b>\n"
                    admin_message += f"{content_title}\n"
                    admin_message += f"📂 {section_title}"
                    if category_title:
                        admin_message += f" → {category_title}"
                    admin_message += "\n"
                    
                    admin_message += "\n💬 <b>Свяжитесь с клиентом для уточнения деталей</b>"
                    
                    # Получаем список активных админов и редакторов
                    query = select(Admin).where(Admin.is_active == True)
                    result = await session.execute(query)
                    admins = result.scalars().all()
                    
                    # Отправляем сообщение всем админам и редакторам
                    bot = message.bot
                    sent_count = 0
                    
                    for admin in admins:
                        try:
                            if admin.telegram_id:
                                await bot.send_message(
                                    chat_id=admin.telegram_id,
                                    text=admin_message,
                                    parse_mode="HTML",
                                    disable_web_page_preview=True
                                )
                                sent_count += 1
                                logger.info(f"Order notification sent to admin {admin.telegram_id}")
                        except Exception as e:
                            logger.error(f"Error sending order notification to admin {admin.telegram_id}: {e}")
                            continue
                    
                    logger.info(f"Order notification sent to {sent_count} admin(s)")
            finally:
                await db_service.close()
            
        except Exception as e:
            logger.error(f"Error notifying admins about order: {e}")
    
    @router.callback_query(F.data.startswith("contact_info:"))
    async def contact_info_callback(callback: CallbackQuery):
        """Обработка кнопки 'Контактная информация' для контента"""
        try:
            await callback.answer()
            
            # Парсим ID контента
            content_id = int(callback.data.split(":")[1])
            
            # Получаем контент
            content = await content_service.get_content_by_id(content_id)
            if not content:
                await callback.message.answer("❌ Контент не найден.")
                return
            
            # Формируем сообщение с контактной информацией
            contact_text = getattr(content, 'contact_button_text', None) or "📞 Контактная информация"
            contact_info = getattr(content, 'contact_info', None) or "Контактная информация не указана."
            
            info_message = f"""
{contact_text}

{contact_info}
            """
            
            await callback.message.answer(info_message, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in contact info callback: {e}")
            await callback.message.answer("❌ Ошибка загрузки информации.")
    
    @router.callback_query(F.data.startswith("welcome_contact_info:"))
    async def welcome_contact_info_callback(callback: CallbackQuery):
        """Обработка кнопки 'Контактная информация' для приветствия"""
        try:
            await callback.answer()
            
            # Парсим ID приветствия
            welcome_id = int(callback.data.split(":")[1])
            
            # Получаем приветствие из базы данных
            from ..database.database import DatabaseService
            from ..database.models import WelcomeMessage
            from sqlalchemy import select
            
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            
            try:
                async with db_service.get_session() as session:
                    query = select(WelcomeMessage).where(WelcomeMessage.id == welcome_id)
                    result = await session.execute(query)
                    welcome_msg = result.scalar_one_or_none()
                    
                    if not welcome_msg:
                        await callback.message.answer("❌ Приветственное сообщение не найдено.")
                        return
                    
                    # Формируем сообщение с контактной информацией
                    contact_text = getattr(welcome_msg, 'contact_button_text', None) or "📞 Контактная информация"
                    contact_info = getattr(welcome_msg, 'contact_info', None) or "Контактная информация не указана."
                    
                    # Получаем данные пользователя для подстановки тегов
                    user = callback.from_user
                    user_data = {
                        'first_name': user.first_name or 'Пользователь',
                        'last_name': user.last_name or '',
                        'username': user.username or '',
                        'full_name': f"{user.first_name or ''} {user.last_name or ''}".strip() or 'Пользователь',
                        'mention': f"@{user.username}" if user.username else (user.first_name or 'Пользователь')
                    }
                    
                    # Заменяем теги пользователя в контактной информации
                    from ..services.welcome_service import WelcomeService
                    welcome_service = WelcomeService(db_service)
                    contact_info = welcome_service._replace_user_tags(contact_info, user_data)
                    
                    # Заменяем пользовательские теги (custom tags) в контактной информации
                    from ..database.models import CustomTag
                    from sqlalchemy import select
                    
                    # Получаем все активные пользовательские теги
                    tags_query = select(CustomTag).where(CustomTag.is_active == True)
                    tags_result = await session.execute(tags_query)
                    custom_tags = tags_result.scalars().all()
                    
                    # Заменяем теги вида {tag_name} на tag_value
                    for tag in custom_tags:
                        tag_placeholder = f"{{{tag.tag_name}}}"
                        if tag_placeholder in contact_info:
                            contact_info = contact_info.replace(tag_placeholder, tag.tag_value)
                    
                    info_message = f"{contact_text}\n\n{contact_info}"
                    
                    # Определяем parse_mode для сообщения (используем parse_mode из первого тега, если есть)
                    parse_mode = "HTML"  # По умолчанию
                    if custom_tags and custom_tags[0].parse_mode:
                        parse_mode = custom_tags[0].parse_mode
                    
                    await callback.message.answer(info_message, parse_mode=parse_mode)
            finally:
                await db_service.close()
            
        except Exception as e:
            logger.error(f"Error in welcome contact info callback: {e}")
            await callback.message.answer("❌ Ошибка загрузки информации.")
    
    @router.callback_query(F.data.startswith("contact:"))
    async def contact_callback(callback: CallbackQuery):
        """Обработка обычной кнопки связи"""
        try:
            await callback.answer()
            
            # Парсим ID контента
            content_id = int(callback.data.split(":")[1])
            
            # Получаем контент
            content = await content_service.get_content_by_id(content_id)
            if not content:
                await callback.message.answer("❌ Контент не найден.")
                return
            
            # Формируем сообщение
            contact_text = getattr(content, 'contact_button_text', None) or "📞 Связаться"
            contact_info = getattr(content, 'contact_info', None) or "Для связи с нами обратитесь к администратору."
            
            contact_message = f"""
{contact_text}

{contact_info}
            """
            
            await callback.message.answer(contact_message, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error in contact callback: {e}")
            await callback.message.answer("❌ Ошибка обработки связи.")

    # FSM обработчики для вопросника связи
    # Используем кастомный фильтр для проверки состояния
    from aiogram.filters import BaseFilter
    from typing import Any, Awaitable, Callable, Dict
    
    class ContactRequestStateFilter(BaseFilter):
        """Фильтр для проверки состояния FSM контактных заявок"""
        
        async def __call__(self, message: Message, state: FSMContext) -> bool:
            """Проверяем, что пользователь в состоянии contact_request"""
            current_state = await state.get_state()
            return current_state and current_state.startswith("contact_request")
    
    @router.message(
        F.text,
        ContactRequestStateFilter(),
        lambda message: message.text and len(message.text.strip()) > 0 and not message.text.startswith('/')
    )
    async def contact_request_name_handler(message: Message, state: FSMContext):
        """Обработка ввода в вопроснике связи"""
        try:
            current_state = await state.get_state()
            logger.info(f"contact_request_name_handler: user {message.from_user.id}, state: {current_state}, text: '{message.text}'")
            
            data = await state.get_data()
            user_input = message.text.strip()
            
            # Инициализируем collected_data если его нет
            if "collected_data" not in data:
                data["collected_data"] = {}
            
            if current_state == "contact_request_name":
                logger.info(f"Processing name input: '{user_input}' for user {message.from_user.id}")
                logger.info(f"FSM data: {data}")
                
                # Сохраняем имя
                data["collected_data"]["name"] = user_input
                await state.update_data(collected_data=data["collected_data"])
                
                # Переходим к следующему вопросу
                logger.info(f"contact_request_phone: {data.get('contact_request_phone', True)}")
                logger.info(f"contact_request_message: {data.get('contact_request_message', True)}")
                
                if data.get("contact_request_phone", True):
                    await state.set_state("contact_request_phone")
                    await message.answer("📱 <b>Введите ваш номер телефона:</b>", parse_mode="HTML")
                elif data.get("contact_request_message", True):
                    await state.set_state("contact_request_message")
                    await message.answer("💬 <b>Напишите ваш вопрос или сообщение:</b>", parse_mode="HTML")
                else:
                    # Завершаем сбор данных
                    await finish_contact_request(message, state, data)
            
            elif current_state == "contact_request_phone":
                # Инициализируем collected_data если его нет
                if "collected_data" not in data:
                    data["collected_data"] = {}
                
                # Валидация российского номера телефона
                if not validate_russian_phone(user_input):
                    await message.answer(
                        "❌ <b>Неверный формат номера телефона!</b>\n\n"
                        "Пожалуйста, введите номер в одном из форматов:\n"
                        "• <code>+79271234567</code> (11 цифр после +7)\n"
                        "• <code>89271234567</code> (11 цифр, начинается с 8)\n"
                        "• <code>9271234567</code> (10 цифр, начинается с 9)\n\n"
                        "📱 <b>Повторите ввод номера телефона:</b>",
                        parse_mode="HTML"
                    )
                    return  # Остаемся в том же состоянии, ожидаем повторного ввода
                
                # Нормализуем номер телефона к формату +7XXXXXXXXXX
                normalized_phone = normalize_russian_phone(user_input)
                
                # Сохраняем телефон
                data["collected_data"]["phone"] = normalized_phone
                await state.update_data(collected_data=data["collected_data"])
                
                # Переходим к следующему вопросу
                if data.get("contact_request_message", True):
                    await state.set_state("contact_request_message")
                    await message.answer("💬 <b>Напишите ваш вопрос или сообщение:</b>", parse_mode="HTML")
                else:
                    # Завершаем сбор данных
                    await finish_contact_request(message, state, data)
            
            elif current_state == "contact_request_message":
                # Инициализируем collected_data если его нет
                if "collected_data" not in data:
                    data["collected_data"] = {}
                
                # Сохраняем сообщение
                data["collected_data"]["message"] = user_input
                await state.update_data(collected_data=data["collected_data"])
                
                # Завершаем сбор данных
                await finish_contact_request(message, state, data)
                
        except Exception as e:
            logger.error(f"Error in contact request name handler: {e}")
            await message.answer("❌ Ошибка обработки данных.")
            await state.clear()

    async def finish_contact_request(message: Message, state: FSMContext, data: dict):
        """Завершение сбора данных и отправка заявки"""
        try:
            user = message.from_user
            collected_data = data.get("collected_data", {})
            contact_text = data.get("contact_text", "📞 Связаться с нами")
            
            # Формируем итоговое сообщение для пользователя
            result_message = f"{contact_text}\n\n"
            result_message += "✅ <b>Ваша заявка принята!</b>\n\n"
            
            if collected_data:
                result_message += "<b>Ваши данные:</b>\n"
                if "name" in collected_data:
                    result_message += f"👤 Имя: {collected_data['name']}\n"
                if "phone" in collected_data:
                    result_message += f"📱 Телефон: {collected_data['phone']}\n"
                if "message" in collected_data:
                    result_message += f"💬 Сообщение: {collected_data['message']}\n"
            
            result_message += "\nАдминистратор свяжется с вами в ближайшее время."
            
            await message.answer(result_message, parse_mode="HTML")
            
            # Уведомляем администраторов о новой заявке
            await notify_admin_about_contact_request(message, data, collected_data)
            
            # Очищаем состояние
            await state.clear()
            
        except Exception as e:
            logger.error(f"Error finishing contact request: {e}")
            await message.answer("❌ Ошибка отправки заявки.")
            await state.clear()

    async def notify_admin_about_contact_request(message: Message, data: dict, collected_data: dict):
        """Уведомление администратора о новой заявке"""
        try:
            from ..database.database import DatabaseService
            from ..database.models import Admin
            from sqlalchemy import select
            
            user = message.from_user
            contact_text = data.get("contact_text", "📞 Связаться с нами")
            content_id = data.get("content_id")
            welcome_id = data.get("welcome_id")
            
            # Формируем сообщение для админов
            admin_message = f"🔔 <b>Новая заявка на связь</b>\n\n"
            admin_message += f"<b>От пользователя:</b>\n"
            admin_message += f"👤 Имя: {user.first_name or 'Не указано'}"
            if user.last_name:
                admin_message += f" {user.last_name}"
            admin_message += "\n"
            if user.username:
                admin_message += f"🔗 Username: @{user.username}\n"
            admin_message += f"🆔 Telegram ID: <code>{user.id}</code>\n"
            admin_message += f"🔗 <a href=\"tg://user?id={user.id}\">Ссылка на профиль</a>\n\n"
            
            admin_message += f"<b>Тип заявки:</b> {contact_text}\n"
            if content_id:
                admin_message += f"📄 ID контента: {content_id}\n"
            if welcome_id:
                admin_message += f"👋 ID приветствия: {welcome_id}\n"
            admin_message += "\n"
            
            if collected_data:
                admin_message += "<b>Собранные данные:</b>\n"
                if "name" in collected_data:
                    admin_message += f"👤 Имя: {collected_data['name']}\n"
                if "phone" in collected_data:
                    admin_message += f"📱 Телефон: {collected_data['phone']}\n"
                if "message" in collected_data:
                    admin_message += f"💬 Вопрос/сообщение: {collected_data['message']}\n"
            else:
                admin_message += "<i>Дополнительные данные не запрашивались</i>\n"
            
            # Получаем список активных админов из базы данных
            db_service = DatabaseService("sqlite+aiosqlite:///./info_bot.db")
            await db_service.initialize()
            
            try:
                async with db_service.get_session() as session:
                    query = select(Admin).where(Admin.is_active == True)
                    result = await session.execute(query)
                    admins = result.scalars().all()
                    
                    # Отправляем сообщение всем админам
                    bot = message.bot
                    sent_count = 0
                    
                    for admin in admins:
                        try:
                            if admin.telegram_id:
                                await bot.send_message(
                                    chat_id=admin.telegram_id,
                                    text=admin_message,
                                    parse_mode="HTML",
                                    disable_web_page_preview=True
                                )
                                sent_count += 1
                                logger.info(f"Contact request notification sent to admin {admin.telegram_id}")
                        except Exception as e:
                            logger.error(f"Error sending notification to admin {admin.telegram_id}: {e}")
                            continue
                    
                    logger.info(f"Contact request notification sent to {sent_count} admin(s)")
            finally:
                await db_service.close()
            
        except Exception as e:
            logger.error(f"Error notifying admin about contact request: {e}")

    async def display_content(message, content, user_id: int, content_service: ContentService, total_count: int, current_index: int):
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
            
            # Определяем режим парсинга из настроек контента
            parse_mode = getattr(content, 'parse_mode', 'HTML')
            if not parse_mode or parse_mode not in ['HTML', 'Markdown', 'MarkdownV2']:
                parse_mode = 'HTML'
            
            # Создание клавиатуры
            keyboard = create_content_keyboard(content, user_id, is_favorite=False)
            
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
                        text=text + "\n\n⚠️ <i>Видео недоступно</i>",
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
                        text=text + "\n\n⚠️ <i>Документ недоступен</i>",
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
                        text=text + "\n\n⚠️ <i>Аудио недоступно</i>",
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
                        text=text + "\n\n⚠️ <i>Голосовое сообщение недоступно</i>",
                        reply_markup=keyboard,
                        parse_mode=parse_mode
                    )
            else:
                await message.answer(
                    text=text,
                    reply_markup=keyboard,
                    parse_mode=parse_mode
                )
                
        except Exception as e:
            logger.error(f"Error displaying content: {e}")
            await message.answer("❌ Ошибка отображения контента.")