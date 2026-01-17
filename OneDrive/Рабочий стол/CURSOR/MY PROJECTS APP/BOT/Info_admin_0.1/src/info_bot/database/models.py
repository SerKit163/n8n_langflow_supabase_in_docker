"""
Модели данных для инфо-бота
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    BigInteger, String, Text, Boolean, Integer, 
    DateTime, ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase


class Base(AsyncAttrs, DeclarativeBase):
    """Базовый класс для всех моделей"""
    pass


class CustomTag(Base):
    """Модель пользовательского тега для контактной информации"""
    __tablename__ = 'custom_tags'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tag_name: Mapped[str] = mapped_column(String(100), unique=True, index=True)  # Название тега (например: "phone", "telegram")
    tag_value: Mapped[str] = mapped_column(Text)  # Значение тега (например: "89053000347")
    display_name: Mapped[str] = mapped_column(String(255))  # Отображаемое название (например: "Телефон")
    description: Mapped[Optional[str]] = mapped_column(Text)  # Описание тега
    parse_mode: Mapped[Optional[str]] = mapped_column(String(20), default='HTML')  # HTML, Markdown, MarkdownV2
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # Активен ли тег
    order_index: Mapped[int] = mapped_column(Integer, default=0)  # Порядок отображения
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<CustomTag(tag_name='{self.tag_name}', display_name='{self.display_name}')>"


class User(Base):
    """Модель пользователя"""
    __tablename__ = 'users'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[Optional[str]] = mapped_column(String(100))
    is_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    language_code: Mapped[Optional[str]] = mapped_column(String(10))
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Дополнительная информация из Telegram
    can_join_groups: Mapped[Optional[bool]] = mapped_column(Boolean)
    can_read_all_group_messages: Mapped[Optional[bool]] = mapped_column(Boolean)
    supports_inline_queries: Mapped[Optional[bool]] = mapped_column(Boolean)
    can_connect_to_business: Mapped[Optional[bool]] = mapped_column(Boolean)
    added_to_attachment_menu: Mapped[Optional[bool]] = mapped_column(Boolean)
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_activity: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Связи
    favorites: Mapped[List["Favorite"]] = relationship("Favorite", back_populates="user", cascade="all, delete-orphan")
    analytics: Mapped[List["UserAnalytics"]] = relationship("UserAnalytics", back_populates="user", cascade="all, delete-orphan")
    
    # Индексы
    __table_args__ = (
        Index('idx_user_telegram_id', 'telegram_id'),
        Index('idx_user_created_at', 'created_at'),
    )


class Admin(Base):
    """Модель администратора"""
    __tablename__ = 'admins'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    first_name: Mapped[Optional[str]] = mapped_column(String(100))
    last_name: Mapped[Optional[str]] = mapped_column(String(100))
    is_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    language_code: Mapped[Optional[str]] = mapped_column(String(10))
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    role: Mapped[str] = mapped_column(String(50), default='admin')  # super_admin, admin, editor
    is_super_admin: Mapped[bool] = mapped_column(Boolean, default=False)  # Флаг владельца (первый администратор)
    permissions: Mapped[Optional[str]] = mapped_column(Text)  # JSON с правами доступа
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Хэш пароля для входа через Telegram ID
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime)


class Section(Base):
    """Модель раздела контента"""
    __tablename__ = 'sections'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    emoji: Mapped[Optional[str]] = mapped_column(String(10))
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Настройки отображения
    show_in_menu: Mapped[bool] = mapped_column(Boolean, default=True)
    button_text: Mapped[Optional[str]] = mapped_column(String(50))
    button_emoji: Mapped[Optional[str]] = mapped_column(String(10))
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    categories: Mapped[List["Category"]] = relationship("Category", back_populates="section", cascade="all, delete-orphan")
    contents: Mapped[List["Content"]] = relationship("Content", back_populates="section", cascade="all, delete-orphan")
    
    # Индексы
    __table_args__ = (
        Index('idx_section_order', 'order_index'),
        Index('idx_section_active', 'is_active'),
    )


class Category(Base):
    """Модель категории в разделе"""
    __tablename__ = 'categories'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    section_id: Mapped[Optional[int]] = mapped_column(ForeignKey('sections.id'), index=True, nullable=True)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey('categories.id'), index=True)
    
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    emoji: Mapped[Optional[str]] = mapped_column(String(10))
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_orphaned: Mapped[bool] = mapped_column(Boolean, default=False)  # Флаг "без структуры" (раздел/родительская категория удалены)
    
    # Настройки отображения
    show_in_menu: Mapped[bool] = mapped_column(Boolean, default=True)
    button_text: Mapped[Optional[str]] = mapped_column(String(50))
    button_emoji: Mapped[Optional[str]] = mapped_column(String(10))
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    section: Mapped["Section"] = relationship("Section", back_populates="categories")
    parent: Mapped[Optional["Category"]] = relationship("Category", remote_side=[id], back_populates="children")
    children: Mapped[List["Category"]] = relationship("Category", back_populates="parent", cascade="all, delete-orphan")
    contents: Mapped[List["Content"]] = relationship("Content", back_populates="category", cascade="all, delete-orphan")
    
    # Индексы
    __table_args__ = (
        Index('idx_category_section', 'section_id'),
        Index('idx_category_parent', 'parent_id'),
        Index('idx_category_order', 'order_index'),
        Index('idx_category_active', 'is_active'),
    )


class Content(Base):
    """Модель контента (постов)"""
    __tablename__ = 'contents'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    section_id: Mapped[Optional[int]] = mapped_column(ForeignKey('sections.id'), index=True, nullable=True)
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey('categories.id'), index=True)
    
    # Основной контент
    title: Mapped[str] = mapped_column(String(255))
    text: Mapped[Optional[str]] = mapped_column(Text)
    
    # Медиа файлы
    photo_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    video_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    document_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    audio_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    voice_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    video_note_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    
    # Кнопки
    button_text: Mapped[Optional[str]] = mapped_column(String(100))
    button_url: Mapped[Optional[str]] = mapped_column(String(500))
    button_callback: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Настройки
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_orphaned: Mapped[bool] = mapped_column(Boolean, default=False)  # Флаг "без структуры" (раздел/категория удалены)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    show_favorites_button: Mapped[bool] = mapped_column(Boolean, default=True)
    is_media_only: Mapped[bool] = mapped_column(Boolean, default=False)  # Флаг для контента "только медиа"
    
    # Кнопка заказа
    show_order_button: Mapped[bool] = mapped_column(Boolean, default=False)
    order_button_text: Mapped[Optional[str]] = mapped_column(String(100))
    order_type: Mapped[Optional[str]] = mapped_column(String(20))  # 'request' или 'contact' (Оставить заявку / Связаться с нами)
    order_confirmation_message: Mapped[Optional[str]] = mapped_column(Text)  # Кастомное сообщение подтверждения
    order_thank_you_message: Mapped[Optional[str]] = mapped_column(Text)  # Сообщение после подтверждения (после кнопки ДА)
    
    # Кнопка связи
    show_contact_button: Mapped[bool] = mapped_column(Boolean, default=False)
    contact_button_text: Mapped[Optional[str]] = mapped_column(String(100))
    contact_type: Mapped[Optional[str]] = mapped_column(String(20))  # 'info' или 'request'
    contact_info: Mapped[Optional[str]] = mapped_column(Text)
    contact_request_name: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_phone: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_message: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_email: Mapped[bool] = mapped_column(Boolean, default=False)  # Новое поле: email
    contact_request_address: Mapped[bool] = mapped_column(Boolean, default=False)  # Новое поле: адрес

    # Форматирование и предпросмотр
    parse_mode: Mapped[Optional[str]] = mapped_column(String(20))  # HTML, Markdown, MarkdownV2
    disable_web_page_preview: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    section: Mapped["Section"] = relationship("Section", back_populates="contents")
    category: Mapped[Optional["Category"]] = relationship("Category", back_populates="contents")
    favorites: Mapped[List["Favorite"]] = relationship("Favorite", back_populates="content", cascade="all, delete-orphan")
    analytics: Mapped[List["ContentAnalytics"]] = relationship("ContentAnalytics", back_populates="content", cascade="all, delete-orphan")
    
    # Индексы
    __table_args__ = (
        Index('idx_content_section', 'section_id'),
        Index('idx_content_category', 'category_id'),
        Index('idx_content_order', 'order_index'),
        Index('idx_content_active', 'is_active'),
    )


class Favorite(Base):
    """Модель избранного"""
    __tablename__ = 'favorites'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    content_id: Mapped[int] = mapped_column(ForeignKey('contents.id'), index=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Связи
    user: Mapped["User"] = relationship("User", back_populates="favorites")
    content: Mapped["Content"] = relationship("Content", back_populates="favorites")
    
    # Уникальность
    __table_args__ = (
        UniqueConstraint('user_id', 'content_id', name='uq_user_content_favorite'),
        Index('idx_favorite_user', 'user_id'),
        Index('idx_favorite_content', 'content_id'),
    )


class UserAnalytics(Base):
    """Аналитика пользователей"""
    __tablename__ = 'user_analytics'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    
    # Метрики
    total_messages: Mapped[int] = mapped_column(Integer, default=0)
    total_sections_viewed: Mapped[int] = mapped_column(Integer, default=0)
    total_content_viewed: Mapped[int] = mapped_column(Integer, default=0)
    total_favorites: Mapped[int] = mapped_column(Integer, default=0)
    
    # Временные метрики
    first_activity: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_activity: Mapped[Optional[datetime]] = mapped_column(DateTime)
    session_duration: Mapped[int] = mapped_column(Integer, default=0)  # в секундах
    
    # Метаданные
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Связи
    user: Mapped["User"] = relationship("User", back_populates="analytics")
    
    # Индексы
    __table_args__ = (
        Index('idx_analytics_user_date', 'user_id', 'date'),
    )


class ContentAnalytics(Base):
    """Аналитика контента"""
    __tablename__ = 'content_analytics'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    content_id: Mapped[int] = mapped_column(ForeignKey('contents.id'), index=True)
    
    # Метрики
    views_count: Mapped[int] = mapped_column(Integer, default=0)
    favorites_count: Mapped[int] = mapped_column(Integer, default=0)
    clicks_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Метаданные
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Связи
    content: Mapped["Content"] = relationship("Content", back_populates="analytics")
    
    # Индексы
    __table_args__ = (
        Index('idx_content_analytics_date', 'content_id', 'date'),
    )


class PendingFileId(Base):
    """Модель ожидающих File ID для голосовых и видеосообщений"""
    __tablename__ = 'pending_file_ids'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Пользователь, который запросил File ID
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True)
    
    # Тип медиафайла (voice, video_note, photo, video, document, audio)
    media_type: Mapped[str] = mapped_column(String(20))
    
    # Уникальный идентификатор сессии для изоляции данных
    session_id: Mapped[Optional[str]] = mapped_column(String(100), index=True)
    
    # Статус ожидания
    is_pending: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Полученный File ID (если есть)
    file_id: Mapped[Optional[str]] = mapped_column(String(255))
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    request_timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    
    # Индексы
    __table_args__ = (
        Index('idx_pending_user_type', 'telegram_id', 'media_type'),
        Index('idx_pending_status', 'is_pending'),
        Index('idx_pending_session', 'session_id'),
        Index('idx_pending_timestamp', 'request_timestamp'),
    )

class WelcomeMessage(Base):
    """Модель приветственного сообщения"""
    __tablename__ = 'welcome_messages'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Основной контент
    title: Mapped[str] = mapped_column(String(255))
    text: Mapped[Optional[str]] = mapped_column(Text)
    
    # Медиа файлы
    photo_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    photo_order: Mapped[int] = mapped_column(Integer, default=1)
    video_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    video_order: Mapped[int] = mapped_column(Integer, default=2)
    document_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    document_order: Mapped[int] = mapped_column(Integer, default=3)
    audio_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    audio_order: Mapped[int] = mapped_column(Integer, default=4)
    voice_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    voice_order: Mapped[int] = mapped_column(Integer, default=5)
    video_note_file_id: Mapped[Optional[str]] = mapped_column(String(255))
    video_note_order: Mapped[int] = mapped_column(Integer, default=6)
    
    # Настройки отображения
    parse_mode: Mapped[Optional[str]] = mapped_column(String(20))  # HTML, Markdown, MarkdownV2
    disable_web_page_preview: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Кнопки
    button_text: Mapped[Optional[str]] = mapped_column(String(100))
    button_url: Mapped[Optional[str]] = mapped_column(String(500))
    button_callback: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Кнопка контакта
    show_contact_button: Mapped[bool] = mapped_column(Boolean, default=False)
    contact_button_text: Mapped[Optional[str]] = mapped_column(String(100))
    contact_type: Mapped[Optional[str]] = mapped_column(String(20))  # 'info' или 'request'
    contact_info: Mapped[Optional[str]] = mapped_column(Text)
    contact_request_name: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_phone: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_message: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Настройки
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)  # Только одно может быть активным
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Индексы
    __table_args__ = (
        Index('idx_welcome_active', 'is_active'),
        Index('idx_welcome_order', 'order_index'),
    )


class BotSettings(Base):
    """Настройки бота"""
    __tablename__ = 'bot_settings'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    value: Mapped[str] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Индексы
    __table_args__ = (
        Index('idx_settings_key', 'key'),
    )


class SchemaMigration(Base):
    """Модель для отслеживания примененных миграций БД"""
    __tablename__ = 'schema_migrations'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    version: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    applied_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    applied_by: Mapped[Optional[str]] = mapped_column(String(100))  # telegram_id админа
    
    # Индексы
    __table_args__ = (
        Index('idx_migration_version', 'version'),
        Index('idx_migration_applied_at', 'applied_at'),
    )


class Campaign(Base):
    """Модель рассылки/кампании"""
    __tablename__ = 'campaigns'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Основная информация
    title: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    target_type: Mapped[str] = mapped_column(String(50), default='favorites')  # all, active, new, favorites
    parse_mode: Mapped[Optional[str]] = mapped_column(String(20), default='HTML')  # HTML, Markdown, MarkdownV2
    
    # Статус и статистика
    status: Mapped[str] = mapped_column(String(50), default='draft')  # draft, scheduled, sent, cancelled
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    total_users: Mapped[int] = mapped_column(Integer, default=0)
    
    # Планирование
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Настройки
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger)  # telegram_id администратора
    
    # Индексы
    __table_args__ = (
        Index('idx_campaign_status', 'status'),
        Index('idx_campaign_created_at', 'created_at'),
        Index('idx_campaign_target_type', 'target_type'),
    )


class BotInstance(Base):
    """Модель экземпляра бота (для управления несколькими ботами)"""
    __tablename__ = 'bot_instances'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    bot_token: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    bot_name: Mapped[str] = mapped_column(String(100))  # Название бота (для отображения)
    bot_username: Mapped[Optional[str]] = mapped_column(String(100))  # Username из Telegram API
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)  # Только один может быть активным
    
    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Индексы
    __table_args__ = (
        Index('idx_bot_instances_is_active', 'is_active'),
        Index('idx_bot_instances_token', 'bot_token'),
    )


class NotificationPreferences(Base):
    """Модель настроек уведомлений для админов и редакторов"""
    __tablename__ = 'notification_preferences'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True)  # ID админа/редактора
    receive_in_bot: Mapped[bool] = mapped_column(Boolean, default=True)  # Получать в бот
    receive_in_channel: Mapped[bool] = mapped_column(Boolean, default=False)  # Получать в канал
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Индексы
    __table_args__ = (
        Index('idx_notification_telegram_id', 'telegram_id'),
    )
