"""
Сервис работы с базой данных
Оптимизирован для SQLite
"""

import logging
import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession, 
    async_sessionmaker, 
    create_async_engine,
    AsyncEngine
)
from sqlalchemy.pool import StaticPool
from contextlib import asynccontextmanager
from sqlalchemy import text

from .models import Base

logger = logging.getLogger(__name__)

DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///./info_bot.db"


def normalize_database_url(database_url: str) -> str:
    """Нормализовать URL БД и привести PostgreSQL к asyncpg драйверу."""
    url = (database_url or "").strip()
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url[len("postgresql://"):]
    return url


def get_database_url() -> str:
    """Получить URL БД из окружения (DB_URL -> DATABASE_URL -> SQLite)."""
    env_url = os.getenv("DB_URL") or os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL
    normalized = normalize_database_url(env_url)
    if not normalized:
        return DEFAULT_DATABASE_URL
    return normalized


def validate_database_url(database_url: str) -> None:
    """Проверить поддерживаемость схемы подключения."""
    if database_url.startswith("sqlite+aiosqlite://"):
        return
    if database_url.startswith("postgresql+asyncpg://"):
        return
    raise ValueError("Unsupported database URL scheme. Use sqlite+aiosqlite or postgresql+asyncpg.")

class DatabaseService:
    """Сервис для работы с базой данных (оптимизирован для SQLite)"""
    
    def __init__(
        self,
        database_url: str,
        echo: bool = False,
        pool_size: int = 5,
        max_overflow: int = 10,
        pool_timeout: int = 30,
        pool_recycle: int = 3600,
        pool_pre_ping: bool = True
    ):
        resolved_url = normalize_database_url(database_url)
        env_url = get_database_url()
        if not resolved_url:
            resolved_url = env_url
        elif resolved_url == DEFAULT_DATABASE_URL and env_url != resolved_url:
            resolved_url = env_url
        self.database_url = resolved_url
        self.echo = echo
        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.pool_timeout = pool_timeout
        self.pool_recycle = pool_recycle
        self.pool_pre_ping = pool_pre_ping
        
        self.engine: AsyncEngine = None
        self.session_factory: async_sessionmaker[AsyncSession] = None
        
    async def initialize(self) -> None:
        """Инициализация подключения к базе данных"""
        try:
            validate_database_url(self.database_url)
            # Создание директории для базы данных если нужно
            if self.database_url.startswith('sqlite+aiosqlite:///'):
                db_path = self.database_url.replace('sqlite+aiosqlite:///', '')
                db_dir = os.path.dirname(db_path)
                if db_dir and not os.path.exists(db_dir):
                    os.makedirs(db_dir, exist_ok=True)
                    logger.info(f"Created database directory: {db_dir}")
            
            # Настройки движка для SQLite
            engine_kwargs = {
                "echo": self.echo,
                "pool_pre_ping": self.pool_pre_ping,
                "pool_recycle": self.pool_recycle,
            }
            
            # Специальные настройки для SQLite
            if self.database_url.startswith('sqlite+aiosqlite://'):
                engine_kwargs.update({
                    "poolclass": StaticPool,  # Статический пул для SQLite
                    "connect_args": {
                        "check_same_thread": False,  # Для асинхронности
                        "timeout": 30,  # Таймаут блокировки
                    }
                })
            else:
                # Настройки для других БД
                engine_kwargs.update({
                    "pool_size": self.pool_size,
                    "max_overflow": self.max_overflow,
                    "pool_timeout": self.pool_timeout,
                })
            
            # Создание движка
            self.engine = create_async_engine(
                self.database_url,
                **engine_kwargs
            )
            
            # Создание фабрики сессий
            self.session_factory = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=True,
                autocommit=False,
            )
            
            # Создание таблиц
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

                # Быстрая миграция для новых колонок в contents (SQLite)
                if self.database_url.startswith('sqlite+aiosqlite://'):
                    try:
                        res = await conn.exec_driver_sql("PRAGMA table_info(contents)")
                        cols = [row[1] for row in res]
                        if "parse_mode" not in cols:
                            await conn.exec_driver_sql("ALTER TABLE contents ADD COLUMN parse_mode VARCHAR(20)")
                            logger.info("Added column contents.parse_mode")
                        if "disable_web_page_preview" not in cols:
                            await conn.exec_driver_sql("ALTER TABLE contents ADD COLUMN disable_web_page_preview BOOLEAN DEFAULT 0")
                            logger.info("Added column contents.disable_web_page_preview")
                    except Exception as mig_err:
                        logger.warning(f"Auto-migration for contents failed: {mig_err}")
                
            logger.info(f"Database service initialized successfully: {self.database_url}")
            
        except Exception as e:
            logger.error(f"Failed to initialize database service: {e}")
            raise
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Получение сессии базы данных"""
        if not self.session_factory:
            raise RuntimeError("Database service not initialized")
            
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    
    async def close(self) -> None:
        """Закрытие соединения с базой данных"""
        if self.engine:
            await self.engine.dispose()
            logger.info("Database connection closed")
    
    async def health_check(self) -> bool:
        """Проверка здоровья базы данных"""
        try:
            async with self.get_session() as session:
                await session.execute(text("SELECT 1"))
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    def get_database_info(self) -> dict:
        """Получение информации о базе данных"""
        db_type = "SQLite" if self.database_url.startswith('sqlite+aiosqlite://') else "PostgreSQL"
        return {
            "url": self.database_url,
            "type": db_type,
            "pool_size": self.pool_size,
            "max_overflow": self.max_overflow,
            "echo": self.echo
        }