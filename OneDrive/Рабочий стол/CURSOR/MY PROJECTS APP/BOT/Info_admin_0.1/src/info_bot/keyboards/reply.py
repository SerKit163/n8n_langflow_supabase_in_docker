"""
Reply клавиатуры
"""

import ipaddress
import socket
from typing import List, Optional
from urllib.parse import urlparse

from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo

from ..database.models import Section
from ..core.config import InfoBotConfig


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


async def create_main_menu_keyboard(
    sections: List[Section], 
    user_id: int, 
    config: InfoBotConfig
) -> ReplyKeyboardMarkup:
    """Создание главного меню с разделами из БД"""
    
    builder = ReplyKeyboardBuilder()
    
    # Добавляем кнопки разделов из БД
    for section in sections:
        if section.is_active:
            button_text = section.title
            emoji = section.button_emoji or section.emoji
            if emoji:
                button_text = f"{emoji} {button_text}"
            builder.button(text=button_text)
    
    # Добавляем служебные кнопки
    builder.button(text="❤️ Избранное")
    
    # Проверяем, является ли пользователь админом
    if user_id in config.get_all_admin_ids():
        mini_app_url = (config.mini_app.url or "").strip()
        is_public_https = mini_app_url.startswith("https://")
        is_local = _is_loopback_url(mini_app_url)
        if mini_app_url and is_public_https and not is_local:
            builder.add(
                KeyboardButton(
                    text="⚙️ Админ панель",
                    web_app=WebAppInfo(url=mini_app_url)
                )
            )
        else:
            builder.button(text="⚙️ Админ панель")
    
    # Настройка расположения кнопок
    builder.adjust(2)  # По 2 кнопки в ряду
    
    return builder.as_markup(
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Выберите раздел или используйте команды"
    )


async def create_admin_menu_keyboard() -> ReplyKeyboardMarkup:
    """Создание админского меню"""
    
    builder = ReplyKeyboardBuilder()
    
    builder.button(text="📊 Статистика")
    builder.button(text="📝 Управление контентом")
    builder.button(text="👥 Пользователи")
    builder.button(text="⚙️ Настройки")
    builder.button(text="📋 Главное меню")
    
    builder.adjust(2)
    
    return builder.as_markup(
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Выберите действие"
    )


async def create_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Создание клавиатуры с кнопкой отмены"""
    
    builder = ReplyKeyboardBuilder()
    builder.button(text="🚫 Отмена")
    
    return builder.as_markup(
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Введите данные или нажмите Отмена"
    )
