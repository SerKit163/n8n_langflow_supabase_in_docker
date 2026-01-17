"""
Inline клавиатуры
"""

import logging
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Optional, Dict

from ..database.models import Section, Content

logger = logging.getLogger(__name__)


def create_sections_keyboard(sections: List[Section]) -> InlineKeyboardMarkup:
    """Создание клавиатуры разделов"""
    
    builder = InlineKeyboardBuilder()
    
    for section in sections:
        if section.is_active:
            button_text = section.title
            if section.emoji:
                button_text = f"{section.emoji} {button_text}"
            
            builder.button(
                text=button_text,
                callback_data=f"section:{section.id}"
            )
    
    builder.adjust(2)  # По 2 кнопки в ряду
    
    return builder.as_markup()


def create_categories_keyboard(categories: List, parent_category_id: int = None, breadcrumbs: List = None) -> InlineKeyboardMarkup:
    """Создание клавиатуры категорий с хлебными крошками"""
    
    builder = InlineKeyboardBuilder()
    
    for category in categories:
        if category.is_active:
            button_text = category.title
            if category.emoji:
                button_text = f"{category.emoji} {button_text}"
            
            builder.button(
                text=button_text,
                callback_data=f"category:{category.id}"
            )
    
    # Сначала настраиваем расположение категорий
    if len(categories) > 0:
        builder.adjust(2)  # По 2 кнопки в ряду для категорий
    
    # Кнопка "Назад" - зависит от контекста
    if parent_category_id:
        # Если это подкатегории, показываем "Назад к родительской категории"
        builder.button(
            text="⬅️ Назад",
            callback_data=f"category:{parent_category_id}"
        )
    else:
        # Если это корневые категории, показываем "Назад к разделам"
        builder.button(
            text="⬅️ Назад к разделам",
            callback_data="back_to_sections"
        )
    
    # Кнопка "Назад" всегда в отдельной строке
    builder.adjust(1)  # Кнопка "Назад" в отдельной строке
    
    return builder.as_markup()


def create_breadcrumbs_keyboard(breadcrumbs: List, current_level: str = None) -> InlineKeyboardMarkup:
    """Создание клавиатуры с хлебными крошками"""
    
    builder = InlineKeyboardBuilder()
    
    # Добавляем хлебные крошки
    for i, crumb in enumerate(breadcrumbs):
        if i == len(breadcrumbs) - 1:
            # Последний элемент - текущий уровень
            builder.button(
                text=f"📍 {crumb['title']}",
                callback_data="noop"
            )
        else:
            # Предыдущие уровни - кликабельные
            builder.button(
                text=f"⬅️ {crumb['title']}",
                callback_data=crumb['callback_data']
            )
    
    builder.adjust(1)  # По 1 кнопке в ряду для хлебных крошек
    
    return builder.as_markup()


async def build_breadcrumbs(section_id: int, category_id: int = None, section_service=None, category_service=None) -> List[Dict]:
    """Построение хлебных крошек для навигации"""
    breadcrumbs = []
    
    try:
        # Добавляем раздел
        if section_service:
            section = await section_service.get_section_by_id(section_id)
            if section:
                breadcrumbs.append({
                    'title': section.title,
                    'callback_data': 'back_to_sections',
                    'type': 'section'
                })
        
        # Добавляем категории (если есть)
        if category_id and category_service:
            # Получаем полный путь категорий
            current_category_id = category_id
            category_path = []
            
            while current_category_id:
                category = await category_service.get_category_by_id(current_category_id)
                if category:
                    category_path.insert(0, category)
                    current_category_id = category.parent_id
                else:
                    break
            
            # Добавляем категории в хлебные крошки (кроме последней - текущей)
            for i, category in enumerate(category_path[:-1]):
                breadcrumbs.append({
                    'title': category.title,
                    'callback_data': f"category:{category.id}",
                    'type': 'category'
                })
    
    except Exception as e:
        logger.error(f"Error building breadcrumbs: {e}")
    
    return breadcrumbs


