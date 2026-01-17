"""
API для веб-панели админки
"""

import logging
import os
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from aiogram import Bot
from aiogram.types import BufferedInputFile

from ..api.database_api import DatabaseAPI
from ..database.database import get_database_url
from ..database.models import Category
from ..services.access_control_web import WebAccessControlService
from ..services.password_service import hash_password, validate_password_strength

logger = logging.getLogger(__name__)

# Схемы данных
class SectionCreate(BaseModel):
    title: str
    description: Optional[str] = None
    emoji: Optional[str] = None
    button_text: Optional[str] = None
    button_emoji: Optional[str] = None
    order_index: Optional[int] = None
    is_active: bool = True

class SectionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    emoji: Optional[str] = None
    button_text: Optional[str] = None
    button_emoji: Optional[str] = None
    is_active: Optional[bool] = None
    show_in_menu: Optional[bool] = None
    order_index: Optional[int] = None

class SectionReorder(BaseModel):
    sections: List[Dict[str, int]]  # [{"id": 1, "order_index": 1}, ...]

class CategoryCreate(BaseModel):
    section_id: int
    parent_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    emoji: Optional[str] = None
    button_text: Optional[str] = None
    button_emoji: Optional[str] = None
    order_index: Optional[int] = None
    is_active: bool = True

class CategoryUpdate(BaseModel):
    section_id: Optional[int] = None
    parent_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    emoji: Optional[str] = None
    button_text: Optional[str] = None
    button_emoji: Optional[str] = None
    is_active: Optional[bool] = None
    show_in_menu: Optional[bool] = None
    order_index: Optional[int] = None

class PostCreate(BaseModel):
    section_id: int
    category_id: Optional[int] = None
    title: str
    text: Optional[str] = None
    photo_file_id: Optional[str] = None
    video_file_id: Optional[str] = None
    document_file_id: Optional[str] = None
    audio_file_id: Optional[str] = None
    voice_file_id: Optional[str] = None
    video_note_file_id: Optional[str] = None
    button_text: Optional[str] = None
    button_url: Optional[str] = None
    button_callback: Optional[str] = None
    order_index: Optional[int] = None
    is_active: bool = True
    show_favorites_button: bool = True
    show_contact_button: bool = False
    contact_button_text: Optional[str] = None
    contact_type: Optional[str] = None
    contact_info: Optional[str] = None
    parse_mode: Optional[str] = "HTML"
    contact_request_name: bool = True
    contact_request_phone: bool = True
    contact_request_message: bool = True
    is_media_only: bool = False
    show_order_button: bool = False
    order_button_text: Optional[str] = None
    order_type: Optional[str] = None
    order_confirmation_message: Optional[str] = None
    order_thank_you_message: Optional[str] = None

class PostUpdate(BaseModel):
    section_id: Optional[int] = None
    category_id: Optional[int] = None
    title: Optional[str] = None
    text: Optional[str] = None
    photo_file_id: Optional[str] = None
    video_file_id: Optional[str] = None
    document_file_id: Optional[str] = None
    audio_file_id: Optional[str] = None
    voice_file_id: Optional[str] = None
    video_note_file_id: Optional[str] = None
    button_text: Optional[str] = None
    button_url: Optional[str] = None
    button_callback: Optional[str] = None
    is_active: Optional[bool] = None
    show_favorites_button: Optional[bool] = None
    show_contact_button: Optional[bool] = None
    contact_button_text: Optional[str] = None
    contact_type: Optional[str] = None
    contact_info: Optional[str] = None
    contact_request_name: Optional[bool] = None
    contact_request_phone: Optional[bool] = None
    contact_request_message: Optional[bool] = None
    order_index: Optional[int] = None
    parse_mode: Optional[str] = None
    show_order_button: Optional[bool] = None
    order_button_text: Optional[str] = None
    order_type: Optional[str] = None
    order_confirmation_message: Optional[str] = None
    order_thank_you_message: Optional[str] = None

class WelcomeMessageCreate(BaseModel):
    title: str
    text: Optional[str] = None
    photo_file_id: Optional[str] = None
    photo_order: int = 1
    video_file_id: Optional[str] = None
    video_order: int = 2
    document_file_id: Optional[str] = None
    document_order: int = 3
    audio_file_id: Optional[str] = None
    audio_order: int = 4
    voice_file_id: Optional[str] = None
    voice_order: int = 5
    video_note_file_id: Optional[str] = None
    video_note_order: int = 6
    parse_mode: Optional[str] = None
    disable_web_page_preview: bool = False
    button_text: Optional[str] = None
    button_url: Optional[str] = None
    button_callback: Optional[str] = None
    show_contact_button: bool = False
    contact_button_text: Optional[str] = None
    contact_type: Optional[str] = None
    contact_info: Optional[str] = None
    contact_request_name: bool = True
    contact_request_phone: bool = True
    contact_request_message: bool = True
    is_active: bool = False
    order_index: Optional[int] = 0

class WelcomeMessageUpdate(BaseModel):
    title: Optional[str] = None
    text: Optional[str] = None
    photo_file_id: Optional[str] = None
    photo_order: Optional[int] = None
    video_file_id: Optional[str] = None
    video_order: Optional[int] = None
    document_file_id: Optional[str] = None
    document_order: Optional[int] = None
    audio_file_id: Optional[str] = None
    audio_order: Optional[int] = None
    voice_file_id: Optional[str] = None
    voice_order: Optional[int] = None
    video_note_file_id: Optional[str] = None
    video_note_order: Optional[int] = None
    parse_mode: Optional[str] = None
    disable_web_page_preview: Optional[bool] = None
    button_text: Optional[str] = None
    button_url: Optional[str] = None
    button_callback: Optional[str] = None
    show_contact_button: Optional[bool] = None
    contact_button_text: Optional[str] = None
    contact_type: Optional[str] = None
    contact_info: Optional[str] = None
    contact_request_name: Optional[bool] = None
    contact_request_phone: Optional[bool] = None
    contact_request_message: Optional[bool] = None
    is_active: Optional[bool] = None
    order_index: Optional[int] = None

class ContactSettings(BaseModel):
    contact_button_text: Optional[str] = "Связаться с нами"
    contact_type: Optional[str] = "info"
    contact_info: Optional[str] = None
    contact_parse_mode: Optional[str] = "HTML"
    contact_request_name: bool = True
    contact_request_phone: bool = True
    contact_request_message: bool = True

class CustomTagCreate(BaseModel):
    tag_name: str
    tag_value: str
    display_name: str
    description: Optional[str] = None
    parse_mode: Optional[str] = "HTML"
    is_active: bool = True
    order_index: int = 0

class CustomTagUpdate(BaseModel):
    tag_name: Optional[str] = None
    tag_value: Optional[str] = None
    display_name: Optional[str] = None
    description: Optional[str] = None
    parse_mode: Optional[str] = None
    is_active: Optional[bool] = None
    order_index: Optional[int] = None

class UserStatusUpdate(BaseModel):
    is_active: bool

class AdminCreate(BaseModel):
    telegram_id: int
    username: Optional[str] = ""
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""
    is_bot: Optional[bool] = False
    language_code: Optional[str] = ""
    is_premium: Optional[bool] = False
    is_active: Optional[bool] = True
    role: Optional[str] = "admin"

class BotInstanceCreate(BaseModel):
    """Модель для создания нового бота"""
    bot_token: str
    bot_name: str
    bot_username: Optional[str] = None

class BotInstanceUpdate(BaseModel):
    """Модель для обновления бота"""
    bot_name: Optional[str] = None
    bot_username: Optional[str] = None

