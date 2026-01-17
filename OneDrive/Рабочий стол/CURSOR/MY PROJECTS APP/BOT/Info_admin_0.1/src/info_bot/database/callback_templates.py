"""
Модели для callback-шаблонов и аналитики
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import Optional
from .models import Base


class CallbackTemplate(Base):
    """Шаблоны callback кнопок"""
    __tablename__ = 'callback_templates'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))  # Название шаблона
    description: Mapped[Optional[str]] = mapped_column(Text)  # Описание
    callback_pattern: Mapped[str] = mapped_column(String(100))  # Паттерн callback_data
    button_text: Mapped[str] = mapped_column(String(100))  # Текст кнопки по умолчанию
    icon: Mapped[Optional[str]] = mapped_column(String(10))  # Эмодзи
    category: Mapped[str] = mapped_column(String(50))  # Категория шаблона
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    requires_params: Mapped[bool] = mapped_column(Boolean, default=False)  # Требует параметров
    param_description: Mapped[Optional[str]] = mapped_column(String(200))  # Описание параметров
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ContentReaction(Base):
    """Реакции пользователей на контент"""
    __tablename__ = 'content_reactions'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.telegram_id'))
    content_id: Mapped[int] = mapped_column(Integer, ForeignKey('contents.id'))
    reaction_type: Mapped[str] = mapped_column(String(20))  # like, useful, love, etc
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CategorySubscription(Base):
    """Подписки на категории"""
    __tablename__ = 'category_subscriptions'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.telegram_id'))
    category_id: Mapped[int] = mapped_column(Integer, ForeignKey('categories.id'))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_on_new_post: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ContentReminder(Base):
    """Напоминания о контенте"""
    __tablename__ = 'content_reminders'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.telegram_id'))
    content_id: Mapped[int] = mapped_column(Integer, ForeignKey('contents.id'))
    remind_at: Mapped[datetime] = mapped_column(DateTime)
    is_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    message_text: Mapped[Optional[str]] = mapped_column(Text)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class BonusCode(Base):
    """Промокоды и бонусы"""
    __tablename__ = 'bonus_codes'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    bonus_type: Mapped[str] = mapped_column(String(50))  # discount, points, premium, etc
    bonus_value: Mapped[Optional[float]] = mapped_column(Float)  # Значение бонуса
    max_uses: Mapped[Optional[int]] = mapped_column(Integer)  # Максимум использований
    current_uses: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class BonusCodeUsage(Base):
    """История использования бонусов"""
    __tablename__ = 'bonus_code_usage'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.telegram_id'))
    bonus_code_id: Mapped[int] = mapped_column(Integer, ForeignKey('bonus_codes.id'))
    used_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CallbackAnalytics(Base):
    """Аналитика callback действий"""
    __tablename__ = 'callback_analytics'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.telegram_id'))
    content_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey('contents.id'))
    callback_type: Mapped[str] = mapped_column(String(50))  # Тип callback
    callback_data: Mapped[str] = mapped_column(String(200))  # Полный callback_data
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