def create_content_keyboard(
    content: Content,
    user_id: int,
    is_favorite: bool = False,
    parent_category_id: int = None,
    breadcrumbs: List = None,
    context: str = None
) -> InlineKeyboardMarkup:
    """Создание клавиатуры для контента с хлебными крошками"""
    
    builder = InlineKeyboardBuilder()
    
    # Кнопка избранного - показываем только если включена
    if getattr(content, 'show_favorites_button', True):
        favorite_text = "❤️ Избранное" if is_favorite else "🤍 Избранное"
        
        # Формируем callback данные с контекстом
        if context:
            callback_data = f"favorite:{content.id}:{context}"
        else:
            callback_data = f"favorite:{content.id}"
        
        builder.button(
            text=favorite_text,
            callback_data=callback_data
        )
    
    # Кнопка URL (если есть)
    if content.button_url:
        builder.button(
            text=content.button_text or "🔗 Перейти",
            url=content.button_url
        )
    
    # Кнопка callback (если есть)
    if content.button_callback:
        # Подстановка content_id если требуется
        callback_data = content.button_callback
        if '{content_id}' in callback_data:
            callback_data = callback_data.replace('{content_id}', str(content.id))
        elif callback_data.endswith(':'):
            callback_data = callback_data + str(content.id)
        elif not callback_data.split(':')[-1].isdigit():
            # Если последний элемент не число, добавляем content_id
            callback_data = f"{callback_data}:{content.id}"
        
        builder.button(
            text=content.button_text or "📞 Связаться",
            callback_data=callback_data
        )
    
    # Кнопка "Заказать" (если включена)
    if getattr(content, 'show_order_button', False):
        order_text = getattr(content, 'order_button_text', None) or "Заказать"
        builder.button(
            text=order_text,
            callback_data=f"order:{content.id}"
        )
    
    # Кнопка "Связаться" (если включена)
    if getattr(content, 'show_contact_button', False):
        contact_text = getattr(content, 'contact_button_text', None) or "📞 Связаться"
        contact_type = getattr(content, 'contact_type', None)
        
        if contact_type == 'request':
            # Кнопка для заявки
            builder.button(
                text=contact_text,
                callback_data=f"contact_request:{content.id}"
            )
        elif contact_type == 'info':
            # Кнопка для информации
            builder.button(
                text=contact_text,
                callback_data=f"contact_info:{content.id}"
            )
        else:
            # Обычная кнопка связи
            builder.button(
                text=contact_text,
                callback_data=f"contact:{content.id}"
            )
    
    # Кнопка "Назад" убрана по запросу пользователя
    
    builder.adjust(1)  # По 1 кнопке в ряду
    
    return builder.as_markup()


def create_pagination_keyboard(
    current_page: int,
    total_pages: int,
    prefix: str
) -> InlineKeyboardMarkup:
    """Создание клавиатуры пагинации"""
    
    builder = InlineKeyboardBuilder()
    
    # Кнопки навигации
    if current_page > 1:
        builder.button(
            text="⬅️",
            callback_data=f"{prefix}:page:{current_page - 1}"
        )
    
    builder.button(
        text=f"{current_page}/{total_pages}",
        callback_data="noop"
    )
    
    if current_page < total_pages:
        builder.button(
            text="➡️",
            callback_data=f"{prefix}:page:{current_page + 1}"
        )
    
    builder.adjust(3)
    
    return builder.as_markup()


def create_admin_content_keyboard(content_id: int) -> InlineKeyboardMarkup:
    """Создание админской клавиатуры для контента"""
    
    builder = InlineKeyboardBuilder()
    
    builder.button(
        text="✏️ Редактировать",
        callback_data=f"admin_edit_content:{content_id}"
    )
    
    builder.button(
        text="🗑️ Удалить",
        callback_data=f"admin_delete_content:{content_id}"
    )
    
    builder.button(
        text="📊 Статистика",
        callback_data=f"admin_content_stats:{content_id}"
    )
    
    builder.adjust(1)
    
    return builder.as_markup()