class WebAPI:
    """API для веб-панели"""
    
    def __init__(
        self,
        database_url: str = "",
        ui_mode: str | None = None,
    ):
        resolved_url = database_url or get_database_url()
        self.database_url = resolved_url
        self.db_api = DatabaseAPI(resolved_url)
        self.access_service: Optional[WebAccessControlService] = None
        # Режим UI: auto (по умолчанию), react, legacy
        self.ui_mode = (ui_mode or os.getenv("ADMIN_UI_MODE", "auto")).lower()
        
        # Инициализация бота для загрузки медиафайлов
        self.bot_token = None
        self.bot = None
        # Бот будет инициализирован при первом использовании
        
        # Режим разработки (будет загружен при инициализации)
        self.development_mode = False
        
        # Создание FastAPI приложения
        self.app = FastAPI(
            title="Info Bot Web Admin API",
            description="API для веб-панели админки инфо-бота",
            version="0.1.0"
        )
        
        # Настройка JSON для правильной обработки Unicode
        import json
        from fastapi.responses import JSONResponse
        
        # Переопределяем стандартный JSON encoder для правильной обработки Unicode
        class UnicodeJSONResponse(JSONResponse):
            def render(self, content) -> bytes:
                return json.dumps(
                    content,
                    ensure_ascii=False,
                    allow_nan=False,
                    indent=None,
                    separators=(",", ":"),
                ).encode("utf-8")
        
        self.app.default_response_class = UnicodeJSONResponse
        
        # Настройка CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Middleware для управления кэшем статических файлов и детального логирования
        @self.app.middleware("http")
        async def add_cache_control_headers(request: Request, call_next):
            # Детальное логирование в режиме разработки
            if self.development_mode:
                logger.debug(f"🔍 {request.method} {request.url.path} | Headers: {dict(request.headers)}")
            
            response = await call_next(request)
            
            # В режиме разработки отключаем кэш полностью
            if self.development_mode:
                response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
                response.headers["Pragma"] = "no-cache"
                response.headers["Expires"] = "0"
                logger.debug(f"✅ {request.method} {request.url.path} | Status: {response.status_code}")
            else:
                # Для статических файлов (CSS, JS) - минимальный кэш с обязательной проверкой
                if request.url.path.startswith(('/css/', '/js/')):
                    response.headers["Cache-Control"] = "no-cache, must-revalidate, max-age=0"
                    response.headers["Pragma"] = "no-cache"
                    response.headers["Expires"] = "0"
            
            return response
        
        # Настройка статических файлов
        self._setup_static_files()
        
        # Глобальный обработчик ошибок с детальной информацией в режиме разработки
        @self.app.exception_handler(Exception)
        async def global_exception_handler(request: Request, exc: Exception):
            """Глобальный обработчик исключений с детальной информацией в режиме разработки"""
            import traceback
            error_detail = {
                "error": str(exc),
                "type": type(exc).__name__,
                "path": str(request.url.path),
                "method": request.method
            }
            
            if self.development_mode:
                error_detail["traceback"] = traceback.format_exc()
                error_detail["request_headers"] = dict(request.headers)
                error_detail["query_params"] = dict(request.query_params)
                logger.error(f"❌ Ошибка в режиме разработки: {error_detail}")
            
            return JSONResponse(
                status_code=500,
                content=error_detail
            )
        
        # Настройка маршрутов
        self._setup_routes()
    
    async def _get_bot_token(self):
        """Получение токена бота из базы данных"""
        try:
            from sqlalchemy import text
            async with self.db_api.db_service.get_session() as session:
                result = await session.execute(text("SELECT value FROM bot_settings WHERE key = 'bot_token'"))
                token_row = result.fetchone()
                if token_row:
                    return token_row[0]
            return None
        except Exception as e:
            logger.error(f"Error getting bot token from database: {e}")
            return None
    
    async def _ensure_bot_initialized(self):
        """Инициализация бота при необходимости"""
        if not self.bot:
            self.bot_token = await self._get_bot_token()
            if self.bot_token:
                self.bot = Bot(token=self.bot_token)
                logger.info("Bot initialized for media upload")
            else:
                logger.warning("Bot token not found in database")

    async def _get_fallback_admin_id(self) -> Optional[int]:
        """Получение ID суперадмина/админа из БД для технических операций"""
        try:
            admins = await self.db_api.get_admins(include_inactive=False)
            if not admins:
                return None
            for admin in admins:
                if admin.get("role") == "super_admin" or admin.get("is_super_admin"):
                    return admin.get("telegram_id")
            return admins[0].get("telegram_id")
        except Exception as e:
            logger.error(f"Error getting fallback admin id: {e}")
            return None
    
    async def _get_admin_telegram_id_from_session(self, request) -> Optional[int]:
        """
        Получение telegram_id администратора из сессии запроса.
        
        Returns:
            int: telegram_id администратора или None если не найден
        """
        try:
            session_key = request.headers.get("x-session-key")
            if not session_key:
                return None
            
            access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
            session_result = await access_service.validate_session(session_key)
            
            if not session_result.get("valid"):
                return None
            
            admin_data = session_result.get("admin", {})
            return admin_data.get("telegram_id")
            
        except Exception as e:
            logger.error(f"Error getting admin telegram_id from session: {e}")
            return None
    
    async def _send_individual_notification(self, telegram_id: int, message: str):
        """
        Отправка индивидуального уведомления конкретному пользователю.
        Используется для уведомлений о действиях пользователя (загрузка файлов, создание контента и т.д.)
        """
        try:
            await self._ensure_bot_initialized()
            if not self.bot:
                logger.error("Bot not initialized for notifications")
                return False
            
            await self.bot.send_message(
                chat_id=telegram_id,
                text=message,
                parse_mode="HTML"
            )
            logger.info(f"Individual notification sent to user {telegram_id}")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to send individual notification to {telegram_id}: {e}")
            return False
    
    async def _send_common_notification(self, message: str):
        """
        Отправка общего уведомления всем админам и редакторам.
        Используется для системных событий (запуск бота, изменение настроек и т.д.)
        """
        try:
            await self._ensure_bot_initialized()
            if not self.bot:
                logger.error("Bot not initialized for notifications")
                return 0
            
            # Получаем список всех активных админов
            admins = await self.db_api.get_admins(include_inactive=False)
            # Получаем список всех активных редакторов
            editors = await self.db_api.get_editors(include_inactive=False)
            
            # Объединяем списки, избегая дубликатов по telegram_id
            all_recipients = {}
            for admin in admins:
                telegram_id = admin.get("telegram_id")
                if telegram_id:
                    all_recipients[telegram_id] = admin
            
            for editor in editors:
                telegram_id = editor.get("telegram_id")
                if telegram_id and telegram_id not in all_recipients:
                    all_recipients[telegram_id] = editor
            
            if not all_recipients:
                logger.warning("No active admins or editors found for notification")
                return 0
            
            sent_count = 0
            for telegram_id in all_recipients.keys():
                try:
                    await self.bot.send_message(
                        chat_id=telegram_id,
                        text=message,
                        parse_mode="HTML"
                    )
                    sent_count += 1
                except Exception as e:
                    logger.warning(f"Failed to send notification to {telegram_id}: {e}")
            
            logger.info(f"Common notification sent to {sent_count} admins and editors")
            return sent_count
            
        except Exception as e:
            logger.error(f"Error sending common notification: {e}")
            return 0
    
    async def _send_notification_to_private_channel(self, message: str):
        """Отправка уведомления в приватный канал"""
        try:
            await self._ensure_bot_initialized()
            if not self.bot:
                logger.error("Bot not initialized for notifications")
                return False
            
            # Получаем настройки приватного канала
            private_channel_settings = await self.db_api.get_private_channel_settings()
            private_channel_id = private_channel_settings.get('channel_id')
            private_channel_invite_link = private_channel_settings.get('channel_invite_link')
            
            target_chat_id = None
            
            if private_channel_id:
                target_chat_id = private_channel_id
                logger.info(f"Using private channel ID for notification: {target_chat_id}")
            elif private_channel_invite_link:
                # Пытаемся получить ID канала из пригласительной ссылки
                try:
                    resolved_channel_id = await self.db_api.get_channel_id_from_invite_link(private_channel_invite_link)
                    if resolved_channel_id:
                        target_chat_id = resolved_channel_id
                        logger.info(f"Using resolved channel ID from invite link for notification: {target_chat_id}")
                        
                        # Сохраняем полученный ID канала в базу данных
                        try:
                            await self.db_api.save_private_channel_settings(resolved_channel_id, private_channel_invite_link)
                            logger.info(f"Saved resolved channel ID to database: {resolved_channel_id}")
                        except Exception as e:
                            logger.warning(f"Failed to save resolved channel ID: {e}")
                    else:
                        logger.warning(f"Could not resolve channel ID from invite link: {private_channel_invite_link}")
                except Exception as e:
                    logger.error(f"Error processing invite link for notification: {e}")
            
            if target_chat_id:
                # Отправляем уведомление в приватный канал
                await self.bot.send_message(
                    chat_id=target_chat_id,
                    text=message,
                    parse_mode="HTML"
                )
                logger.info(f"Notification sent to private channel: {target_chat_id}")
                return True
            else:
                # Fallback: отправляем уведомление суперадмину из БД
                super_admin_id = await self._get_fallback_admin_id()
                if not super_admin_id:
                    logger.error("No admins found in database for notification fallback")
                    return False
                try:
                    await self.bot.send_message(
                        chat_id=super_admin_id,
                        text=f"🔔 <b>Уведомление (приватный канал не настроен)</b>\n\n{message}",
                        parse_mode="HTML"
                    )
                    logger.info(f"Notification sent to super admin (fallback): {super_admin_id}")
                    return True
                except Exception as e:
                    logger.error(f"Failed to send notification to super admin: {e}")
                    return False
                
        except Exception as e:
            logger.error(f"Error sending notification to private channel: {e}")
            return False
    
    async def initialize(self):
        """Инициализация API"""
        await self.db_api.initialize()
        
        # Загрузка режима разработки из БД
        try:
            system_settings = await self.db_api.get_system_settings()
            self.development_mode = system_settings.get("development_mode", False)
            if self.development_mode:
                logger.setLevel(logging.DEBUG)
                logger.info("🔧 Режим разработки ВКЛЮЧЕН - детальное логирование активно")
            else:
                logger.setLevel(logging.INFO)
        except Exception as e:
            logger.warning(f"Не удалось загрузить режим разработки: {e}")
            self.development_mode = False
        
        # Инициализируем сервис доступа только после поднятия подключения к БД
        self.access_service = WebAccessControlService(self.db_api.db_service)
    
    async def close(self):
        """Закрытие API"""
        await self.db_api.close()
    
    def _setup_static_files(self):
        """Настройка статических файлов"""
        try:
            # Получаем абсолютный путь к директории проекта
            project_root = Path(__file__).parent.parent.parent.parent.absolute()
            logger.info(f"🔍 Корень проекта: {project_root}")
            
            # Проверяем существование папок
            css_dir = project_root / "css"
            js_dir = project_root / "js"
            
            logger.info(f"🔍 CSS директория: {css_dir} (существует: {css_dir.exists()})")
            logger.info(f"🔍 JS директория: {js_dir} (существует: {js_dir.exists()})")
            
            if css_dir.exists():
                self.app.mount("/css", StaticFiles(directory=str(css_dir)), name="css")
                logger.info("✅ Статические файлы CSS подключены: /css")
            else:
                logger.warning(f"⚠️ Папка css не найдена: {css_dir}")
            
            if js_dir.exists():
                self.app.mount("/js", StaticFiles(directory=str(js_dir)), name="js")
                logger.info("✅ Статические файлы JS подключены: /js")
            else:
                logger.warning(f"⚠️ Папка js не найдена: {js_dir}")
                
        except Exception as e:
            logger.error(f"❌ Ошибка настройки статических файлов: {e}")
    
    def _setup_routes(self):
        """Настройка маршрутов API"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def root(request: Request):
            """Главная страница - возвращает HTML админ панели с проверкой доступа"""
            try:
                # Вспомогательные функции выбора UI
                def _serve_react_ui():
                    react_build_path = Path("react-admin/build")
                    if react_build_path.exists():
                        return FileResponse(str(react_build_path / "index.html"))
                    return None

                def _serve_legacy_ui():
                    with open("admin_panel_improved.html", "r", encoding="utf-8") as f:
                        return HTMLResponse(content=f.read())

                # Принудительный выбор UI через ui_mode/env
                if self.ui_mode == "legacy":
                    return _serve_legacy_ui()
                if self.ui_mode == "react":
                    react_response = _serve_react_ui()
                    if react_response:
                        return react_response
                    logger.warning("React build не найден, переключаемся на legacy UI")
                    return _serve_legacy_ui()

                # Получаем IP адрес клиента
                client_ip = request.client.host if hasattr(request, 'client') else "unknown"
                user_agent = request.headers.get("user-agent", "")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                
                # Проверяем параметр завершения настройки
                setup_complete = request.query_params.get("setup") == "complete"
                
                # Проверяем необходимость первоначальной настройки
                needs_setup = await access_service.needs_initial_setup()
                
                # Проверяем сессию из заголовков (если передана)
                session_key = request.headers.get("x-session-key")
                if session_key:
                    # Проверяем валидность сессии
                    session_result = await access_service.validate_session(session_key)
                    if session_result["valid"]:
                        # Показываем React UI (React Router сам разберется с маршрутизацией)
                        react_response = _serve_react_ui()
                        if react_response:
                            return react_response
                        return _serve_legacy_ui()
                
                # Если нужна настройка и нет сессии, показываем React UI
                # RegistrationRoute проверит необходимость регистрации и покажет нужную страницу
                react_response = _serve_react_ui()
                if react_response:
                    return react_response
                
                # Fallback к старому UI
                if needs_setup and not setup_complete:
                    with open("welcome_setup.html", "r", encoding="utf-8") as f:
                        return HTMLResponse(content=f.read())
                
                return _serve_legacy_ui()
                        
            except FileNotFoundError:
                return HTMLResponse(content="<h1>Админ панель не найдена</h1>", status_code=404)
            except Exception as e:
                logger.error(f"Error serving admin panel: {e}")
                return HTMLResponse(content="<h1>Ошибка сервера</h1>", status_code=500)
        
        @self.app.get("/test-routing", response_class=HTMLResponse)
        async def serve_test_routing():
            """Тестовая страница для проверки маршрутизации"""
            with open("test_react_routing.html", "r", encoding="utf-8") as f:
                return HTMLResponse(content=f.read())
        
        @self.app.get("/test-button", response_class=HTMLResponse)
        async def serve_test_page():
            """Тестовая страница для диагностики зеленой кнопки"""
            try:
                with open("simple_button_test.html", "r", encoding="utf-8") as f:
                    content = f.read()
                return HTMLResponse(content=content)
            except FileNotFoundError:
                return HTMLResponse(content="<h1>Тестовая страница не найдена</h1>", status_code=404)
        
        # Статистика
        @self.app.get("/api/stats")
        async def get_stats():
            """Получение статистики"""
            try:
                stats = await self.db_api.get_stats()
                return stats
            except Exception as e:
                logger.error(f"Error getting stats: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Разделы с пагинацией
        @self.app.get("/api/sections")
        async def get_sections(
            page: int = Query(1, ge=1),
            per_page: int = Query(10, ge=1, le=100),
            include_inactive: bool = Query(False)
        ):
            """Получение разделов с пагинацией"""
            try:
                result = await self.db_api.get_sections(page, per_page, include_inactive)
                return result
            except Exception as e:
                logger.error(f"Error getting sections: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/sections/{section_id}")
        async def get_section(section_id: int):
            """Получение раздела по ID"""
            try:
                section = await self.db_api.get_section_by_id(section_id)
                if not section:
                    raise HTTPException(status_code=404, detail="Раздел не найден")
                return section
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting section: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/sections")
        async def create_section(section_data: SectionCreate):
            """Создание нового раздела"""
            try:
                section = await self.db_api.create_section(
                    title=section_data.title,
                    description=section_data.description,
                    emoji=section_data.emoji,
                    button_text=section_data.button_text,
                    button_emoji=section_data.button_emoji,
                    order_index=section_data.order_index,
                    is_active=section_data.is_active
                )
                
                if not section:
                    raise HTTPException(status_code=400, detail="Не удалось создать раздел")
                
                if "error" in section:
                    raise HTTPException(status_code=400, detail=section["error"])
                
                return section
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error creating section: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/sections/{section_id}")
        async def update_section(section_id: int, section_data: SectionUpdate):
            """Обновление раздела"""
            try:
                # Подготавливаем данные для обновления
                update_data = {}
                if section_data.title is not None:
                    update_data["title"] = section_data.title
                if section_data.description is not None:
                    update_data["description"] = section_data.description
                if section_data.emoji is not None:
                    update_data["emoji"] = section_data.emoji
                if section_data.button_text is not None:
                    update_data["button_text"] = section_data.button_text
                if section_data.button_emoji is not None:
                    update_data["button_emoji"] = section_data.button_emoji
                if section_data.is_active is not None:
                    update_data["is_active"] = section_data.is_active
                if section_data.show_in_menu is not None:
                    update_data["show_in_menu"] = section_data.show_in_menu
                if section_data.order_index is not None:
                    update_data["order_index"] = section_data.order_index
                
                section = await self.db_api.update_section(section_id, **update_data)
                
                if not section:
                    raise HTTPException(status_code=404, detail="Раздел не найден")
                
                if "error" in section:
                    raise HTTPException(status_code=400, detail=section["error"])
                
                return section
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating section: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/sections/{section_id}")
        async def delete_section(section_id: int, delete_related: bool = Query(True)):
            """Удаление раздела"""
            try:
                result = await self.db_api.delete_section(section_id, delete_related=delete_related)
                if result.get("success"):
                    message = "Раздел и все связанное содержимое удалены" if delete_related else "Раздел удален, связанное содержимое помечено как неактивное"
                    return {"success": True, "message": message, **result}
                else:
                    raise HTTPException(status_code=404, detail=result.get("error", "Раздел не найден"))
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting section: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.patch("/api/sections/{section_id}/toggle")
        async def toggle_section_status(section_id: int):
            """Переключение статуса раздела"""
            try:
                section = await self.db_api.toggle_section_status(section_id)
                
                if not section:
                    raise HTTPException(status_code=404, detail="Раздел не найден")
                
                return section
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error toggling section status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/sections/reorder")
        async def reorder_sections(reorder_data: SectionReorder):
            """Изменение порядка разделов"""
            try:
                success = await self.db_api.reorder_sections(reorder_data.sections)
                
                if not success:
                    raise HTTPException(status_code=400, detail="Не удалось изменить порядок разделов")
                
                return {"message": "Порядок разделов изменен успешно"}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error reordering sections: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/sections/reorder/list")
        async def get_sections_for_reorder():
            """Получение всех разделов для перетаскивания"""
            try:
                sections = await self.db_api.get_all_sections_for_reorder()
                return {"sections": sections}
            except Exception as e:
                logger.error(f"Error getting sections for reorder: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Пользователи
        @self.app.get("/api/users")
        async def get_users():
            """Получение списка пользователей"""
            try:
                users = await self.db_api.get_users(limit=50)
                return {"users": users}
            except Exception as e:
                logger.error(f"Error getting users: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/users/{user_id}/status")
        async def update_user_status(user_id: int, status_data: UserStatusUpdate):
            """Обновление статуса пользователя"""
            try:
                success = await self.db_api.update_user_status(user_id, status_data.is_active)
                if success:
                    return {"success": True, "message": "Статус пользователя обновлен"}
                else:
                    raise HTTPException(status_code=404, detail="Пользователь не найден")
            except Exception as e:
                logger.error(f"Error updating user status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/users/{user_id}/favorites")
        async def get_user_favorites(user_id: int, include_inactive: bool = Query(False)):
            """Получение избранного пользователя"""
            try:
                favorites = await self.db_api.get_user_favorites(user_id, include_inactive)
                return {"favorites": favorites}
            except Exception as e:
                logger.error(f"Error getting user favorites: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/users/{user_id}")
        async def delete_user(user_id: int):
            """Удаление пользователя"""
            try:
                success = await self.db_api.delete_user(user_id)
                if success:
                    return {"success": True, "message": "Пользователь успешно удален"}
                else:
                    raise HTTPException(status_code=404, detail="Пользователь не найден или является администратором")
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting user {user_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Контент разделов
        @self.app.get("/api/sections/{section_id}/contents")
        async def get_section_contents(section_id: int):
            """Получение контента раздела"""
            try:
                contents = await self.db_api.get_content_by_section(section_id)
                return {"contents": contents}
            except Exception as e:
                logger.error(f"Error getting section contents: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Категории
        @self.app.get("/api/categories")
        async def get_categories(
            page: int = Query(1, ge=1),
            per_page: int = Query(10, ge=1, le=100),
            include_inactive: bool = Query(False),
            section_id: Optional[int] = Query(None),
            parent_id: Optional[int] = Query(None)
        ):
            """Получение списка категорий с пагинацией"""
            try:
                result = await self.db_api.get_categories(
                    page=page, 
                    per_page=per_page, 
                    include_inactive=include_inactive,
                    section_id=section_id,
                    parent_id=parent_id
                )
                return result
            except Exception as e:
                logger.error(f"Error getting categories: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/categories/tree")
        async def get_categories_tree(
            section_id: Optional[int] = Query(None),
            include_inactive: bool = Query(False)
        ):
            """Получение категорий в виде дерева"""
            try:
                result = await self.db_api.get_categories_tree(
                    section_id=section_id,
                    include_inactive=include_inactive
                )
                return {"categories": result}
            except Exception as e:
                logger.error(f"Error getting categories tree: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/categories/{category_id}")
        async def get_category(category_id: int):
            """Получение категории по ID"""
            try:
                category = await self.db_api.get_category(category_id)
                if not category:
                    raise HTTPException(status_code=404, detail="Категория не найдена")
                return category
            except Exception as e:
                logger.error(f"Error getting category {category_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/categories")
        async def create_category(category_data: CategoryCreate):
            """Создание новой категории"""
            try:
                category = await self.db_api.create_category(
                    section_id=category_data.section_id,
                    parent_id=category_data.parent_id,
                    title=category_data.title,
                    description=category_data.description,
                    emoji=category_data.emoji,
                    button_text=category_data.button_text,
                    button_emoji=category_data.button_emoji,
                    order_index=category_data.order_index,
                    is_active=category_data.is_active
                )
                
                if "error" in category:
                    raise HTTPException(status_code=400, detail=category["error"])
                
                return {"success": True, "category": category, "message": "Категория создана"}
            except Exception as e:
                logger.error(f"Error creating category: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.put("/api/categories/{category_id}")
        async def update_category(category_id: int, category_data: CategoryUpdate):
            """Обновление категории"""
            try:
                result = await self.db_api.update_category(category_id, **category_data.dict(exclude_unset=True))
                if not result:
                    raise HTTPException(status_code=404, detail="Категория не найдена")
                
                if isinstance(result, dict) and "error" in result:
                    raise HTTPException(status_code=400, detail=result["error"])
                
                return {"success": True, "category": result, "message": "Категория обновлена"}
            except Exception as e:
                logger.error(f"Error updating category {category_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.delete("/api/categories/{category_id}")
        async def delete_category(category_id: int, delete_related: bool = True):
            """Удаление категории"""
            try:
                result = await self.db_api.delete_category(category_id, delete_related=delete_related)
                if result.get("success"):
                    message = "Категория и все связанное содержимое удалены" if delete_related else "Категория удалена, связанное содержимое помечено как неактивное"
                    return {"success": True, "message": message, **result}
                else:
                    raise HTTPException(status_code=404, detail=result.get("error", "Категория не найдена"))
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting category {category_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.patch("/api/categories/{category_id}/toggle")
        async def toggle_category_status(category_id: int):
            """Переключение статуса категории"""
            try:
                success = await self.db_api.toggle_category_status(category_id)
                if success:
                    return {"success": True, "message": "Статус категории изменен"}
                else:
                    raise HTTPException(status_code=404, detail="Категория не найдена")
            except Exception as e:
                logger.error(f"Error toggling category status {category_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))


        # Посты (контент)
        @self.app.get("/api/contents")
        async def get_contents(
            page: int = Query(1, ge=1),
            per_page: int = Query(10, ge=1, le=10000),
            section_id: Optional[int] = Query(None),
            category_id: Optional[int] = Query(None),
            no_category: bool = Query(False),
            include_inactive: bool = Query(True)
        ):
            """Получение списка постов с пагинацией"""
            try:
                result = await self.db_api.get_contents(
                    page=page, 
                    per_page=per_page,
                    section_id=section_id,
                    category_id=category_id,
                    no_category=no_category,
                    include_inactive=include_inactive
                )
                return result
            except Exception as e:
                logger.error(f"Error getting contents: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/contents/{content_id}")
        async def get_content(content_id: int):
            """Получение поста по ID"""
            try:
                content = await self.db_api.get_content(content_id)
                if not content:
                    raise HTTPException(status_code=404, detail="Пост не найден")
                return content
            except Exception as e:
                logger.error(f"Error getting content {content_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/contents")
        async def create_content(content_data: PostCreate, request: Request):
            """Создание нового поста"""
            try:
                logger.info(f"Creating content with data: {content_data}")
                logger.info(f"Content data type: {type(content_data)}")
                logger.info(f"Content data dict: {content_data.__dict__ if hasattr(content_data, '__dict__') else 'No __dict__'}")
                
                # Проверяем, является ли content_data экземпляром PostCreate
                if isinstance(content_data, PostCreate):
                    logger.info(f"Section ID: {content_data.section_id}, Title: {content_data.title}")
                else:
                    logger.error(f"content_data is not PostCreate instance: {type(content_data)}")
                    logger.error(f"content_data value: {content_data}")
                    
                    # Попробуем создать экземпляр PostCreate из словаря
                    try:
                        if isinstance(content_data, dict):
                            content_data = PostCreate(**content_data)
                            logger.info(f"Successfully created PostCreate from dict")
                        else:
                            raise HTTPException(status_code=400, detail="Invalid data format")
                    except Exception as e:
                        logger.error(f"Failed to create PostCreate from data: {e}")
                        raise HTTPException(status_code=400, detail=f"Invalid data format: {e}")
                
                # Валидация и очистка file_id
                def validate_file_id(file_id: Optional[str], field_name: str = '') -> Optional[str]:
                    """Валидация Telegram file ID"""
                    if not file_id or file_id.strip() == "":
                        return None
                    
                    file_id = file_id.strip()
                    
                    # Проверяем, что это не локальный путь к файлу
                    if file_id.startswith(('📁', '📄', '🎵', '🎤', '🎥', '/', '\\', 'C:', 'D:', 'http://', 'https://')):
                        logger.warning(f"Invalid file_id detected (local path or URL) for {field_name}: {file_id}")
                        return None
                    
                    # Telegram file_id обычно начинается с определенных префиксов, но список может расширяться
                    # Основные префиксы: BAAD, BAAE, CAAE, CAAD, BQAC, AgAC, AwAC, AQAC, BgAC, CgAC, DgAC
                    # Но для надежности проверяем только, что это не локальный путь
                    # и что это строка из букв, цифр и некоторых символов
                    if len(file_id) < 10:  # Минимальная длина file_id
                        logger.warning(f"Invalid file_id format (too short) for {field_name}: {file_id}")
                        return None
                    
                    # Логируем успешную валидацию для отладки
                    logger.info(f"Validated file_id for {field_name}: {file_id[:20]}...")
                    
                    return file_id
                
                # Валидируем все file_id с логированием
                logger.info(f"Validating file_ids - photo: {content_data.photo_file_id}, video: {content_data.video_file_id}, audio: {content_data.audio_file_id}")
                photo_file_id = validate_file_id(content_data.photo_file_id, 'photo')
                video_file_id = validate_file_id(content_data.video_file_id, 'video')
                document_file_id = validate_file_id(content_data.document_file_id, 'document')
                audio_file_id = validate_file_id(content_data.audio_file_id, 'audio')
                voice_file_id = validate_file_id(content_data.voice_file_id, 'voice')
                video_note_file_id = validate_file_id(content_data.video_note_file_id, 'video_note')
                
                # Проверяем, что все file_id валидны
                original_file_ids = {
                    'photo': content_data.photo_file_id,
                    'video': content_data.video_file_id,
                    'document': content_data.document_file_id,
                    'audio': content_data.audio_file_id,
                    'voice': content_data.voice_file_id,
                    'video_note': content_data.video_note_file_id
                }
                
                validated_file_ids = {
                    'photo': photo_file_id,
                    'video': video_file_id,
                    'document': document_file_id,
                    'audio': audio_file_id,
                    'voice': voice_file_id,
                    'video_note': video_note_file_id
                }
                
                # Проверяем, есть ли невалидные file_id
                invalid_fields = []
                for field_name, original_id in original_file_ids.items():
                    if original_id and original_id.strip():  # Если есть исходный file_id
                        if not validated_file_ids[field_name]:  # Но валидация вернула None
                            invalid_fields.append(f"{field_name}_file_id: '{original_id}'")
                
                if invalid_fields:
                    error_msg = f"Invalid file_id detected: {', '.join(invalid_fields)}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}
                
                content = await self.db_api.create_content(
                    section_id=content_data.section_id,
                    category_id=content_data.category_id,
                    title=content_data.title if content_data.title else None,  # None будет преобразован в ''
                    text=content_data.text,
                    photo_file_id=photo_file_id,
                    video_file_id=video_file_id,
                    document_file_id=document_file_id,
                    audio_file_id=audio_file_id,
                    voice_file_id=voice_file_id,
                    video_note_file_id=video_note_file_id,
                    button_text=content_data.button_text,
                    button_url=content_data.button_url,
                    button_callback=content_data.button_callback,
                    order_index=content_data.order_index,
                    is_active=content_data.is_active,
                    show_favorites_button=content_data.show_favorites_button,
                    show_contact_button=content_data.show_contact_button,
                    contact_button_text=content_data.contact_button_text,
                    contact_type=content_data.contact_type,
                    contact_info=content_data.contact_info,
                    contact_request_name=content_data.contact_request_name,
                    contact_request_phone=content_data.contact_request_phone,
                    contact_request_message=content_data.contact_request_message,
                    parse_mode=content_data.parse_mode,
                    is_media_only=getattr(content_data, 'is_media_only', False),
                    show_order_button=getattr(content_data, 'show_order_button', False),
                    order_button_text=getattr(content_data, 'order_button_text', None),
                    order_type=getattr(content_data, 'order_type', None),
                    order_confirmation_message=getattr(content_data, 'order_confirmation_message', None),
                    order_thank_you_message=getattr(content_data, 'order_thank_you_message', None),
                )
                logger.info(f"Content created successfully: {content}")
                
                # Отправляем индивидуальное уведомление создателю контента
                from datetime import datetime
                notification_message = f"""
📝 <b>Новый пост создан</b>

📄 <b>Заголовок:</b> {content['title']}
📂 <b>Раздел ID:</b> {content['section_id']}
🏷️ <b>Категория ID:</b> {content['category_id'] or 'Без категории'}
⏰ <b>Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}

<i>Пост готов к публикации</i>
                """
                
                # Получаем telegram_id создателя из сессии и отправляем индивидуальное уведомление
                admin_telegram_id = await self._get_admin_telegram_id_from_session(request)
                if admin_telegram_id:
                    await self._send_individual_notification(admin_telegram_id, notification_message)
                else:
                    # Fallback на приватный канал если не удалось получить telegram_id
                    await self._send_notification_to_private_channel(notification_message)
                
                return {"success": True, "content": content, "message": "Пост создан"}
            except Exception as e:
                logger.error(f"Error creating content: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.put("/api/contents/{content_id}")
        async def update_content(content_id: int, content_data: PostUpdate):
            """Обновление поста"""
            try:
                # Валидация и очистка file_id
                def validate_file_id(file_id: Optional[str], field_name: str = '') -> Optional[str]:
                    """Валидация Telegram file ID"""
                    if not file_id or file_id.strip() == "":
                        return None
                    
                    file_id = file_id.strip()
                    
                    # Проверяем, что это не локальный путь к файлу
                    if file_id.startswith(('📁', '📄', '🎵', '🎤', '🎥', '/', '\\', 'C:', 'D:', 'http://', 'https://')):
                        logger.warning(f"Invalid file_id detected (local path or URL) for {field_name}: {file_id}")
                        return None
                    
                    # Telegram file_id обычно начинается с определенных префиксов, но список может расширяться
                    # Основные префиксы: BAAD, BAAE, CAAE, CAAD, BQAC, AgAC, AwAC, AQAC, BgAC, CgAC, DgAC
                    # Но для надежности проверяем только, что это не локальный путь
                    # и что это строка из букв, цифр и некоторых символов
                    if len(file_id) < 10:  # Минимальная длина file_id
                        logger.warning(f"Invalid file_id format (too short) for {field_name}: {file_id}")
                        return None
                    
                    # Логируем успешную валидацию для отладки
                    logger.info(f"Validated file_id for {field_name}: {file_id[:20]}...")
                    
                    return file_id
                
                # Подготавливаем данные для обновления
                update_data = content_data.dict(exclude_unset=True)
                
                # Валидируем file_id если они есть
                invalid_fields = []
                for field_name in ['photo_file_id', 'video_file_id', 'document_file_id', 'audio_file_id', 'voice_file_id', 'video_note_file_id']:
                    if field_name in update_data:
                        original_id = update_data[field_name]
                        validated_id = validate_file_id(original_id, field_name)
                        
                        if original_id and original_id.strip():  # Если есть исходный file_id
                            if not validated_id:  # Но валидация вернула None
                                invalid_fields.append(f"{field_name}: '{original_id}'")
                        
                        update_data[field_name] = validated_id
                
                if invalid_fields:
                    error_msg = f"Invalid file_id detected: {', '.join(invalid_fields)}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}
                
                success = await self.db_api.update_content(content_id, **update_data)
                if success:
                    return {"success": True, "message": "Пост обновлен"}
                else:
                    raise HTTPException(status_code=404, detail="Пост не найден")
            except Exception as e:
                logger.error(f"Error updating content {content_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.delete("/api/contents/{content_id}")
        async def delete_content(content_id: int):
            """Удаление поста"""
            try:
                success = await self.db_api.delete_content(content_id)
                if success:
                    return {"success": True, "message": "Пост удален"}
                else:
                    raise HTTPException(status_code=404, detail="Пост не найден")
            except Exception as e:
                logger.error(f"Error deleting content {content_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/media-preview/{file_id}")
        async def get_media_preview(file_id: str, type: str = Query("photo", description="Тип медиа: photo, video, document, audio, voice")):
            """Получение превью медиа-файла по file_id"""
            try:
                # Инициализируем бота если нужно
                await self._ensure_bot_initialized()
                
                if not self.bot or not self.bot_token:
                    raise HTTPException(status_code=500, detail="Bot not initialized")
                
                # Получаем информацию о файле через Bot API
                file_info = await self.bot.get_file(file_id)
                
                if not file_info:
                    raise HTTPException(status_code=404, detail="File not found")
                
                # Формируем URL для получения файла
                file_url = f"https://api.telegram.org/file/bot{self.bot_token}/{file_info.file_path}"
                
                # Для фото - возвращаем URL напрямую
                if type == "photo":
                    return {"success": True, "url": file_url, "type": "photo"}
                
                # Для видео - пытаемся получить превью (thumbnail)
                elif type == "video":
                    # Если есть thumbnail, используем его
                    if hasattr(file_info, 'thumbnail') and file_info.thumbnail:
                        thumbnail_url = f"https://api.telegram.org/file/bot{self.bot_token}/{file_info.thumbnail.file_path}"
                        return {"success": True, "url": thumbnail_url, "type": "video_thumbnail"}
                    # Иначе возвращаем URL файла (браузер может показать превью)
                    return {"success": True, "url": file_url, "type": "video"}
                
                # Для остальных типов - возвращаем URL файла
                else:
                    return {"success": True, "url": file_url, "type": type}
                    
            except Exception as e:
                logger.error(f"Error getting media preview for {file_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.patch("/api/contents/{content_id}/toggle")
        async def toggle_content_status(content_id: int):
            """Переключение статуса поста"""
            try:
                success = await self.db_api.toggle_content_status(content_id)
                if success:
                    return {"success": True, "message": "Статус поста изменен"}
                else:
                    raise HTTPException(status_code=404, detail="Пост не найден")
            except Exception as e:
                logger.error(f"Error toggling content status {content_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Загрузка медиафайлов в Telegram
        @self.app.post("/api/upload-media")
        async def upload_media_to_telegram(
            request: Request,
            file: UploadFile = File(...),
            media_type: str = Form(...)
        ):
            """Загрузка медиафайла в Telegram и получение file_id"""
            try:
                # Инициализируем бота при необходимости
                await self._ensure_bot_initialized()
                
                if not self.bot:
                    raise HTTPException(status_code=500, detail="Bot not initialized - check bot token in database")
                
                # Проверяем тип медиафайла
                if media_type not in ['photo', 'video', 'document', 'audio', 'voice']:
                    raise HTTPException(status_code=400, detail="Invalid media type")
                
                # Читаем файл
                file_content = await file.read()
                
                # Создаем временный файл
                with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{file.filename}") as temp_file:
                    temp_file.write(file_content)
                    temp_file_path = temp_file.name
                
                try:
                    # Загружаем файл в Telegram
                    input_file = BufferedInputFile(file_content, filename=file.filename)
                    
                    # Отправляем файлы в основной чат-бот (к админу), чтобы пользователи могли их видеть
                    # Приватный канал используется только для служебных сообщений, а не для медиафайлов
                    target_chat_id = await self._get_fallback_admin_id()
                    if not target_chat_id:
                        raise HTTPException(status_code=400, detail="Администраторы не найдены в базе данных")
                    logger.info(f"Using admin chat for media upload (files should be visible to users): {target_chat_id}")
                    
                    if media_type == 'photo':
                        result = await self.bot.send_photo(
                            chat_id=target_chat_id,
                            photo=input_file
                        )
                        # Получаем file_id от самого файла, а не от сообщения
                        file_id = result.photo[-1].file_id
                        # Получаем информацию о файле для получения правильного file_id
                        file_info = await self.bot.get_file(file_id)
                        file_id = file_info.file_id
                    elif media_type == 'video':
                        result = await self.bot.send_video(
                            chat_id=target_chat_id,
                            video=input_file
                        )
                        file_id = result.video.file_id
                        file_info = await self.bot.get_file(file_id)
                        file_id = file_info.file_id
                    elif media_type == 'document':
                        result = await self.bot.send_document(
                            chat_id=target_chat_id,
                            document=input_file
                        )
                        file_id = result.document.file_id
                        file_info = await self.bot.get_file(file_id)
                        file_id = file_info.file_id
                    elif media_type == 'audio':
                        result = await self.bot.send_audio(
                            chat_id=target_chat_id,
                            audio=input_file
                        )
                        file_id = result.audio.file_id
                        file_info = await self.bot.get_file(file_id)
                        file_id = file_info.file_id
                    elif media_type == 'voice':
                        result = await self.bot.send_voice(
                            chat_id=target_chat_id,
                            voice=input_file
                        )
                        file_id = result.voice.file_id
                        file_info = await self.bot.get_file(file_id)
                        file_id = file_info.file_id
                    
                    logger.info(f"File uploaded to Telegram: {file.filename} -> {file_id}")
                    
                    # Отправляем индивидуальное уведомление загрузившему файл
                    from datetime import datetime
                    notification_message = f"""
📁 <b>Медиафайл загружен</b>

📄 <b>Файл:</b> {file.filename}
🎯 <b>Тип:</b> {media_type}
🆔 <b>File ID:</b> <code>{file_id}</code>
⏰ <b>Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}

<i>Файл готов к использованию в постах бота</i>
                    """
                    
                    # Получаем telegram_id загрузившего из сессии и отправляем индивидуальное уведомление
                    admin_telegram_id = await self._get_admin_telegram_id_from_session(request)
                    if admin_telegram_id:
                        await self._send_individual_notification(admin_telegram_id, notification_message)
                    else:
                        # Fallback на приватный канал если не удалось получить telegram_id
                        await self._send_notification_to_private_channel(notification_message)
                    
                    return {
                        "success": True,
                        "file_id": file_id,
                        "filename": file.filename,
                        "media_type": media_type,
                        "message": f"Файл {file.filename} успешно загружен в Telegram"
                    }
                    
                finally:
                    # Удаляем временный файл
                    try:
                        os.unlink(temp_file_path)
                    except:
                        pass
                        
            except Exception as e:
                logger.error(f"Error uploading file to Telegram: {e}")
                raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

        # Переупорядочивание категорий
        @self.app.post("/api/categories/reorder")
        async def reorder_categories(reorder_data: SectionReorder):
            """Переупорядочивание категорий"""
            try:
                success = await self.db_api.reorder_categories(reorder_data.sections)
                if success:
                    return {"success": True, "message": "Порядок категорий обновлен"}
                else:
                    raise HTTPException(status_code=400, detail="Ошибка обновления порядка")
            except Exception as e:
                logger.error(f"Error reordering categories: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Переупорядочивание постов
        @self.app.post("/api/contents/reorder")
        async def reorder_contents(reorder_data: SectionReorder):
            """Переупорядочивание постов"""
            try:
                success = await self.db_api.reorder_contents(reorder_data.sections)
                if success:
                    return {"success": True, "message": "Порядок постов обновлен"}
                else:
                    raise HTTPException(status_code=400, detail="Ошибка обновления порядка")
            except Exception as e:
                logger.error(f"Error reordering contents: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Избранное пользователей
        @self.app.get("/api/favorites")
        async def get_favorites(include_inactive: bool = Query(False)):
            """Получение избранного всех пользователей"""
            try:
                logger.info(f"Fetching favorites with include_inactive={include_inactive}")
                favorites = await self.db_api.get_favorites_with_users(include_inactive)
                logger.info(f"Found {len(favorites)} users with favorites")
                
                # Убеждаемся, что возвращаем правильную структуру
                if not favorites:
                    logger.warning("No users with favorites found")
                    return {"users": []}
                
                # Логируем первый пользователь для отладки
                if favorites:
                    logger.info(f"First user example: {favorites[0].get('first_name', 'Unknown')} with {favorites[0].get('favorites_count', 0)} favorites")
                
                return {"users": favorites}
            except Exception as e:
                logger.error(f"Error getting favorites: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))
        
        # Рассылка
        @self.app.post("/api/mailing/send")
        async def send_mailing(request: Request):
            """Отправка рассылки пользователям с избранным"""
            try:
                # Проверка сессии администратора
                session_key = request.headers.get('x-session-key')
                if not session_key:
                    raise HTTPException(status_code=401, detail="Session key required")
                
                is_valid = await self.access_service.validate_session(session_key)
                if not is_valid:
                    raise HTTPException(status_code=403, detail="Invalid session")
                
                data = await request.json()
                message_text = data.get('message', '')
                parse_mode = data.get('parse_mode', 'HTML')
                target_type = data.get('target_type', 'favorites')  # По умолчанию пользователи с избранным
                
                if not message_text:
                    raise HTTPException(status_code=400, detail="Message text is required")
                
                # Получаем список telegram_id пользователей по типу целевой аудитории
                telegram_ids = await self.db_api.get_users_telegram_ids_by_target(target_type)
                
                if not telegram_ids:
                    return {
                        "success": False,
                        "error": "Нет пользователей с избранным для рассылки",
                        "sent": 0,
                        "failed": 0,
                        "total": 0
                    }
                
                # Инициализируем бота, если еще не инициализирован
                await self._ensure_bot_initialized()
                if not self.bot:
                    raise HTTPException(status_code=500, detail="Bot not initialized")
                
                # Отправка сообщений
                sent_count = 0
                failed_count = 0
                failed_users = []
                
                logger.info(f"Starting mailing to {len(telegram_ids)} users")
                
                # Импорт исключений Telegram
                from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
                import asyncio
                
                for telegram_id in telegram_ids:
                    try:
                        await self.bot.send_message(
                            chat_id=telegram_id,
                            text=message_text,
                            parse_mode=parse_mode
                        )
                        sent_count += 1
                        
                        # Небольшая задержка, чтобы не превысить лимиты Telegram API
                        await asyncio.sleep(0.05)  # 20 сообщений в секунду
                        
                    except TelegramRetryAfter as e:
                        # Если превышен лимит, ждем указанное время
                        wait_time = e.retry_after
                        logger.warning(f"Rate limit exceeded, waiting {wait_time} seconds")
                        await asyncio.sleep(wait_time)
                        # Пытаемся снова
                        try:
                            await self.bot.send_message(
                                chat_id=telegram_id,
                                text=message_text,
                                parse_mode=parse_mode
                            )
                            sent_count += 1
                        except Exception as retry_e:
                            failed_count += 1
                            failed_users.append({"telegram_id": telegram_id, "error": str(retry_e)})
                            logger.warning(f"Failed to send message to {telegram_id} after retry: {retry_e}")
                    except (TelegramBadRequest, Exception) as e:
                        # Пропускаем недоступных пользователей (заблокировали бота, удалили аккаунт и т.д.)
                        failed_count += 1
                        failed_users.append({"telegram_id": telegram_id, "error": str(e)})
                        logger.warning(f"Failed to send message to {telegram_id}: {e}")
                
                logger.info(f"Mailing completed: {sent_count} sent, {failed_count} failed")
                
                return {
                    "success": True,
                    "sent": sent_count,
                    "failed": failed_count,
                    "total": len(telegram_ids),
                    "failed_users": failed_users[:10]  # Возвращаем только первые 10 ошибок
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error sending mailing: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))
        
        # ==================== Campaigns (Рассылки) ====================
        
        @self.app.get("/api/campaigns")
        async def get_campaigns():
            """Получение списка всех рассылок"""
            try:
                campaigns = await self.db_api.get_campaigns()
                return {"success": True, "campaigns": campaigns}
            except Exception as e:
                logger.error(f"Error getting campaigns: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/campaigns")
        async def create_campaign(request: Request):
            """Создание новой рассылки"""
            try:
                data = await request.json()
                title = data.get('title', '')
                message = data.get('message', '')
                target_type = data.get('target_type', 'favorites')
                parse_mode = data.get('parse_mode', 'HTML')
                scheduled_at = data.get('scheduled_at')
                created_by = data.get('created_by')
                
                if not title or not message:
                    raise HTTPException(status_code=400, detail="Title and message are required")
                
                # Преобразуем scheduled_at в datetime, если указано
                scheduled_datetime = None
                if scheduled_at:
                    try:
                        from datetime import datetime
                        scheduled_datetime = datetime.fromisoformat(scheduled_at.replace('Z', '+00:00'))
                    except Exception as e:
                        logger.warning(f"Error parsing scheduled_at: {e}")
                
                campaign = await self.db_api.create_campaign(
                    title=title,
                    message=message,
                    target_type=target_type,
                    parse_mode=parse_mode,
                    scheduled_at=scheduled_datetime,
                    created_by=created_by
                )
                
                if not campaign:
                    raise HTTPException(status_code=500, detail="Failed to create campaign")
                
                return {"success": True, "campaign": campaign}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error creating campaign: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/campaigns/{campaign_id}")
        async def update_campaign(campaign_id: int, request: Request):
            """Обновление рассылки"""
            try:
                data = await request.json()
                
                from datetime import datetime
                scheduled_at = data.get('scheduled_at')
                scheduled_datetime = None
                if scheduled_at:
                    try:
                        scheduled_datetime = datetime.fromisoformat(scheduled_at.replace('Z', '+00:00'))
                    except Exception as e:
                        logger.warning(f"Error parsing scheduled_at: {e}")
                
                sent_at = data.get('sent_at')
                sent_datetime = None
                if sent_at:
                    try:
                        sent_datetime = datetime.fromisoformat(sent_at.replace('Z', '+00:00'))
                    except Exception as e:
                        logger.warning(f"Error parsing sent_at: {e}")
                
                campaign = await self.db_api.update_campaign(
                    campaign_id=campaign_id,
                    title=data.get('title'),
                    message=data.get('message'),
                    target_type=data.get('target_type'),
                    parse_mode=data.get('parse_mode'),
                    scheduled_at=scheduled_datetime,
                    is_active=data.get('is_active'),
                    status=data.get('status'),
                    sent_count=data.get('sent_count'),
                    failed_count=data.get('failed_count'),
                    total_users=data.get('total_users'),
                    sent_at=sent_datetime
                )
                
                if not campaign:
                    raise HTTPException(status_code=404, detail="Campaign not found")
                
                return {"success": True, "campaign": campaign}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating campaign: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/campaigns/{campaign_id}")
        async def delete_campaign(campaign_id: int):
            """Удаление рассылки"""
            try:
                success = await self.db_api.delete_campaign(campaign_id)
                if not success:
                    raise HTTPException(status_code=404, detail="Campaign not found")
                return {"success": True, "message": "Campaign deleted"}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting campaign: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))

        # Аналитика - обзор
        @self.app.get("/api/analytics/overview")
        async def get_analytics_overview():
            """Получение общей статистики"""
            try:
                overview = await self.db_api.get_analytics_overview()
                return overview
            except Exception as e:
                logger.error(f"Error getting analytics overview: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Аналитика - пользователи
        @self.app.get("/api/analytics/users")
        async def get_analytics_users():
            """Получение аналитики пользователей"""
            try:
                users = await self.db_api.get_analytics_users()
                return users
            except Exception as e:
                logger.error(f"Error getting analytics users: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Аналитика - контент
        @self.app.get("/api/analytics/content")
        async def get_analytics_content():
            """Получение аналитики контента"""
            try:
                content = await self.db_api.get_analytics_content()
                return content
            except Exception as e:
                logger.error(f"Error getting analytics content: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Аналитика - навигация
        @self.app.get("/api/analytics/navigation")
        async def get_analytics_navigation():
            """Получение аналитики навигации"""
            try:
                navigation = await self.db_api.get_analytics_navigation()
                return {"paths": navigation}
            except Exception as e:
                logger.error(f"Error getting analytics navigation: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Аналитика - сессии
        @self.app.get("/api/analytics/sessions")
        async def get_analytics_sessions():
            """Получение аналитики сессий"""
            try:
                sessions = await self.db_api.get_analytics_sessions()
                return {"sessions": sessions}
            except Exception as e:
                logger.error(f"Error getting analytics sessions: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Настройки - администраторы
        @self.app.get("/api/settings/admins")
        async def get_admins(include_inactive: bool = False):
            """Получение списка администраторов"""
            try:
                admins = await self.db_api.get_admins(include_inactive)
                return {"admins": admins}
            except Exception as e:
                logger.error(f"Error getting admins: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Настройки - редакторы
        @self.app.get("/api/settings/editors")
        async def get_editors(include_inactive: bool = False):
            """Получение списка редакторов"""
            try:
                editors = await self.db_api.get_editors(include_inactive)
                return {"editors": editors}
            except Exception as e:
                logger.error(f"Error getting editors: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/admins")
        async def create_admin(admin_data: AdminCreate):
            """Создание администратора или редактора"""
            try:
                # Получаем информацию о пользователе из БД для заполнения данных
                users = await self.db_api.get_users(limit=1000)
                user = next((u for u in users if u.get("telegram_id") == admin_data.telegram_id), None)
                
                # Используем данные из БД если они есть, иначе используем переданные
                username = user.get("username", "") if user else (admin_data.username or "")
                first_name = user.get("first_name", "") if user else (admin_data.first_name or "")
                last_name = user.get("last_name", "") if user else (admin_data.last_name or "")
                
                success = await self.db_api.create_admin(
                    admin_data.telegram_id,
                    username,
                    first_name,
                    last_name,
                    admin_data.is_bot or False,
                    admin_data.language_code or "",
                    admin_data.is_premium or False,
                    admin_data.is_active if admin_data.is_active is not None else True,
                    admin_data.role or "admin"
                )
                if success:
                    role_name = "администратора" if admin_data.role == "admin" else "редактора" if admin_data.role == "editor" else "пользователя"
                    return {"success": True, "message": f"Роль {role_name} успешно назначена"}
                else:
                    raise HTTPException(status_code=400, detail="Не удалось создать администратора/редактора")
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error creating admin/editor: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Ошибка создания: {str(e)}")

        @self.app.post("/api/settings/admins/{admin_id}/toggle")
        async def toggle_admin_status(admin_id: int):
            """Переключение статуса администратора"""
            try:
                success = await self.db_api.toggle_admin_status(admin_id)
                return {"success": success}
            except Exception as e:
                logger.error(f"Error toggling admin status: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.delete("/api/settings/admins/{admin_id}")
        async def delete_admin(admin_id: int):
            """Удаление администратора"""
            try:
                success = await self.db_api.delete_admin(admin_id)
                return {"success": success}
            except Exception as e:
                logger.error(f"Error deleting admin: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/editors")
        async def create_editor(editor_data: dict):
            """Создание редактора"""
            try:
                success = await self.db_api.create_editor(
                    editor_data.get("telegram_id"),
                    editor_data.get("username", ""),
                    editor_data.get("is_active", True)
                )
                return {"success": success}
            except Exception as e:
                logger.error(f"Error creating editor: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/editors/{editor_id}/toggle")
        async def toggle_editor_status(editor_id: int):
            """Переключение статуса редактора"""
            try:
                success = await self.db_api.toggle_editor_status(editor_id)
                return {"success": success}
            except Exception as e:
                logger.error(f"Error toggling editor status: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.delete("/api/settings/editors/{editor_id}")
        async def delete_editor(editor_id: int):
            """Удаление редактора"""
            try:
                success = await self.db_api.delete_editor(editor_id)
                return {"success": success}
            except Exception as e:
                logger.error(f"Error deleting editor: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Настройки - бот
        @self.app.get("/api/settings/bot")
        async def get_bot_settings():
            """Получение настроек бота"""
            try:
                settings = await self.db_api.get_bot_settings()
                return settings
            except Exception as e:
                logger.error(f"Error getting bot settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/bot/token")
        async def save_bot_token(token_data: dict):
            """Сохранение токена бота"""
            try:
                success = await self.db_api.save_bot_token(token_data.get("token"))
                return {"success": success}
            except Exception as e:
                logger.error(f"Error saving bot token: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/bot/test-token")
        async def test_bot_token():
            """Тестирование токена бота"""
            try:
                await self._ensure_bot_initialized()
                if not self.bot:
                    return {"success": False, "message": "Bot not initialized - check bot token in database"}
                
                # Получаем информацию о боте
                bot_info = await self.bot.get_me()
                
                return {
                    "success": True,
                    "message": "Token is valid",
                    "bot_info": {
                        "id": bot_info.id,
                        "first_name": bot_info.first_name,
                        "username": bot_info.username,
                        "can_join_groups": bot_info.can_join_groups,
                        "can_read_all_group_messages": bot_info.can_read_all_group_messages,
                        "supports_inline_queries": bot_info.supports_inline_queries
                    }
                }
            except Exception as e:
                logger.error(f"Error testing bot token: {e}")
                return {"success": False, "message": f"Token validation failed: {str(e)}"}

        @self.app.delete("/api/settings/bot/token")
        async def delete_bot_token():
            """Удаление токена бота"""
            try:
                success = await self.db_api.delete_bot_token()
                return {"success": success}
            except Exception as e:
                logger.error(f"Error deleting bot token: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Отправка уведомления в приватный канал
        @self.app.post("/api/notifications/send")
        async def send_notification(notification_data: dict):
            """Отправка уведомления в приватный канал"""
            try:
                message = notification_data.get('message', '')
                if not message:
                    raise HTTPException(status_code=400, detail="Message is required")
                
                success = await self._send_notification_to_private_channel(message)
                
                if success:
                    return {"success": True, "message": "Уведомление отправлено в приватный канал"}
                else:
                    return {"success": False, "message": "Не удалось отправить уведомление"}
                    
            except Exception as e:
                logger.error(f"Error sending notification: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/bot/start")
        async def start_bot():
            """Запуск бота"""
            try:
                success = await self.db_api.start_bot()
                if success:
                    logger.info("✅ Bot start command executed successfully")
                    return {"success": True, "message": "Команда запуска бота выполнена. Статус обновлен в базе данных."}
                else:
                    return {"success": False, "message": "Не удалось обновить статус бота в базе данных"}
            except Exception as e:
                logger.error(f"Error starting bot: {e}")
                raise HTTPException(status_code=500, detail=f"Ошибка при запуске бота: {str(e)}")

        @self.app.post("/api/settings/bot/stop")
        async def stop_bot():
            """Остановка бота"""
            try:
                success = await self.db_api.stop_bot()
                if success:
                    logger.info("✅ Bot stop command executed successfully")
                    return {"success": True, "message": "Команда остановки бота выполнена. Статус обновлен в базе данных."}
                else:
                    return {"success": False, "message": "Не удалось обновить статус бота в базе данных"}
            except Exception as e:
                logger.error(f"Error stopping bot: {e}")
                raise HTTPException(status_code=500, detail=f"Ошибка при остановке бота: {str(e)}")

        @self.app.post("/api/settings/bot/restart")
        async def restart_bot():
            """Перезапуск бота"""
            try:
                success = await self.db_api.restart_bot()
                if success:
                    logger.info("✅ Bot restart command executed successfully")
                    return {"success": True, "message": "Команда перезапуска бота выполнена. Статус обновлен в базе данных."}
                else:
                    return {"success": False, "message": "Не удалось обновить статус бота в базе данных"}
            except Exception as e:
                logger.error(f"Error restarting bot: {e}")
                raise HTTPException(status_code=500, detail=f"Ошибка при перезапуске бота: {str(e)}")

        # ==================== Migration Endpoints ====================
        
        @self.app.get("/api/migrations/status")
        async def get_migration_status(request: Request):
            """Получить статус миграций БД"""
            try:
                # Проверка прав доступа
                session_key = request.headers.get("X-Session-Key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="Session key required")
                
                telegram_id = await self.access_service.validate_session(session_key)
                if not telegram_id:
                    raise HTTPException(status_code=401, detail="Invalid session")
                
                if not await self.db_api.is_admin(telegram_id):
                    raise HTTPException(status_code=403, detail="Admin access required")
                
                status = await self.db_api.get_migration_status()
                return status
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting migration status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/migrations/apply")
        async def apply_migrations(request: Request):
            """Применить все ожидающие миграции"""
            try:
                # Проверка прав доступа
                session_key = request.headers.get("X-Session-Key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="Session key required")
                
                telegram_id = await self.access_service.validate_session(session_key)
                if not telegram_id:
                    raise HTTPException(status_code=401, detail="Invalid session")
                
                if not await self.db_api.is_admin(telegram_id):
                    raise HTTPException(status_code=403, detail="Admin access required")
                
                results = await self.db_api.apply_all_migrations(applied_by=str(telegram_id))
                
                # Проверяем результаты
                success_count = sum(1 for r in results if r.get("success"))
                failed_count = len(results) - success_count
                
                return {
                    "success": failed_count == 0,
                    "total": len(results),
                    "successful": success_count,
                    "failed": failed_count,
                    "results": results
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error applying migrations: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/migrations/apply/{migration_version}")
        async def apply_single_migration(migration_version: str, request: Request):
            """Применить конкретную миграцию"""
            try:
                # Проверка прав доступа
                session_key = request.headers.get("X-Session-Key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="Session key required")
                
                telegram_id = await self.access_service.validate_session(session_key)
                if not telegram_id:
                    raise HTTPException(status_code=401, detail="Invalid session")
                
                if not await self.db_api.is_admin(telegram_id):
                    raise HTTPException(status_code=403, detail="Admin access required")
                
                result = await self.db_api.apply_single_migration(
                    migration_version, 
                    applied_by=str(telegram_id)
                )
                
                return result
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error applying migration {migration_version}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Настройки приватного канала
        @self.app.get("/api/settings/bot/private-channel")
        async def get_private_channel_settings():
            """Получение настроек приватного канала"""
            try:
                settings = await self.db_api.get_private_channel_settings()
                return settings
            except Exception as e:
                logger.error(f"Error getting private channel settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/bot/private-channel")
        async def save_private_channel_settings(channel_data: dict):
            """Сохранение настроек приватного канала"""
            try:
                channel_id = channel_data.get('channel_id')
                channel_invite_link = channel_data.get('channel_invite_link')
                
                if not channel_id and not channel_invite_link:
                    raise HTTPException(status_code=400, detail="Необходимо указать либо ID канала, либо пригласительную ссылку")
                
                success = await self.db_api.save_private_channel_settings(channel_id, channel_invite_link)
                return {"success": success}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error saving private channel settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/bot/test-private-channel")
        async def test_private_channel(channel_data: dict):
            """Тестирование приватного канала"""
            try:
                channel_id = channel_data.get('channel_id')
                channel_invite_link = channel_data.get('channel_invite_link')
                
                if not channel_id and not channel_invite_link:
                    raise HTTPException(status_code=400, detail="Необходимо указать либо ID канала, либо пригласительную ссылку для тестирования")
                
                # Проверяем, запущен ли бот
                bot_status = await self.db_api.get_bot_status()
                if not bot_status.get('is_running', False):
                    raise HTTPException(status_code=400, detail="Бот должен быть запущен для тестирования канала")
                
                success = await self.db_api.test_private_channel(channel_id, channel_invite_link)
                return {"success": success}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error testing private channel: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # ==================== Notification Preferences ====================
        
        @self.app.get("/api/notification-preferences")
        async def get_notification_preferences():
            """Получение всех настроек уведомлений"""
            try:
                preferences = await self.db_api.get_notification_preferences()
                return {"success": True, "preferences": preferences}
            except Exception as e:
                logger.error(f"Error getting notification preferences: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/notification-preferences/{telegram_id}")
        async def get_notification_preference(telegram_id: int):
            """Получение настроек уведомлений конкретного пользователя"""
            try:
                preference = await self.db_api.get_notification_preference(telegram_id)
                if preference:
                    return {"success": True, "preference": preference}
                else:
                    raise HTTPException(status_code=404, detail="Preference not found")
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting notification preference: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/notification-preferences/{telegram_id}")
        async def update_notification_preference(telegram_id: int, preference_data: dict):
            """Обновление настроек уведомлений пользователя"""
            try:
                receive_in_bot = preference_data.get('receive_in_bot', True)
                receive_in_channel = preference_data.get('receive_in_channel', False)
                
                success = await self.db_api.update_notification_preference(
                    telegram_id, receive_in_bot, receive_in_channel
                )
                
                if success:
                    return {"success": True, "message": "Preferences updated"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to update preferences")
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating notification preference: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/notification-recipients")
        async def get_notification_recipients(notification_type: str = "common"):
            """Получение списка получателей уведомлений с учетом настроек"""
            try:
                recipients = await self.db_api.get_notification_recipients(notification_type)
                return {"success": True, "recipients": recipients}
            except Exception as e:
                logger.error(f"Error getting notification recipients: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/private-channel")
        async def get_private_channel_settings_endpoint():
            """Получение настроек приватного канала (alias для совместимости)"""
            try:
                settings = await self.db_api.get_private_channel_settings()
                return settings
            except Exception as e:
                logger.error(f"Error getting private channel settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/private-channel")
        async def save_private_channel_settings_endpoint(channel_data: dict):
            """Сохранение настроек приватного канала (alias для совместимости)"""
            try:
                channel_id = channel_data.get('channel_id')
                channel_invite_link = channel_data.get('channel_invite_link')
                
                if not channel_id and not channel_invite_link:
                    raise HTTPException(status_code=400, detail="Необходимо указать либо ID канала, либо пригласительную ссылку")
                
                success = await self.db_api.save_private_channel_settings(channel_id, channel_invite_link)
                return {"success": success}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error saving private channel settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/bots/active/token")
        async def get_active_bot_token(request: Request):
            """Получение токена активного бота (только для админов)"""
            try:
                # Проверка прав доступа
                session_key = request.headers.get("x-session-key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="Session key required")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                session_result = await access_service.validate_session(session_key)
                
                if not session_result.get("valid"):
                    raise HTTPException(status_code=403, detail="Access denied")
                
                # Получаем активного бота
                active_bot = await self.db_api.get_active_bot()
                if not active_bot:
                    raise HTTPException(status_code=404, detail="No active bot found")
                
                return {
                    "success": True,
                    "bot_token": active_bot.get("bot_token"),
                    "bot_name": active_bot.get("bot_name"),
                    "bot_id": active_bot.get("id")
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting active bot token: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/bot/get-channel-id")
        async def get_channel_id(channel_data: dict):
            """Получение ID канала из username или пригласительной ссылки"""
            try:
                username = channel_data.get('username')
                invite_link = channel_data.get('invite_link')
                
                if not username and not invite_link:
                    raise HTTPException(status_code=400, detail="Необходимо указать либо username канала, либо пригласительную ссылку")
                
                channel_id = None
                error_messages = []
                
                if username:
                    # Убираем @ если есть
                    username = username.lstrip('@')
                    logger.info(f"Attempting to get channel ID from username: @{username}")
                    channel_id = await self.db_api.get_channel_id_from_username(username)
                    if not channel_id:
                        error_messages.append(f"Не удалось получить ID из username @{username}")
                
                if not channel_id and invite_link:
                    logger.info(f"Attempting to get channel ID from invite link: {invite_link}")
                    channel_id = await self.db_api.get_channel_id_from_invite_link(invite_link)
                    if not channel_id:
                        error_messages.append(f"Не удалось получить ID из пригласительной ссылки")
                
                if channel_id:
                    return {
                        "success": True,
                        "channel_id": channel_id,
                        "message": f"✅ ID канала получен: {channel_id}",
                        "source": "username" if username and not invite_link else "invite_link"
                    }
                else:
                    detailed_message = "❌ Не удалось получить ID канала.\n\n"
                    detailed_message += "Возможные причины:\n"
                    detailed_message += "1. Бот не добавлен в канал как администратор\n"
                    detailed_message += "2. Пригласительная ссылка недействительна или истекла\n"
                    detailed_message += "3. Username канала указан неверно\n"
                    detailed_message += "4. Канал не существует или недоступен\n\n"
                    detailed_message += "Решение:\n"
                    detailed_message += "1. Добавьте бота в канал как администратора\n"
                    detailed_message += "2. Убедитесь, что бот имеет права на отправку сообщений\n"
                    detailed_message += "3. Проверьте правильность username или пригласительной ссылки\n"
                    detailed_message += "4. Попробуйте создать новую пригласительную ссылку"
                    
                    return {
                        "success": False,
                        "message": detailed_message,
                        "errors": error_messages
                    }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting channel ID: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Настройки - система
        @self.app.get("/api/settings/pagination")
        async def get_pagination_settings(request: Request):
            """Получение настроек пагинации"""
            try:
                # Проверка доступа через сессию
                session_key = request.headers.get("x-session-key")
                if not session_key:
                    logger.warning("GET /api/settings/pagination: No session key provided")
                    raise HTTPException(status_code=401, detail="Session key required")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                session_result = await access_service.validate_session(session_key)
                
                if not session_result.get("valid"):
                    logger.warning(f"GET /api/settings/pagination: Invalid session - {session_result}")
                    raise HTTPException(status_code=403, detail="Access denied")
                
                admin_data = session_result.get("admin", {})
                telegram_id = admin_data.get("telegram_id")
                if not telegram_id:
                    logger.warning(f"GET /api/settings/pagination: Admin ID not found in session - {admin_data}")
                    raise HTTPException(status_code=403, detail="Admin ID not found in session")
                
                # Проверяем, что пользователь является админом
                is_admin = await self.db_api.is_admin(telegram_id)
                if not is_admin:
                    logger.warning(f"GET /api/settings/pagination: User {telegram_id} is not admin")
                    raise HTTPException(status_code=403, detail="Access denied. Admin only.")
                
                settings = await self.db_api.get_pagination_settings()
                return {"success": True, "settings": settings}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting pagination settings: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/pagination")
        async def update_pagination_settings(request: Request):
            """Обновление настроек пагинации"""
            try:
                # Проверка доступа через сессию
                session_key = request.headers.get("x-session-key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="Session key required")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                session_result = await access_service.validate_session(session_key)
                
                if not session_result.get("valid"):
                    raise HTTPException(status_code=403, detail="Access denied")
                
                admin_data = session_result.get("admin", {})
                telegram_id = admin_data.get("telegram_id")
                if not telegram_id:
                    raise HTTPException(status_code=403, detail="Admin ID not found in session")
                
                # Проверяем, что пользователь является админом
                is_admin = await self.db_api.is_admin(telegram_id)
                if not is_admin:
                    raise HTTPException(status_code=403, detail="Access denied. Admin only.")
                
                data = await request.json()
                categories_per_page = data.get("categories_per_page")
                content_per_page = data.get("content_per_page")
                favorites_per_page = data.get("favorites_per_page")
                
                # Валидация
                if categories_per_page is not None and (categories_per_page < 1 or categories_per_page > 50):
                    raise HTTPException(status_code=400, detail="categories_per_page must be between 1 and 50")
                if content_per_page is not None and (content_per_page < 1 or content_per_page > 50):
                    raise HTTPException(status_code=400, detail="content_per_page must be between 1 and 50")
                if favorites_per_page is not None and (favorites_per_page < 1 or favorites_per_page > 50):
                    raise HTTPException(status_code=400, detail="favorites_per_page must be between 1 and 50")
                
                success = await self.db_api.update_pagination_settings(
                    categories_per_page=categories_per_page,
                    content_per_page=content_per_page,
                    favorites_per_page=favorites_per_page
                )
                
                if success:
                    return {"success": True, "message": "Настройки пагинации обновлены"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to update pagination settings")
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating pagination settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/system")
        async def get_system_settings():
            """Получение системных настроек"""
            try:
                settings = await self.db_api.get_system_settings()
                return settings
            except Exception as e:
                logger.error(f"Error getting system settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/system")
        async def save_system_settings(settings: dict):
            """Сохранение системных настроек"""
            try:
                success = await self.db_api.save_system_settings(settings)
                # Обновляем режим разработки в памяти при изменении
                if "development_mode" in settings:
                    self.development_mode = settings.get("development_mode", False)
                    if self.development_mode:
                        logger.setLevel(logging.DEBUG)
                        logger.info("🔧 Режим разработки ВКЛЮЧЕН")
                    else:
                        logger.setLevel(logging.INFO)
                        logger.info("🔧 Режим разработки ВЫКЛЮЧЕН")
                return {"success": success}
            except Exception as e:
                logger.error(f"Error saving system settings: {e}")
                if self.development_mode:
                    import traceback
                    raise HTTPException(
                        status_code=500,
                        detail={
                            "error": str(e),
                            "traceback": traceback.format_exc(),
                            "type": type(e).__name__
                        }
                    )
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/system/dev-mode")
        async def get_dev_mode_status():
            """Получение статуса режима разработки"""
            try:
                return {
                    "development_mode": self.development_mode,
                    "log_level": logging.getLevelName(logger.level)
                }
            except Exception as e:
                logger.error(f"Error getting dev mode status: {e}")
                return {"development_mode": False, "log_level": "INFO"}

        @self.app.post("/api/settings/system/clear-cache")
        async def clear_cache():
            """Очистка кэша"""
            try:
                success = await self.db_api.clear_cache()
                return {"success": success}
            except Exception as e:
                logger.error(f"Error clearing cache: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/settings/system/export")
        async def export_data():
            """Экспорт данных"""
            try:
                data = await self.db_api.export_data()
                return data
            except Exception as e:
                logger.error(f"Error exporting data: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/system/import")
        async def import_data():
            """Импорт данных"""
            try:
                # Здесь будет обработка загруженного файла
                success = True
                return {"success": success}
            except Exception as e:
                logger.error(f"Error importing data: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/settings/system/reset")
        async def reset_system():
            """Сброс системы"""
            try:
                success = await self.db_api.reset_system()
                return {"success": success}
            except Exception as e:
                logger.error(f"Error resetting system: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/system/clear-database")
        async def clear_database_completely():
            """Полная очистка базы данных (только для суперадминов)"""
            try:
                success = await self.db_api.clear_database_completely()
                return {"success": success}
            except Exception as e:
                logger.error(f"Error clearing database completely: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # API для управления конфигурацией
        @self.app.get("/api/settings/config/info")
        async def get_config_info():
            """Получение информации о конфигурации системы"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                info = await config_service.get_system_info()
                return info
            except Exception as e:
                logger.error(f"Error getting config info: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/config/token")
        async def get_bot_token():
            """Получение токена бота"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                token = await config_service.get_bot_token()
                if token:
                    # Скрываем часть токена для безопасности
                    masked_token = token[:10] + "..." + token[-4:] if len(token) > 14 else "***"
                    return {"token": masked_token, "configured": True}
                else:
                    return {"token": None, "configured": False}
            except Exception as e:
                logger.error(f"Error getting bot token: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/config/token")
        async def save_bot_token(request: dict):
            """Сохранение токена бота"""
            try:
                token = request.get("token", "").strip()
                if not token:
                    raise HTTPException(status_code=400, detail="Token is required")
                
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                # Валидация токена
                if not await config_service.validate_bot_token(token):
                    raise HTTPException(status_code=400, detail="Invalid token format")
                
                success = await config_service.save_bot_token(token)
                if success:
                    return {"success": True, "message": "Token saved successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to save token")
                    
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error saving bot token: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/config/admins")
        async def get_config_admins():
            """Получение списка админов из конфигурации"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                admin_ids = await config_service.get_admin_ids()
                return {"admin_ids": admin_ids}
            except Exception as e:
                logger.error(f"Error getting config admins: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/config/migrate")
        async def migrate_config():
            """Принудительная миграция конфигурации из .env в БД"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                # Принудительно запускаем миграцию
                await config_service._migrate_from_env()
                
                return {"success": True, "message": "Migration completed successfully"}
            except Exception as e:
                logger.error(f"Error during migration: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # API для авторизации
        @self.app.post("/api/auth/login")
        async def login_admin(request_data: dict, request: Request):
            """Авторизация администратора"""
            try:
                telegram_id = request_data.get("telegram_id")
                password = request_data.get("password")  # Опционально, для входа через Telegram ID
                
                if not telegram_id:
                    raise HTTPException(status_code=400, detail="Telegram ID required")
                try:
                    telegram_id = int(telegram_id)
                except (TypeError, ValueError):
                    raise HTTPException(status_code=400, detail="Telegram ID must be a number")
                
                # Получаем IP адрес клиента
                client_ip = request.client.host if hasattr(request, 'client') else "unknown"
                user_agent = request.headers.get("user-agent", "")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                result = await access_service.authenticate_admin(telegram_id, client_ip, user_agent, password=password)
                
                if result["success"]:
                    return result
                else:
                    raise HTTPException(status_code=401, detail=result["message"])
                    
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error during admin login: {e}")
                raise HTTPException(status_code=500, detail="Internal server error")
        
        @self.app.post("/api/auth/register")
        async def register_super_admin(request_data: dict, request: Request):
            """Регистрация первого суперадмина"""
            try:
                from aiogram import Bot
                from aiogram.exceptions import TelegramBadRequest
                
                # Проверяем, что нет суперадмина
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                needs_setup = await access_service.needs_initial_setup()
                
                if not needs_setup:
                    raise HTTPException(
                        status_code=400, 
                        detail="Регистрация недоступна. Суперадмин уже существует."
                    )
                
                # Получаем данные из запроса
                telegram_id = request_data.get("telegram_id")
                bot_token = request_data.get("bot_token", "").strip()
                password = request_data.get("password", "").strip()
                password_confirm = request_data.get("password_confirm", "").strip()
                
                # Валидация входных данных
                if not telegram_id:
                    raise HTTPException(status_code=400, detail="Telegram ID required")
                try:
                    telegram_id = int(telegram_id)
                except (TypeError, ValueError):
                    raise HTTPException(status_code=400, detail="Telegram ID must be a number")
                
                if not bot_token:
                    raise HTTPException(status_code=400, detail="Bot token required")
                
                if not password:
                    raise HTTPException(status_code=400, detail="Password required")
                
                if password != password_confirm:
                    raise HTTPException(status_code=400, detail="Passwords do not match")
                
                # Валидация силы пароля
                is_valid, error_message = validate_password_strength(password)
                if not is_valid:
                    raise HTTPException(status_code=400, detail=error_message)
                
                # Валидация токена бота через Telegram API
                try:
                    bot = Bot(token=bot_token)
                    bot_info = await bot.get_me()
                    bot_username = bot_info.username
                    bot_name = bot_info.first_name or bot_username or "Bot"
                    await bot.session.close()
                except TelegramBadRequest as e:
                    raise HTTPException(status_code=400, detail=f"Invalid bot token: {str(e)}")
                except Exception as e:
                    logger.error(f"Error validating bot token: {e}")
                    raise HTTPException(status_code=500, detail="Error validating bot token")
                
                # Хэшируем пароль
                password_hash = hash_password(password)
                
                # Создаем суперадмина
                async with self.db_api.db_service.get_session() as session:
                    from sqlalchemy import select
                    from ..database.models import Admin
                    
                    # Проверяем, что нет суперадмина
                    super_admin_check = await session.execute(
                        select(Admin).where(Admin.is_super_admin == True)
                    )
                    existing_super = super_admin_check.scalar_one_or_none()
                    
                    if existing_super:
                        raise HTTPException(
                            status_code=400,
                            detail="Суперадмин уже существует"
                        )
                    
                    # Создаем суперадмина
                    super_admin = Admin(
                        telegram_id=telegram_id,
                        username="",
                        first_name="Super Admin",
                        last_name="",
                        is_bot=False,
                        language_code="ru",
                        is_premium=False,
                        role="super_admin",
                        is_super_admin=True,
                        is_active=True,
                        password_hash=password_hash,
                        permissions=None,  # Суперадмин имеет все права
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow()
                    )
                    session.add(super_admin)
                    await session.commit()
                    await session.refresh(super_admin)
                
                # Создаем бота
                bot_instance = await self.db_api.create_bot(
                    bot_token=bot_token,
                    bot_name=bot_name,
                    bot_username=bot_username
                )
                
                if not bot_instance:
                    raise HTTPException(status_code=500, detail="Failed to create bot instance")
                
                # Активируем бота
                await self.db_api.activate_bot(bot_instance["id"])
                
                # Создаем сессию для автоматического входа
                client_ip = request.client.host if hasattr(request, 'client') else "unknown"
                user_agent = request.headers.get("user-agent", "")
                
                auth_result = await access_service.authenticate_admin(
                    telegram_id, 
                    client_ip, 
                    user_agent,
                    password=None  # Не проверяем пароль, так как это регистрация
                )
                
                if not auth_result["success"]:
                    # Если не удалось создать сессию, все равно возвращаем успех регистрации
                    logger.warning(f"Registration successful but session creation failed: {auth_result.get('message')}")
                    return {
                        "success": True,
                        "message": "Registration successful. Please login.",
                        "bot_username": bot_username
                    }
                
                logger.info(f"✅ Super admin {telegram_id} registered successfully")
                
                return {
                    "success": True,
                    "message": "Registration successful",
                    "session_key": auth_result.get("session_key"),
                    "admin": auth_result.get("admin"),
                    "bot_username": bot_username
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error during registration: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")
        
        @self.app.post("/api/auth/logout")
        async def logout_admin(request_data: dict):
            """Выход администратора"""
            try:
                session_key = request_data.get("session_key")
                if not session_key:
                    raise HTTPException(status_code=400, detail="Session key required")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                success = await access_service.logout_admin(session_key)
                return {"success": success}
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error during admin logout: {e}")
                raise HTTPException(status_code=500, detail="Internal server error")
        
        @self.app.post("/api/auth/telegram-widget")
        async def login_with_telegram_widget(request_data: dict, request: Request):
            """Авторизация через Telegram Widget"""
            import hashlib
            import hmac
            from datetime import datetime
            
            try:
                # Получаем активного бота для проверки подписи
                active_bot = await self.db_api.get_active_bot()
                if not active_bot or not active_bot.get("bot_token"):
                    raise HTTPException(status_code=500, detail="Active bot not configured")
                
                bot_token = active_bot["bot_token"]
                
                # Извлекаем данные от Telegram
                auth_data = request_data.copy()
                received_hash = auth_data.pop('hash', None)
                
                if not received_hash:
                    raise HTTPException(status_code=400, detail="Missing hash parameter")
                
                # Проверяем время авторизации (не старше 1 дня)
                auth_date = auth_data.get('auth_date')
                if auth_date:
                    try:
                        auth_timestamp = int(auth_date)
                        current_timestamp = int(datetime.utcnow().timestamp())
                        if current_timestamp - auth_timestamp > 86400:  # 24 часа
                            raise HTTPException(status_code=401, detail="Authorization data is too old")
                    except (ValueError, TypeError):
                        raise HTTPException(status_code=400, detail="Invalid auth_date")
                
                # Создаем строку для проверки подписи согласно документации Telegram
                # Формат: 'auth_date=<auth_date>\nfirst_name=<first_name>\nid=<id>\nusername=<username>'
                # Поля должны быть отсортированы в алфавитном порядке, только непустые значения
                data_check_parts = []
                for key in sorted(auth_data.keys()):
                    value = auth_data[key]
                    # Включаем только непустые значения (согласно документации)
                    if value is not None and value != '':
                        data_check_parts.append(f"{key}={value}")
                
                data_check_string = '\n'.join(data_check_parts)
                
                # Вычисляем hash для проверки
                # secret_key = SHA256(bot_token)
                secret_key = hashlib.sha256(bot_token.encode()).digest()
                # calculated_hash = hex(HMAC_SHA256(data_check_string, secret_key))
                calculated_hash = hmac.new(
                    secret_key, 
                    data_check_string.encode('utf-8'), 
                    hashlib.sha256
                ).hexdigest()
                
                # Проверяем подпись
                if calculated_hash != received_hash:
                    logger.warning(f"Invalid Telegram Widget signature for user {auth_data.get('id')}. Expected: {calculated_hash}, Received: {received_hash}")
                    logger.debug(f"Data check string: {repr(data_check_string)}")
                    raise HTTPException(status_code=401, detail="Invalid authentication data")
                
                # Подпись валидна, извлекаем telegram_id
                telegram_id = int(auth_data['id'])
                
                # Проверяем, что пользователь - администратор
                is_admin = await self.db_api.is_admin(telegram_id)
                if not is_admin:
                    logger.warning(f"Non-admin user {telegram_id} attempted to login via Telegram Widget")
                    raise HTTPException(status_code=403, detail="Access denied. Only administrators can login.")
                
                # Получаем информацию об администраторе
                admin_info = await self.db_api.get_admin_by_telegram_id(telegram_id)
                
                # Создаем сессию
                client_ip = request.client.host if hasattr(request, 'client') else "unknown"
                user_agent = request.headers.get("user-agent", "")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                result = await access_service.authenticate_admin(telegram_id, client_ip, user_agent)
                
                if result["success"]:
                    logger.info(f"✅ Admin {telegram_id} logged in via Telegram Widget from {client_ip}")
                    return result
                else:
                    raise HTTPException(status_code=401, detail=result.get("message", "Authentication failed"))
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error during Telegram Widget login: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail="Internal server error")
        
        @self.app.post("/api/auth/validate-session")
        async def validate_session(request_data: dict):
            """Валидация сессии"""
            try:
                session_key = request_data.get("session_key")
                if not session_key:
                    return {"valid": False, "reason": "no_session_key"}
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                result = await access_service.validate_session(session_key)
                
                return result
                
            except Exception as e:
                logger.error(f"Error validating session: {e}")
                return {"valid": False, "reason": "error"}
        
        @self.app.get("/api/auth/check")
        async def check_auth(request: Request):
            """Проверка авторизации"""
            try:
                # Получаем IP адрес клиента
                client_ip = request.client.host if hasattr(request, 'client') else "unknown"
                user_agent = request.headers.get("user-agent", "")
                
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                result = await access_service.check_admin_access(client_ip, user_agent)
                return result
                
            except Exception as e:
                logger.error(f"Error checking auth: {e}")
                raise HTTPException(status_code=500, detail="Internal server error")
        
        # ==================== Notification System ====================
        
        async def send_notification_to_user(self, bot_token: str, telegram_id: int, message: str):
            """
            Отправка индивидуального уведомления конкретному пользователю с учетом его настроек.
            Используется для уведомлений о действиях пользователя (загрузка файлов, создание контента и т.д.)
            """
            try:
                from aiogram.client.default import DefaultBotProperties
                from aiogram.enums import ParseMode
                
                # Получаем настройки пользователя
                preference = await self.db_api.get_notification_preference(telegram_id)
                receive_in_bot = preference.get("receive_in_bot", True)
                receive_in_channel = preference.get("receive_in_channel", False)
                
                sent = False
                
                # Отправляем в бот, если включено
                if receive_in_bot:
                    temp_bot = Bot(
                        token=bot_token,
                        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
                    )
                    
                    try:
                        await temp_bot.send_message(
                            chat_id=telegram_id,
                            text=message,
                            parse_mode=ParseMode.HTML
                        )
                        logger.info(f"Individual notification sent to user {telegram_id} in bot")
                        sent = True
                    except Exception as e:
                        logger.warning(f"Failed to send individual bot notification to user {telegram_id}: {e}")
                    finally:
                        await temp_bot.session.close()
                
                # Отправляем в канал, если включено
                if receive_in_channel:
                    channel_sent = await self.send_notification_to_channel(bot_token, message)
                    if channel_sent:
                        sent = True
                        logger.info(f"Individual notification sent to user {telegram_id} in channel")
                
                return sent
                    
            except Exception as e:
                logger.error(f"Error sending individual notification: {e}")
                return False
        
        async def send_notification_to_all_admins_and_editors(self, bot_token: str, message: str):
            """
            Отправка общих уведомлений всем админам и редакторам.
            Используется для системных событий (запуск бота, изменение настроек, добавление ботов и т.д.)
            """
            try:
                from aiogram.client.default import DefaultBotProperties
                from aiogram.enums import ParseMode
                
                # Получаем список всех активных админов
                admins = await self.db_api.get_admins(include_inactive=False)
                # Получаем список всех активных редакторов
                editors = await self.db_api.get_editors(include_inactive=False)
                
                # Объединяем списки, избегая дубликатов по telegram_id
                all_recipients = {}
                for admin in admins:
                    telegram_id = admin.get("telegram_id")
                    if telegram_id:
                        all_recipients[telegram_id] = admin
                
                for editor in editors:
                    telegram_id = editor.get("telegram_id")
                    if telegram_id and telegram_id not in all_recipients:
                        all_recipients[telegram_id] = editor
                
                if not all_recipients:
                    logger.warning("No active admins or editors found for notification")
                    return 0
                
                # Создаём бота для отправки уведомлений
                temp_bot = Bot(
                    token=bot_token,
                    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
                )
                
                try:
                    sent_count = 0
                    for telegram_id in all_recipients.keys():
                        try:
                            await temp_bot.send_message(
                                chat_id=telegram_id,
                                text=message,
                                parse_mode=ParseMode.HTML
                            )
                            sent_count += 1
                        except Exception as e:
                            logger.warning(f"Failed to send notification to {telegram_id}: {e}")
                    
                    logger.info(f"Common notification sent to {sent_count} admins and editors")
                    return sent_count
                finally:
                    await temp_bot.session.close()
                    
            except Exception as e:
                logger.error(f"Error sending common notification: {e}")
                return 0
        
        async def send_notification_to_admins(self, bot_token: str, message: str):
            """
            Отправка уведомления всем активным админам (только админам, без редакторов).
            Используется для административных уведомлений (изменение настроек бота, управление пользователями и т.д.)
            """
            try:
                from aiogram.client.default import DefaultBotProperties
                from aiogram.enums import ParseMode
                
                # Получаем список всех активных админов
                admins = await self.db_api.get_admins(include_inactive=False)
                
                if not admins:
                    logger.warning("No active admins found for notification")
                    return 0
                
                # Создаём бота для отправки уведомлений
                temp_bot = Bot(
                    token=bot_token,
                    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
                )
                
                try:
                    # Отправляем уведомление каждому админу
                    sent_count = 0
                    for admin in admins:
                        try:
                            telegram_id = admin.get("telegram_id")
                            if telegram_id:
                                await temp_bot.send_message(
                                    chat_id=telegram_id,
                                    text=message,
                                    parse_mode=ParseMode.HTML
                                )
                                sent_count += 1
                        except Exception as e:
                            logger.warning(f"Failed to send notification to admin {admin.get('telegram_id')}: {e}")
                    
                    logger.info(f"Admin notification sent to {sent_count} admins")
                    return sent_count
                finally:
                    await temp_bot.session.close()
                    
            except Exception as e:
                logger.error(f"Error sending notification to admins: {e}")
                return 0
        
        # ==================== Bot Management Endpoints ====================
        
        @self.app.get("/api/bots")
        async def get_all_bots():
            """Получение списка всех ботов"""
            try:
                bots = await self.db_api.get_all_bots()
                return {"success": True, "bots": bots}
            except Exception as e:
                logger.error(f"Error getting bots: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/bots/{bot_id}")
        async def get_bot(bot_id: int):
            """Получение бота по ID"""
            try:
                bot = await self.db_api.get_bot_by_id(bot_id)
                if not bot:
                    raise HTTPException(status_code=404, detail="Bot not found")
                return {"success": True, "bot": bot}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting bot {bot_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/bots")
        async def create_bot(bot_data: BotInstanceCreate):
            """Создание нового бота с автоматическим получением username"""
            try:
                from aiogram import Bot
                from aiogram.client.default import DefaultBotProperties
                from aiogram.enums import ParseMode
                
                # Сначала получаем username из Telegram API
                bot_username = bot_data.bot_username
                try:
                    temp_bot = Bot(
                        token=bot_data.bot_token,
                        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
                    )
                    try:
                        bot_info = await temp_bot.get_me()
                        bot_username = bot_info.username
                        logger.info(f"Bot username obtained automatically: @{bot_username}")
                    finally:
                        await temp_bot.session.close()
                except Exception as e:
                    logger.warning(f"Could not get bot username automatically: {e}")
                    # Продолжаем создание бота без username, он может быть получен позже при тесте
                
                # Создаём бота с полученным username
                bot = await self.db_api.create_bot(
                    bot_token=bot_data.bot_token,
                    bot_name=bot_data.bot_name,
                    bot_username=bot_username
                )
                if not bot:
                    raise HTTPException(status_code=400, detail="Bot with this token already exists")
                return {"success": True, "bot": bot}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error creating bot: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/bots/{bot_id}")
        async def update_bot(bot_id: int, bot_data: BotInstanceUpdate):
            """Обновление бота"""
            try:
                bot = await self.db_api.update_bot(
                    bot_id=bot_id,
                    bot_name=bot_data.bot_name,
                    bot_username=bot_data.bot_username
                )
                if not bot:
                    raise HTTPException(status_code=404, detail="Bot not found")
                return {"success": True, "bot": bot}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating bot {bot_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/bots/{bot_id}/activate")
        async def activate_bot(bot_id: int):
            """Активация бота (деактивирует остальных)"""
            try:
                success = await self.db_api.activate_bot(bot_id)
                if not success:
                    raise HTTPException(status_code=404, detail="Bot not found")
                return {"success": True, "message": "Bot activated successfully"}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error activating bot {bot_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/bots/{bot_id}")
        async def delete_bot(bot_id: int):
            """Удаление бота"""
            try:
                success = await self.db_api.delete_bot(bot_id)
                if not success:
                    raise HTTPException(status_code=400, detail="Cannot delete active bot or bot not found")
                return {"success": True, "message": "Bot deleted successfully"}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting bot {bot_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/bots/{bot_id}/info")
        async def get_bot_info_from_telegram(bot_id: int):
            """Получение информации о боте из Telegram API (getMe)"""
            try:
                from aiogram import Bot
                from aiogram.client.default import DefaultBotProperties
                from aiogram.enums import ParseMode
                
                bot_data = await self.db_api.get_bot_by_id(bot_id)
                if not bot_data:
                    raise HTTPException(status_code=404, detail="Bot not found")
                
                temp_bot = Bot(
                    token=bot_data["bot_token"],
                    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
                )
                
                try:
                    bot_info = await temp_bot.get_me()
                    
                    # Отправляем общее уведомление всем админам и редакторам при успешном получении username
                    if bot_info.username:
                        bot_name = bot_data.get("bot_name", "Бот")
                        notification_message = (
                            f"🔍 <b>Получен username бота</b>\n\n"
                            f"<b>Бот:</b> {bot_name}\n"
                            f"<b>Username:</b> @{bot_info.username}\n"
                            f"<b>ID:</b> {bot_info.id}\n"
                            f"<b>Имя:</b> {bot_info.first_name}\n\n"
                            f"Username получен при редактировании бота в админ-панели."
                        )
                        # Отправляем общее уведомление в фоне (не блокируем ответ)
                        try:
                            import asyncio
                            loop = asyncio.get_event_loop()
                            loop.create_task(self.send_notification_to_all_admins_and_editors(bot_data["bot_token"], notification_message))
                        except Exception as e:
                            logger.warning(f"Failed to schedule notification: {e}")
                    
                    return {
                        "success": True,
                        "bot_info": {
                            "id": bot_info.id,
                            "is_bot": bot_info.is_bot,
                            "first_name": bot_info.first_name,
                            "username": bot_info.username,
                            "can_join_groups": bot_info.can_join_groups,
                            "can_read_all_group_messages": bot_info.can_read_all_group_messages,
                            "supports_inline_queries": bot_info.supports_inline_queries
                        }
                    }
                finally:
                    await temp_bot.session.close()
                    
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting bot info from Telegram: {e}")
                raise HTTPException(status_code=400, detail=f"Invalid bot token: {str(e)}")
        
        @self.app.post("/api/bots/test-token")
        async def test_bot_token(token_data: dict):
            """Тестирование токена бота без создания записи (получение username)"""
            try:
                from aiogram import Bot
                from aiogram.client.default import DefaultBotProperties
                from aiogram.enums import ParseMode
                
                bot_token = token_data.get("token")
                if not bot_token:
                    raise HTTPException(status_code=400, detail="Token required")
                
                temp_bot = Bot(
                    token=bot_token,
                    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
                )
                
                try:
                    bot_info = await temp_bot.get_me()
                    
                    # Отправляем общее уведомление всем админам и редакторам при успешном получении username
                    if bot_info.username:
                        notification_message = (
                            f"🔍 <b>Получен username бота</b>\n\n"
                            f"<b>Бот:</b> @{bot_info.username}\n"
                            f"<b>ID:</b> {bot_info.id}\n"
                            f"<b>Имя:</b> {bot_info.first_name}\n\n"
                            f"Username получен при тестировании токена в админ-панели."
                        )
                        # Отправляем общее уведомление в фоне (не блокируем ответ)
                        try:
                            import asyncio
                            loop = asyncio.get_event_loop()
                            loop.create_task(self.send_notification_to_all_admins_and_editors(bot_token, notification_message))
                        except Exception as e:
                            logger.warning(f"Failed to schedule notification: {e}")
                    
                    return {
                        "success": True,
                        "bot_info": {
                            "id": bot_info.id,
                            "is_bot": bot_info.is_bot,
                            "first_name": bot_info.first_name,
                            "username": bot_info.username,
                            "can_join_groups": bot_info.can_join_groups,
                            "can_read_all_group_messages": bot_info.can_read_all_group_messages,
                            "supports_inline_queries": bot_info.supports_inline_queries
                        }
                    }
                finally:
                    await temp_bot.session.close()
                    
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error testing bot token: {e}")
                raise HTTPException(status_code=400, detail=f"Invalid bot token: {str(e)}")
        
        @self.app.post("/api/bots/{bot_id}/test")
        async def test_bot(bot_id: int, test_data: dict):
            """Тестирование бота (getMe + отправка сообщения)"""
            try:
                from aiogram import Bot
                from aiogram.client.default import DefaultBotProperties
                from aiogram.enums import ParseMode
                
                admin_id = test_data.get("admin_id")
                if not admin_id:
                    raise HTTPException(status_code=400, detail="admin_id required")
                
                bot_data = await self.db_api.get_bot_by_id(bot_id)
                if not bot_data:
                    raise HTTPException(status_code=404, detail="Bot not found")
                
                temp_bot = Bot(
                    token=bot_data["bot_token"],
                    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
                )
                
                try:
                    bot_info = await temp_bot.get_me()
                    
                    test_message = (
                        f"🤖 <b>Тест бота успешен!</b>\n\n"
                        f"<b>Бот:</b> @{bot_info.username}\n"
                        f"<b>ID:</b> {bot_info.id}\n"
                        f"<b>Имя:</b> {bot_info.first_name}\n\n"
                        f"✅ Бот работает корректно!"
                    )
                    
                    await temp_bot.send_message(
                        chat_id=admin_id,
                        text=test_message,
                        parse_mode=ParseMode.HTML
                    )
                    
                    if bot_data["bot_username"] != bot_info.username:
                        await self.db_api.update_bot(
                            bot_id=bot_id,
                            bot_username=bot_info.username
                        )
                    
                    return {
                        "success": True,
                        "message": "Bot tested successfully",
                        "bot_info": {
                            "id": bot_info.id,
                            "username": bot_info.username,
                            "first_name": bot_info.first_name
                        }
                    }
                finally:
                    await temp_bot.session.close()
                    
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error testing bot {bot_id}: {e}")
                raise HTTPException(status_code=400, detail=f"Bot test failed: {str(e)}")
        
        @self.app.post("/api/database/clear")
        async def clear_database(request: Request, clear_data: dict):
            """
            Полная очистка базы данных (только для супер-админа и админов)
            """
            try:
                # Проверяем сессию
                session_key = request.headers.get("x-session-key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="No session key provided")
                
                # Проверяем права администратора
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                session_result = await access_service.validate_session(session_key)
                
                if not session_result.get("valid"):
                    raise HTTPException(status_code=401, detail="Invalid session")
                
                # Извлекаем admin_id из результата сессии
                admin_data = session_result.get("admin", {})
                admin_id = admin_data.get("id")
                
                if not admin_id:
                    raise HTTPException(status_code=401, detail="Admin ID not found in session")
                
                # Получаем администратора
                admin = await self.db_api.get_admin_by_id(admin_id)
                if not admin:
                    raise HTTPException(status_code=403, detail="Admin not found")
                
                # Проверяем права (только супер-админ или админ)
                if admin.get("role") not in ["super_admin", "admin"]:
                    raise HTTPException(
                        status_code=403, 
                        detail="Access denied. Only super-admins and admins can clear database."
                    )
                
                # Проверяем подтверждение
                confirmation = clear_data.get("confirmation", "")
                if confirmation != "DELETE ALL DATA":
                    raise HTTPException(
                        status_code=400, 
                        detail="Invalid confirmation. Type 'DELETE ALL DATA' to confirm."
                    )
                
                # Выполняем очистку
                keep_super_admin = clear_data.get("keep_super_admin", True)
                keep_admins = clear_data.get("keep_admins", True)
                keep_editors = clear_data.get("keep_editors", True)
                
                result = await self.db_api.clear_all_database(
                    keep_super_admin=keep_super_admin,
                    keep_admins=keep_admins,
                    keep_editors=keep_editors
                )
                
                if not result.get("success"):
                    raise HTTPException(status_code=500, detail=result.get("error", "Unknown error"))
                
                logger.info(f"Database cleared by admin {admin_id} ({admin.get('username', 'unknown')})")
                
                return {
                    "success": True,
                    "message": "Database cleared successfully",
                    "deleted_records": result.get("deleted", {}),
                    "kept_super_admin": result.get("kept_super_admin")
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error clearing database: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Error clearing database: {str(e)}")
        
        @self.app.post("/api/export/structure")
        async def export_structure(request: Request, export_data: dict):
            """
            Экспорт структуры бота
            """
            try:
                # Проверяем сессию
                session_key = request.headers.get("x-session-key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="No session key provided")
                
                # Проверяем права администратора
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                session_result = await access_service.validate_session(session_key)
                
                if not session_result.get("valid"):
                    raise HTTPException(status_code=401, detail="Invalid session")
                
                # Получаем данные администратора из сессии
                admin_data = session_result.get("admin", {})
                admin_id = admin_data.get("id")
                
                if not admin_id:
                    raise HTTPException(status_code=403, detail="Admin ID not found in session")
                
                # Получаем администратора
                admin = await self.db_api.get_admin_by_id(admin_id)
                if not admin:
                    raise HTTPException(status_code=403, detail="Admin not found")
                
                # Проверяем права (только супер-админ или админ)
                if admin.get("role") not in ["super_admin", "admin"]:
                    raise HTTPException(
                        status_code=403, 
                        detail="Access denied. Only super-admins and admins can export structure."
                    )
                
                # Получаем параметры экспорта
                include_media = export_data.get("include_media", False)
                template_name = export_data.get("template_name", "structure")
                description = export_data.get("description", "")
                
                # Экспортируем структуру
                structure_data = await self.db_api.export_structure(include_media=include_media)
                
                if not structure_data or structure_data.get("error"):
                    raise HTTPException(
                        status_code=500, 
                        detail=structure_data.get("error", "Error exporting structure")
                    )
                
                # Добавляем метаданные
                structure_data["template_name"] = template_name
                structure_data["description"] = description
                
                # Если нужен полный экспорт с медиа - скачиваем файлы
                if include_media:
                    try:
                        # Получаем токен активного бота
                        from ..services.config_service import ConfigService
                        config_service = ConfigService(self.db_api.db_service)
                        await config_service.initialize()
                        bot_token = await config_service.get_bot_token()
                        
                        if not bot_token:
                            raise HTTPException(status_code=503, detail="Bot token not configured")
                        
                        # Создаём временную папку для медиа
                        temp_dir = tempfile.mkdtemp(prefix="bot_export_")
                        media_dir = Path(temp_dir) / "media"
                        media_dir.mkdir(exist_ok=True)
                        
                        # Скачиваем медиа-файлы
                        bot = Bot(token=bot_token)
                        media_files = []
                        
                        # Собираем все File ID из контента
                        for content in structure_data.get("contents", []):
                            for media_type in ["photo", "video", "document", "audio", "voice", "video_note"]:
                                file_id = content.get(f"{media_type}_file_id")
                                if file_id:
                                    try:
                                        file_info = await bot.get_file(file_id)
                                        file_path = file_info.file_path
                                        
                                        # Скачиваем файл
                                        downloaded_file = await bot.download_file(file_path)
                                        
                                        # Сохраняем файл
                                        file_extension = Path(file_path).suffix or ".bin"
                                        file_name = f"{media_type}_{len(media_files)}{file_extension}"
                                        file_path_local = media_dir / file_name
                                        
                                        with open(file_path_local, "wb") as f:
                                            f.write(downloaded_file.read())
                                        
                                        # Обновляем путь в структуре
                                        content[f"{media_type}_file_path"] = f"media/{file_name}"
                                        media_files.append(file_name)
                                        
                                    except Exception as e:
                                        logger.warning(f"Error downloading {media_type} file {file_id}: {e}")
                                        content[f"{media_type}_file_path"] = None
                        
                        # Собираем File ID из приветственных сообщений
                        for welcome in structure_data.get("welcome_messages", []):
                            for media_type in ["photo", "video", "document"]:
                                file_id = welcome.get(f"{media_type}_file_id")
                                if file_id:
                                    try:
                                        file_info = await bot.get_file(file_id)
                                        file_path = file_info.file_path
                                        
                                        downloaded_file = await bot.download_file(file_path)
                                        
                                        file_extension = Path(file_path).suffix or ".bin"
                                        file_name = f"welcome_{media_type}_{len(media_files)}{file_extension}"
                                        file_path_local = media_dir / file_name
                                        
                                        with open(file_path_local, "wb") as f:
                                            f.write(downloaded_file.read())
                                        
                                        welcome[f"{media_type}_file_path"] = f"media/{file_name}"
                                        media_files.append(file_name)
                                        
                                    except Exception as e:
                                        logger.warning(f"Error downloading welcome {media_type} file {file_id}: {e}")
                                        welcome[f"{media_type}_file_path"] = None
                        
                        await bot.session.close()
                        
                        # Создаём ZIP-архив
                        import zipfile
                        import json
                        
                        zip_path = Path(temp_dir) / f"{template_name}.zip"
                        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
                            # Добавляем JSON структуры
                            json_str = json.dumps(structure_data, ensure_ascii=False, indent=2)
                            zipf.writestr("structure.json", json_str.encode("utf-8"))
                            
                            # Добавляем медиа-файлы
                            for file_name in media_files:
                                file_path = media_dir / file_name
                                if file_path.exists():
                                    zipf.write(file_path, f"media/{file_name}")
                        
                        # Возвращаем ZIP-файл
                        return FileResponse(
                            path=str(zip_path),
                            filename=f"{template_name}.zip",
                            media_type="application/zip"
                        )
                        
                    except Exception as e:
                        logger.error(f"Error creating full export with media: {e}", exc_info=True)
                        raise HTTPException(status_code=500, detail=f"Error exporting media: {str(e)}")
                else:
                    # Быстрый экспорт - только JSON
                    import json
                    from fastapi.responses import Response
                    
                    json_str = json.dumps(structure_data, ensure_ascii=False, indent=2)
                    return Response(
                        content=json_str.encode("utf-8"),
                        media_type="application/json",
                        headers={
                            "Content-Disposition": f'attachment; filename="{template_name}.json"'
                        }
                    )
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error exporting structure: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Error exporting structure: {str(e)}")
        
        @self.app.post("/api/import/structure")
        async def import_structure(request: Request, file: UploadFile = File(...), import_data: dict = Form(...)):
            """
            Импорт структуры бота
            """
            try:
                # Проверяем сессию
                session_key = request.headers.get("x-session-key")
                if not session_key:
                    raise HTTPException(status_code=401, detail="No session key provided")
                
                # Проверяем права администратора
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                session_result = await access_service.validate_session(session_key)
                
                if not session_result.get("valid"):
                    raise HTTPException(status_code=401, detail="Invalid session")
                
                # Получаем данные администратора из сессии
                admin_data = session_result.get("admin", {})
                admin_id = admin_data.get("id")
                
                if not admin_id:
                    raise HTTPException(status_code=403, detail="Admin ID not found in session")
                
                # Получаем администратора
                admin = await self.db_api.get_admin_by_id(admin_id)
                if not admin:
                    raise HTTPException(status_code=403, detail="Admin not found")
                
                # Проверяем права (только супер-админ или админ)
                if admin.get("role") not in ["super_admin", "admin"]:
                    raise HTTPException(
                        status_code=403, 
                        detail="Access denied. Only super-admins and admins can import structure."
                    )
                
                # Парсим параметры импорта
                import json
                replace_existing = json.loads(import_data.get("replace_existing", "false"))
                upload_media = json.loads(import_data.get("upload_media", "true"))
                
                # Определяем тип файла
                file_extension = Path(file.filename).suffix.lower()
                
                # Создаём временную папку
                temp_dir = tempfile.mkdtemp(prefix="bot_import_")
                
                try:
                    if file_extension == ".zip":
                        # Полный экспорт с медиа
                        import zipfile
                        
                        # Сохраняем ZIP-файл
                        zip_path = Path(temp_dir) / file.filename
                        with open(zip_path, "wb") as f:
                            content = await file.read()
                            f.write(content)
                        
                        # Распаковываем
                        media_dir = Path(temp_dir) / "media"
                        media_dir.mkdir(exist_ok=True)
                        
                        with zipfile.ZipFile(zip_path, "r") as zipf:
                            # Извлекаем structure.json
                            structure_json = zipf.read("structure.json")
                            structure_data = json.loads(structure_json.decode("utf-8"))
                            
                            # Извлекаем медиа-файлы
                            for file_info in zipf.filelist:
                                if file_info.filename.startswith("media/"):
                                    zipf.extract(file_info, temp_dir)
                        
                        # Загружаем медиа-файлы в нового бота
                        if upload_media:
                            try:
                                from ..services.config_service import ConfigService
                                config_service = ConfigService(self.db_api.db_service)
                                await config_service.initialize()
                                bot_token = await config_service.get_bot_token()
                                
                                if not bot_token:
                                    raise HTTPException(status_code=503, detail="Bot token not configured")
                                
                                bot = Bot(token=bot_token)
                                
                                # Обрабатываем контент
                                for content in structure_data.get("contents", []):
                                    for media_type in ["photo", "video", "document", "audio", "voice", "video_note"]:
                                        file_path = content.get(f"{media_type}_file_path")
                                        if file_path:
                                            try:
                                                local_file_path = Path(temp_dir) / file_path
                                                if local_file_path.exists():
                                                    with open(local_file_path, "rb") as f:
                                                        file_data = f.read()
                                                        file_obj = BufferedInputFile(file_data, filename=Path(file_path).name)
                                                        
                                                        # Загружаем через бота
                                                        if media_type == "photo":
                                                            msg = await bot.send_photo(
                                                                chat_id=admin_id,
                                                                photo=file_obj,
                                                                caption=content.get("text", "")[:1024] if content.get("text") else None
                                                            )
                                                            content[f"{media_type}_file_id"] = msg.photo[-1].file_id
                                                        elif media_type == "video":
                                                            msg = await bot.send_video(
                                                                chat_id=admin_id,
                                                                video=file_obj,
                                                                caption=content.get("text", "")[:1024] if content.get("text") else None
                                                            )
                                                            content[f"{media_type}_file_id"] = msg.video.file_id
                                                        elif media_type == "document":
                                                            msg = await bot.send_document(
                                                                chat_id=admin_id,
                                                                document=file_obj,
                                                                caption=content.get("text", "")[:1024] if content.get("text") else None
                                                            )
                                                            content[f"{media_type}_file_id"] = msg.document.file_id
                                                        elif media_type == "audio":
                                                            msg = await bot.send_audio(
                                                                chat_id=admin_id,
                                                                audio=file_obj,
                                                                caption=content.get("text", "")[:1024] if content.get("text") else None
                                                            )
                                                            content[f"{media_type}_file_id"] = msg.audio.file_id
                                                        elif media_type == "voice":
                                                            msg = await bot.send_voice(
                                                                chat_id=admin_id,
                                                                voice=file_obj,
                                                                caption=content.get("text", "")[:1024] if content.get("text") else None
                                                            )
                                                            content[f"{media_type}_file_id"] = msg.voice.file_id
                                                        elif media_type == "video_note":
                                                            msg = await bot.send_video_note(
                                                                chat_id=admin_id,
                                                                video_note=file_obj
                                                            )
                                                            content[f"{media_type}_file_id"] = msg.video_note.file_id
                                                        
                                                        # Удаляем временное сообщение
                                                        try:
                                                            await bot.delete_message(chat_id=admin_id, message_id=msg.message_id)
                                                        except:
                                                            pass
                                                        
                                                        content[f"{media_type}_file_path"] = None  # Очищаем путь
                                                        
                                            except Exception as e:
                                                logger.warning(f"Error uploading {media_type} file {file_path}: {e}")
                                                content[f"{media_type}_file_id"] = None
                                
                                # Обрабатываем приветственные сообщения
                                for welcome in structure_data.get("welcome_messages", []):
                                    for media_type in ["photo", "video", "document"]:
                                        file_path = welcome.get(f"{media_type}_file_path")
                                        if file_path:
                                            try:
                                                local_file_path = Path(temp_dir) / file_path
                                                if local_file_path.exists():
                                                    with open(local_file_path, "rb") as f:
                                                        file_data = f.read()
                                                        file_obj = BufferedInputFile(file_data, filename=Path(file_path).name)
                                                        
                                                        if media_type == "photo":
                                                            msg = await bot.send_photo(chat_id=admin_id, photo=file_obj)
                                                            welcome[f"{media_type}_file_id"] = msg.photo[-1].file_id
                                                        elif media_type == "video":
                                                            msg = await bot.send_video(chat_id=admin_id, video=file_obj)
                                                            welcome[f"{media_type}_file_id"] = msg.video.file_id
                                                        elif media_type == "document":
                                                            msg = await bot.send_document(chat_id=admin_id, document=file_obj)
                                                            welcome[f"{media_type}_file_id"] = msg.document.file_id
                                                        
                                                        try:
                                                            await bot.delete_message(chat_id=admin_id, message_id=msg.message_id)
                                                        except:
                                                            pass
                                                        
                                                        welcome[f"{media_type}_file_path"] = None
                                                        
                                            except Exception as e:
                                                logger.warning(f"Error uploading welcome {media_type} file {file_path}: {e}")
                                                welcome[f"{media_type}_file_id"] = None
                                
                                await bot.session.close()
                                
                            except Exception as e:
                                logger.error(f"Error uploading media files: {e}", exc_info=True)
                                if upload_media:
                                    raise HTTPException(status_code=500, detail=f"Error uploading media: {str(e)}")
                    
                    elif file_extension == ".json":
                        # Быстрый экспорт - только JSON
                        content = await file.read()
                        structure_data = json.loads(content.decode("utf-8"))
                    else:
                        raise HTTPException(status_code=400, detail="Unsupported file format. Use .json or .zip")
                    
                    # Импортируем структуру
                    result = await self.db_api.import_structure(
                        structure_data=structure_data,
                        replace_existing=replace_existing
                    )
                    
                    if not result.get("success"):
                        raise HTTPException(
                            status_code=500,
                            detail=result.get("error", "Error importing structure")
                        )
                    
                    logger.info(f"Structure imported by admin {admin_id} ({admin.get('username', 'unknown')})")
                    
                    return {
                        "success": True,
                        "message": "Structure imported successfully",
                        "imported": result.get("imported", {}),
                        "errors": result.get("errors", [])
                    }
                    
                finally:
                    # Очищаем временные файлы
                    import shutil
                    try:
                        shutil.rmtree(temp_dir)
                    except:
                        pass
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error importing structure: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Error importing structure: {str(e)}")
        
        @self.app.get("/api/auth/needs-registration")
        async def needs_registration():
            """Проверка необходимости регистрации (первого суперадмина)"""
            try:
                logger.info("Checking registration status...")
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                needs_setup = await access_service.needs_initial_setup()
                logger.info(f"Registration needed: {needs_setup}")
                return {"needs_registration": needs_setup}
            except Exception as e:
                logger.error(f"Error checking registration status: {e}", exc_info=True)
                return {"needs_registration": True}  # В случае ошибки показываем регистрацию
        
        @self.app.get("/api/auth/setup-status")
        async def get_setup_status():
            """Проверка необходимости первоначальной настройки"""
            try:
                access_service = self.access_service or WebAccessControlService(self.db_api.db_service)
                needs_setup = await access_service.needs_initial_setup()
                return {"needs_setup": needs_setup}
                
            except Exception as e:
                logger.error(f"Error checking setup status: {e}")
                raise HTTPException(status_code=500, detail="Internal server error")

        # API для управления синхронизацией
        @self.app.get("/api/settings/config/sync/status")
        async def get_sync_status():
            """Получение статуса синхронизации"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                status = await config_service.get_sync_status()
                return status
            except Exception as e:
                logger.error(f"Error getting sync status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/config/sync/force")
        async def force_sync():
            """Принудительная синхронизация"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                success = await config_service.force_sync()
                if success:
                    return {"success": True, "message": "Force sync completed successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Force sync failed")
            except Exception as e:
                logger.error(f"Error during force sync: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/config/sync/start")
        async def start_sync():
            """Запуск автоматической синхронизации"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                await config_service.start_auto_sync()
                return {"success": True, "message": "Auto sync started successfully"}
            except Exception as e:
                logger.error(f"Error starting sync: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/config/sync/stop")
        async def stop_sync():
            """Остановка автоматической синхронизации"""
            try:
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                await config_service.stop_auto_sync()
                return {"success": True, "message": "Auto sync stopped successfully"}
            except Exception as e:
                logger.error(f"Error stopping sync: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/config/sync/settings")
        async def set_sync_settings(request: dict):
            """Настройка параметров синхронизации"""
            try:
                enabled = request.get("enabled")
                interval = request.get("interval")
                
                from ..services.config_service import ConfigService
                config_service = ConfigService(self.db_api.db_service)
                await config_service.initialize()
                
                success = await config_service.set_sync_settings(enabled, interval)
                if success:
                    return {"success": True, "message": "Sync settings updated successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to update sync settings")
            except Exception as e:
                logger.error(f"Error setting sync settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # API для управления .env файлом
        @self.app.get("/api/settings/env/status")
        async def get_env_status():
            """Получение статуса .env файла"""
            try:
                from ..services.env_manager import EnvManager
                env_manager = EnvManager()
                status = env_manager.get_env_status()
                return status
            except Exception as e:
                logger.error(f"Error getting env status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/env/update")
        async def update_env_variable(request: dict):
            """Обновление переменной в .env файле"""
            try:
                key = request.get("key")
                value = request.get("value")
                
                if not key:
                    raise HTTPException(status_code=400, detail="Key is required")
                
                from ..services.env_manager import EnvManager
                env_manager = EnvManager()
                
                success = env_manager.update_env_variable(key, value)
                if success:
                    return {"success": True, "message": f"Variable {key} updated successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to update variable")
                    
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating env variable: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/settings/env/variable/{key}")
        async def remove_env_variable(key: str):
            """Удаление переменной из .env файла"""
            try:
                from ..services.env_manager import EnvManager
                env_manager = EnvManager()
                
                success = env_manager.remove_env_variable(key)
                if success:
                    return {"success": True, "message": f"Variable {key} removed successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to remove variable")
                    
            except Exception as e:
                logger.error(f"Error removing env variable: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/env/clear")
        async def clear_env_file():
            """Очистка .env файла"""
            try:
                from ..services.env_manager import EnvManager
                env_manager = EnvManager()
                
                success = env_manager.clear_env_file()
                if success:
                    return {"success": True, "message": ".env file cleared successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to clear .env file")
                    
            except Exception as e:
                logger.error(f"Error clearing .env file: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/settings/env/file")
        async def delete_env_file():
            """Удаление .env файла"""
            try:
                from ..services.env_manager import EnvManager
                env_manager = EnvManager()
                
                success = env_manager.delete_env_file()
                if success:
                    return {"success": True, "message": ".env file deleted successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to delete .env file")
                    
            except Exception as e:
                logger.error(f"Error deleting .env file: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/env/backups")
        async def get_env_backups():
            """Получение списка резервных копий .env файла"""
            try:
                from ..services.env_manager import EnvManager
                env_manager = EnvManager()
                
                backups = env_manager.get_backups()
                return {"success": True, "backups": backups}
                
            except Exception as e:
                logger.error(f"Error getting env backups: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/env/restore/{backup_name}")
        async def restore_env_backup(backup_name: str):
            """Восстановление .env файла из резервной копии"""
            try:
                from ..services.env_manager import EnvManager
                env_manager = EnvManager()
                
                success = env_manager.restore_backup(backup_name)
                if success:
                    return {"success": True, "message": f"Restored from backup: {backup_name}"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to restore backup")
                    
            except Exception as e:
                logger.error(f"Error restoring env backup: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # API для структурированного управления .env файлом
        @self.app.get("/api/settings/env/structure")
        async def get_env_structure():
            """Получение структуры .env файла"""
            try:
                from ..services.env_structure_service import EnvStructureService
                env_service = EnvStructureService()
                structure = env_service.get_env_structure()
                return structure
            except Exception as e:
                logger.error(f"Error getting env structure: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/env/status-detailed")
        async def get_detailed_env_status():
            """Получение детального статуса .env файла"""
            try:
                from ..services.env_structure_service import EnvStructureService
                env_service = EnvStructureService()
                status = env_service.get_current_env_status()
                return status
            except Exception as e:
                logger.error(f"Error getting detailed env status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/env/variable")
        async def set_env_variable(request: dict):
            """Установка переменной .env файла"""
            try:
                var_name = request.get("name")
                var_value = request.get("value")
                
                if not var_name:
                    raise HTTPException(status_code=400, detail="Variable name is required")
                
                from ..services.env_structure_service import EnvStructureService
                env_service = EnvStructureService()
                
                result = env_service.set_variable(var_name, var_value or "")
                return result
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error setting env variable: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/env/user-id")
        async def add_user_id_to_env(request: dict):
            """Добавление ID пользователя в .env файл"""
            try:
                user_type = request.get("user_type")
                telegram_id = request.get("telegram_id")
                
                if not user_type or not telegram_id:
                    raise HTTPException(status_code=400, detail="User type and telegram_id are required")
                
                from ..services.env_structure_service import EnvStructureService
                env_service = EnvStructureService()
                
                result = env_service.add_user_id(user_type, int(telegram_id))
                return result
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error adding user ID to env: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/settings/env/user-id")
        async def remove_user_id_from_env(request: dict):
            """Удаление ID пользователя из .env файла"""
            try:
                user_type = request.get("user_type")
                telegram_id = request.get("telegram_id")
                
                if not user_type or not telegram_id:
                    raise HTTPException(status_code=400, detail="User type and telegram_id are required")
                
                from ..services.env_structure_service import EnvStructureService
                env_service = EnvStructureService()
                
                result = env_service.remove_user_id(user_type, int(telegram_id))
                return result
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error removing user ID from env: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/settings/env/user-ids/{user_type}")
        async def get_user_ids_from_env(user_type: str):
            """Получение списка ID пользователей из .env файла"""
            try:
                from ..services.env_structure_service import EnvStructureService
                env_service = EnvStructureService()
                
                user_ids = env_service.get_user_ids(user_type)
                return {
                    "success": True,
                    "user_type": user_type,
                    "user_ids": user_ids,
                    "count": len(user_ids)
                }
                
            except Exception as e:
                logger.error(f"Error getting user IDs from env: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/env/create-default")
        async def create_default_env():
            """Создание .env файла с настройками по умолчанию"""
            try:
                from ..services.env_structure_service import EnvStructureService
                env_service = EnvStructureService()
                
                result = env_service.create_default_env()
                return result
                
            except Exception as e:
                logger.error(f"Error creating default env: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # API для работы с базой данных
        @self.app.get("/api/database/overview")
        async def get_database_overview():
            """Получение обзора базы данных"""
            try:
                result = await self.db_api.get_database_overview()
                return result
            except Exception as e:
                logger.error(f"Error getting database overview: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/database/table/{table_name}")
        async def get_table_data(
            table_name: str,
            limit: int = Query(100, ge=1, le=1000),
            offset: int = Query(0, ge=0)
        ):
            """Получение данных из таблицы"""
            try:
                result = await self.db_api.get_table_data(table_name, limit, offset)
                return result
            except Exception as e:
                logger.error(f"Error getting table data for {table_name}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/database/relationships")
        async def get_database_relationships():
            """Получение связей между таблицами"""
            try:
                result = await self.db_api.get_database_relationships()
                return result
            except Exception as e:
                logger.error(f"Error getting database relationships: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # === ENDPOINTS ДЛЯ ПРИВЕТСТВЕННЫХ СООБЩЕНИЙ ===

        @self.app.get("/api/welcome-messages")
        async def get_welcome_messages(include_inactive: bool = False):
            """Получение списка приветственных сообщений"""
            try:
                messages = await self.db_api.get_welcome_messages(include_inactive)
                return {"messages": messages}
            except Exception as e:
                logger.error(f"Error getting welcome messages: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/welcome-messages/active")
        async def get_active_welcome_message():
            """Получение активного приветственного сообщения"""
            try:
                message = await self.db_api.get_active_welcome_message()
                return {"message": message}
            except Exception as e:
                logger.error(f"Error getting active welcome message: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/welcome-messages/{message_id}")
        async def get_welcome_message(message_id: int):
            """Получение конкретного приветственного сообщения"""
            try:
                message = await self.db_api.get_welcome_message(message_id)
                if not message:
                    raise HTTPException(status_code=404, detail="Welcome message not found")
                return {"message": message}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting welcome message {message_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/welcome-messages")
        async def create_welcome_message(data: WelcomeMessageCreate):
            """Создание нового приветственного сообщения"""
            try:
                message_data = data.dict()
                message = await self.db_api.create_welcome_message(message_data)
                if not message:
                    raise HTTPException(status_code=400, detail="Failed to create welcome message")
                return {"message": message}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error creating welcome message: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.put("/api/welcome-messages/{message_id}")
        async def update_welcome_message(message_id: int, data: WelcomeMessageUpdate):
            """Обновление приветственного сообщения"""
            try:
                message_data = {k: v for k, v in data.dict().items() if v is not None}
                message = await self.db_api.update_welcome_message(message_id, message_data)
                if not message:
                    raise HTTPException(status_code=404, detail="Welcome message not found")
                return {"message": message}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating welcome message {message_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.delete("/api/welcome-messages/{message_id}")
        async def delete_welcome_message(message_id: int):
            """Удаление приветственного сообщения"""
            try:
                success = await self.db_api.delete_welcome_message(message_id)
                if not success:
                    raise HTTPException(status_code=404, detail="Welcome message not found")
                return {"success": True}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting welcome message {message_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/welcome-messages/{message_id}/activate")
        async def activate_welcome_message(message_id: int):
            """Активация приветственного сообщения"""
            try:
                success = await self.db_api.activate_welcome_message(message_id)
                if not success:
                    raise HTTPException(status_code=404, detail="Welcome message not found")
                return {"success": True}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error activating welcome message {message_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/welcome-messages/{message_id}/deactivate")
        async def deactivate_welcome_message(message_id: int):
            """Деактивация приветственного сообщения"""
            try:
                success = await self.db_api.deactivate_welcome_message(message_id)
                if not success:
                    raise HTTPException(status_code=404, detail="Welcome message not found")
                return {"success": True}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deactivating welcome message {message_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # Загрузка файлов
        @self.app.post("/api/upload-file")
        async def upload_file(
            file: UploadFile = File(...),
            type: str = Form(...),
            admin_id: int = Form(...),
            session_id: Optional[str] = Form(None)
        ):
            """
            Загрузка файла в бот и получение File ID.
            
            Args:
                file: Загружаемый файл
                type: Тип файла (photo, video, document, audio, voice)
                admin_id: ID администратора или его telegram_id
                session_id: Уникальный идентификатор сессии для изоляции данных (опционально)
            
            Returns:
                dict: {success, file_id, filename, type, session_id}
            """
            try:
                import time
                
                # Определяем администратора (id или telegram_id)
                from ..database.models import Admin
                from sqlalchemy import select, or_
                async with self.db_api.db_service.get_session() as session:
                    result = await session.execute(
                        select(Admin).where(
                            or_(Admin.id == admin_id, Admin.telegram_id == admin_id)
                        )
                    )
                    admin = result.scalar_one_or_none()
                if not admin:
                    raise HTTPException(status_code=403, detail="Access denied. Admin only.")
                admin_chat_id = admin.telegram_id
                
                # Генерируем session_id если не указан
                if not session_id:
                    session_id = f"{admin_chat_id}_{type}_{int(time.time() * 1000)}"
                
                # Инициализируем бота если еще не инициализирован
                if not self.bot:
                    await self._init_bot()
                
                # Читаем файл
                file_content = await file.read()
                file_obj = BufferedInputFile(file_content, filename=file.filename)
                
                # Формируем caption с session_id для отслеживания
                type_emoji = {
                    "photo": "📷",
                    "video": "🎥",
                    "document": "📄",
                    "audio": "🎵",
                    "voice": "🎤"
                }
                emoji = type_emoji.get(type, "📁")
                caption = f"{emoji} Файл загружен: {file.filename}\n🔑 Session: {session_id[:20]}..."
                
                # Отправляем файл в бот в зависимости от типа
                if type == "photo":
                    message = await self.bot.send_photo(
                        chat_id=admin_chat_id,
                        photo=file_obj,
                        caption=caption
                    )
                    file_id = message.photo[-1].file_id
                    
                elif type == "video":
                    message = await self.bot.send_video(
                        chat_id=admin_chat_id,
                        video=file_obj,
                        caption=caption
                    )
                    file_id = message.video.file_id
                    
                elif type == "document":
                    message = await self.bot.send_document(
                        chat_id=admin_chat_id,
                        document=file_obj,
                        caption=caption
                    )
                    file_id = message.document.file_id
                    
                elif type == "audio":
                    message = await self.bot.send_audio(
                        chat_id=admin_chat_id,
                        audio=file_obj,
                        caption=caption
                    )
                    file_id = message.audio.file_id
                elif type == "voice":
                    message = await self.bot.send_voice(
                        chat_id=admin_chat_id,
                        voice=file_obj,
                        caption=caption
                    )
                    file_id = message.voice.file_id
                    
                else:
                    raise HTTPException(status_code=400, detail=f"Unsupported file type: {type}")
                
                logger.info(f"File uploaded successfully: {file.filename}, File ID: {file_id}, Session: {session_id}")
                
                return {
                    "success": True,
                    "file_id": file_id,
                    "filename": file.filename,
                    "type": type,
                    "session_id": session_id
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error uploading file: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/create-pending-file-id")
        async def create_pending_file_id_endpoint(
            request: Request
        ):
            """
            Создание ожидающего запроса на File ID для голосовых и видеосообщений.
            Возвращает session_id для отслеживания запроса.
            """
            try:
                data = await request.json()
                admin_id = data.get("admin_id")
                media_type = data.get("type")
                session_id = data.get("session_id")
                
                if not admin_id or not media_type:
                    raise HTTPException(status_code=400, detail="admin_id and type are required")
                
                # Проверяем, что пользователь является админом
                is_admin = await self.db_api.is_admin(admin_id)
                if not is_admin:
                    raise HTTPException(status_code=403, detail="Access denied. Admin only.")
                
                # Создаем ожидающий запрос с session_id
                result_session_id = await self.db_api.create_pending_file_id(admin_id, media_type, session_id)
                
                if result_session_id:
                    return {
                        "success": True,
                        "session_id": result_session_id,
                        "message": f"Pending {media_type} file ID request created"
                    }
                else:
                    raise HTTPException(status_code=500, detail="Failed to create pending file ID request")
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error creating pending file ID: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/get-pending-file-id")
        async def get_pending_file_id(
            type: str = Query(...),
            admin_id: int = Query(...),
            session_id: Optional[str] = Query(None)
        ):
            """
            Получение ожидающего File ID для голосовых и видеосообщений.
            
            Args:
                type: Тип медиафайла (voice, video_note)
                admin_id: ID администратора или его telegram_id
                session_id: Уникальный идентификатор сессии для точного соответствия (опционально)
            
            Returns:
                dict: {file_id, session_id} или {file_id: null}
            """
            try:
                # Проверяем, что пользователь является админом
                is_admin = await self.db_api.is_admin(admin_id)
                if not is_admin:
                    raise HTTPException(status_code=403, detail="Access denied. Admin only.")
                
                # Получаем ожидающий File ID для конкретного пользователя и сессии
                file_id = await self.db_api.get_pending_file_id(admin_id, type, session_id)
                
                return {
                    "file_id": file_id,
                    "session_id": session_id
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting pending file ID: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/get-pending-file-id-by-session/{session_id}")
        async def get_pending_file_id_by_session(session_id: str, request: Request):
            """
            Получение информации о запросе File ID по session_id.
            """
            try:
                # Проверяем сессию администратора
                session_key = request.headers.get('x-session-key')
                if session_key:
                    session_result = await self.access_service.validate_session(session_key)
                    if not session_result:
                        raise HTTPException(status_code=403, detail="Invalid session")
                
                pending_info = await self.db_api.get_pending_file_id_by_session(session_id)
                
                return {
                    "success": True,
                    "pending_info": pending_info
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting pending file ID by session: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # API для настроек кнопки связи
        @self.app.get("/api/settings/contact")
        async def get_contact_settings():
            """Получение настроек кнопки связи"""
            try:
                # Получаем настройки из таблицы BotSettings
                async with self.db_api.db_service.get_session() as session:
                    from sqlalchemy import select
                    from ..database.models import BotSettings
                    
                    settings = {}
                    keys = [
                        'contact_button_text',
                        'contact_type', 
                        'contact_info',
                        'contact_parse_mode',
                        'contact_request_name',
                        'contact_request_phone',
                        'contact_request_message',
                    ]
                    
                    for key in keys:
                        stmt = select(BotSettings).where(BotSettings.key == key)
                        result = await session.execute(stmt)
                        setting = result.scalar_one_or_none()
                        
                        if setting:
                            if key in ['contact_request_name', 'contact_request_phone', 'contact_request_message']:
                                settings[key] = setting.value.lower() == 'true'
                            else:
                                settings[key] = setting.value
                        else:
                            # Значения по умолчанию
                            if key == 'contact_button_text':
                                settings[key] = 'Связаться с нами'
                            elif key == 'contact_type':
                                settings[key] = 'info'
                            elif key == 'contact_parse_mode':
                                settings[key] = 'HTML'
                            elif key in ['contact_request_name', 'contact_request_phone', 'contact_request_message']:
                                settings[key] = True
                            else:
                                settings[key] = None
                    
                    return settings
                    
            except Exception as e:
                logger.error(f"Error getting contact settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/settings/contact")
        async def save_contact_settings(settings: ContactSettings):
            """Сохранение настроек кнопки связи"""
            try:
                async with self.db_api.db_service.get_session() as session:
                    from sqlalchemy import select
                    from ..database.models import BotSettings
                    
                    settings_data = settings.dict()
                    
                    for key, value in settings_data.items():
                        if value is not None:
                            # Проверяем, существует ли настройка
                            stmt = select(BotSettings).where(BotSettings.key == key)
                            result = await session.execute(stmt)
                            existing_setting = result.scalar_one_or_none()
                            
                            if existing_setting:
                                # Обновляем существующую настройку
                                existing_setting.value = str(value)
                            else:
                                # Создаем новую настройку
                                new_setting = BotSettings(key=key, value=str(value))
                                session.add(new_setting)
                    
                    await session.commit()
                    return {"success": True, "message": "Настройки кнопки связи сохранены"}
                    
            except Exception as e:
                logger.error(f"Error saving contact settings: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # ========================== Custom Tags API ==========================
        
        @self.app.get("/api/tags")
        async def get_tags(include_inactive: bool = Query(False)):
            """Получение всех пользовательских тегов"""
            try:
                tags = await self.db_api.get_all_tags(include_inactive=include_inactive)
                return {"tags": tags}
            except Exception as e:
                logger.error(f"Error getting tags: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/tags/{tag_id}")
        async def get_tag(tag_id: int):
            """Получение тега по ID"""
            try:
                tag = await self.db_api.get_tag(tag_id)
                if not tag:
                    raise HTTPException(status_code=404, detail="Tag not found")
                return tag
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting tag {tag_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/tags")
        async def create_tag(tag_data: CustomTagCreate):
            """Создание нового тега"""
            try:
                tag = await self.db_api.create_tag(
                    tag_name=tag_data.tag_name,
                    tag_value=tag_data.tag_value,
                    display_name=tag_data.display_name,
                    description=tag_data.description,
                    parse_mode=tag_data.parse_mode or "HTML",
                    is_active=tag_data.is_active,
                    order_index=tag_data.order_index
                )
                return {"success": True, "tag": tag}
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
            except Exception as e:
                logger.error(f"Error creating tag: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/tags/{tag_id}")
        async def update_tag(tag_id: int, tag_data: CustomTagUpdate):
            """Обновление тега"""
            try:
                update_data = tag_data.dict(exclude_unset=True)
                tag = await self.db_api.update_tag(tag_id, **update_data)
                return {"success": True, "tag": tag}
            except ValueError as e:
                raise HTTPException(status_code=404, detail=str(e))
            except Exception as e:
                logger.error(f"Error updating tag {tag_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/tags/{tag_id}")
        async def delete_tag(tag_id: int):
            """Удаление тега"""
            try:
                await self.db_api.delete_tag(tag_id)
                return {"success": True, "message": "Tag deleted successfully"}
            except ValueError as e:
                raise HTTPException(status_code=404, detail=str(e))
            except Exception as e:
                logger.error(f"Error deleting tag {tag_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/create-pending-file-id")
        async def create_pending_file_id(
            type: str = Form(...),
            admin_id: int = Form(...)
        ):
            """Создание ожидающего File ID для голосовых и видеосообщений"""
            try:
                # Проверяем, что пользователь является админом
                is_admin = await self.db_api.is_admin(admin_id)
                if not is_admin:
                    raise HTTPException(status_code=403, detail="Access denied. Admin only.")
                
                # Создаем ожидающий запрос
                success = await self.db_api.create_pending_file_id(admin_id, type)
                
                if success:
                    # Отправляем служебное сообщение админу
                    if not self.bot:
                        await self._init_bot()
                    
                    if type == "voice":
                        service_message = (
                            "🎤 <b>Ожидаем голосовое сообщение</b>\n\n"
                            "Отправьте голосовое сообщение в этот чат.\n"
                            "File ID будет получен автоматически и отправлен в админ-панель.\n\n"
                            "⏰ <i>Запрос действителен в течение 10 минут</i>"
                        )
                    elif type == "video_note":
                        service_message = (
                            "📹 <b>Ожидаем видеосообщение</b>\n\n"
                            "Отправьте видеосообщение в этот чат.\n"
                            "File ID будет получен автоматически и отправлен в админ-панель.\n\n"
                            "⏰ <i>Запрос действителен в течение 10 минут</i>"
                        )
                    else:
                        raise HTTPException(status_code=400, detail="Unsupported media type")
                    
                    await self.bot.send_message(
                        chat_id=admin_id,
                        text=service_message,
                        parse_mode="HTML"
                    )
                    
                    return {"success": True, "message": f"Ожидаем {type} сообщение"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to create pending request")
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error creating pending file ID: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        # ========================== Callback Templates API ==========================
        
        @self.app.get("/api/callback-templates")
        async def get_callback_templates(category: Optional[str] = None):
            """Получение списка callback-шаблонов"""
            try:
                async with self.db_api.db_service.get_session() as session:
                    from sqlalchemy import select, text
                    
                    if category:
                        result = await session.execute(
                            text("""
                                SELECT id, name, description, callback_pattern, button_text, 
                                       icon, category, requires_params, param_description
                                FROM callback_templates 
                                WHERE is_active = 1 AND category = :category
                                ORDER BY name
                            """),
                            {"category": category}
                        )
                    else:
                        result = await session.execute(
                            text("""
                                SELECT id, name, description, callback_pattern, button_text, 
                                       icon, category, requires_params, param_description
                                FROM callback_templates 
                                WHERE is_active = 1
                                ORDER BY category, name
                            """)
                        )
                    
                    templates = []
                    for row in result:
                        templates.append({
                            "id": row[0],
                            "name": row[1],
                            "description": row[2],
                            "callback_pattern": row[3],
                            "button_text": row[4],
                            "icon": row[5],
                            "category": row[6],
                            "requires_params": row[7],
                            "param_description": row[8]
                        })
                    
                    return {"templates": templates}
                    
            except Exception as e:
                logger.error(f"Error getting callback templates: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/callback-analytics")
        async def get_callback_analytics(
            days: int = Query(7, ge=1, le=90),
            callback_type: Optional[str] = None
        ):
            """Получение аналитики по callback действиям"""
            try:
                async with self.db_api.db_service.get_session() as session:
                    from sqlalchemy import text
                    from datetime import datetime, timedelta
                    
                    start_date = datetime.utcnow() - timedelta(days=days)
                    
                    # Общая статистика
                    if callback_type:
                        result = await session.execute(
                            text("""
                                SELECT 
                                    DATE(created_at) as date,
                                    COUNT(*) as total,
                                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful
                                FROM callback_analytics
                                WHERE created_at >= :start_date AND callback_type = :type
                                GROUP BY DATE(created_at)
                                ORDER BY date DESC
                            """),
                            {"start_date": start_date, "type": callback_type}
                        )
                    else:
                        result = await session.execute(
                            text("""
                                SELECT 
                                    DATE(created_at) as date,
                                    callback_type,
                                    COUNT(*) as total,
                                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful
                                FROM callback_analytics
                                WHERE created_at >= :start_date
                                GROUP BY DATE(created_at), callback_type
                                ORDER BY date DESC, callback_type
                            """),
                            {"start_date": start_date}
                        )
                    
                    analytics = []
                    for row in result:
                        if callback_type:
                            analytics.append({
                                "date": str(row[0]),
                                "callback_type": callback_type,
                                "total": row[1],
                                "successful": row[2]
                            })
                        else:
                            analytics.append({
                                "date": str(row[0]),
                                "callback_type": row[1],
                                "total": row[2],
                                "successful": row[3]
                            })
                    
                    return {"analytics": analytics}
                    
            except Exception as e:
                logger.error(f"Error getting callback analytics: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/content-reactions/{content_id}")
        async def get_content_reactions(content_id: int):
            """Получение статистики реакций на контент"""
            try:
                async with self.db_api.db_service.get_session() as session:
                    from sqlalchemy import text
                    
                    result = await session.execute(
                        text("""
                            SELECT reaction_type, COUNT(*) as count
                            FROM content_reactions
                            WHERE content_id = :content_id
                            GROUP BY reaction_type
                        """),
                        {"content_id": content_id}
                    )
                    
                    reactions = {}
                    for row in result:
                        reactions[row[0]] = row[1]
                    
                    return {"content_id": content_id, "reactions": reactions}
                    
            except Exception as e:
                logger.error(f"Error getting content reactions: {e}")
                raise HTTPException(status_code=500, detail=str(e))

    async def _init_bot(self):
        """Инициализация бота для отправки файлов"""
        try:
            # Получаем токен бота из настроек
            bot_settings = await self.db_api.get_bot_settings()
            if not bot_settings or not bot_settings.get('success'):
                raise Exception("Failed to get bot settings")
            
            # Получаем токен из структуры настроек
            # bot_settings содержит поля status, start_time, uptime и т.д.
            # Нужно получить токен из таблицы BotSettings напрямую
            bot_token = await self._get_bot_token_directly()
            if not bot_token:
                raise Exception("Bot token not found in settings")
            
            self.bot_token = bot_token
            self.bot = Bot(token=self.bot_token)
            logger.info("Bot initialized for file uploads")
            
        except Exception as e:
            logger.error(f"Error initializing bot: {e}")
            raise Exception(f"Failed to initialize bot: {e}")
    
    
    async def _get_bot_token_directly(self) -> Optional[str]:
        """Получить токен бота напрямую из таблицы BotSettings"""
        try:
            async with self.db_api.db_service.get_session() as session:
                from sqlalchemy import select
                from ..database.models import BotSettings
                
                stmt = select(BotSettings).where(BotSettings.key == 'bot_token')
                result = await session.execute(stmt)
                bot_setting = result.scalar_one_or_none()
                
                if bot_setting:
                    return bot_setting.value
                return None
                
        except Exception as e:
            logger.error(f"Error getting bot token: {e}")
            return None
