"""
API для Mini App
"""

import logging
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta

from ..services import (
    UserService,
    ContentService,
    SectionService,
    AnalyticsService,
    TemplateService
)
from ..core.config import InfoBotConfig

logger = logging.getLogger(__name__)

# Схемы данных
class SectionCreate(BaseModel):
    title: str
    description: Optional[str] = None
    emoji: Optional[str] = None
    button_text: Optional[str] = None
    button_emoji: Optional[str] = None

class SectionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    emoji: Optional[str] = None
    button_text: Optional[str] = None
    button_emoji: Optional[str] = None
    is_active: Optional[bool] = None
    show_in_menu: Optional[bool] = None

class ContentCreate(BaseModel):
    section_id: int
    category_id: Optional[int] = None
    title: Optional[str] = None  # Может быть пустым для медиа без заголовка
    text: Optional[str] = None
    photo_file_id: Optional[str] = None
    video_file_id: Optional[str] = None
    document_file_id: Optional[str] = None
    audio_file_id: Optional[str] = None
    voice_file_id: Optional[str] = None
    button_text: Optional[str] = None
    button_url: Optional[str] = None
    button_callback: Optional[str] = None

class ContentUpdate(BaseModel):
    title: Optional[str] = None
    text: Optional[str] = None
    photo_file_id: Optional[str] = None
    video_file_id: Optional[str] = None
    document_file_id: Optional[str] = None
    audio_file_id: Optional[str] = None
    voice_file_id: Optional[str] = None
    button_text: Optional[str] = None
    button_url: Optional[str] = None
    button_callback: Optional[str] = None
    is_active: Optional[bool] = None

class MiniAppAPI:
    """API для Mini App"""
    
    def __init__(
        self,
        user_service: UserService,
        content_service: ContentService,
        section_service: SectionService,
        analytics_service: AnalyticsService,
        template_service: TemplateService,
        config: InfoBotConfig
    ):
        self.user_service = user_service
        self.content_service = content_service
        self.section_service = section_service
        self.analytics_service = analytics_service
        self.template_service = template_service
        self.config = config
        
        # Создание FastAPI приложения
        self.app = FastAPI(
            title="Info Bot Mini App API",
            description="API для админ панели инфо-бота",
            version="0.1.0"
        )
        
        # Настройка CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Настройка маршрутов
        self._setup_routes()
    
    def _setup_routes(self):
        """Настройка маршрутов API"""
        
        # Аутентификация
        security = HTTPBearer()
        
        @self.app.get("/")
        async def root():
            return {"message": "Info Bot Mini App API", "version": "0.1.0"}
        
        # Статистика
        @self.app.get("/api/stats")
        async def get_stats(credentials: HTTPAuthorizationCredentials = Depends(security)):
            """Получение статистики"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                user_stats = await self.analytics_service.get_user_stats()
                content_stats = await self.analytics_service.get_content_stats()
                
                return {
                    "users": user_stats,
                    "content": content_stats,
                    "timestamp": datetime.utcnow().isoformat()
                }
            except Exception as e:
                logger.error(f"Error getting stats: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Разделы
        @self.app.get("/api/sections")
        async def get_sections(credentials: HTTPAuthorizationCredentials = Depends(security)):
            """Получение всех разделов"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                sections = await self.section_service.get_active_sections()
                
                return {
                    "sections": [
                        {
                            "id": section.id,
                            "title": section.title,
                            "description": section.description,
                            "emoji": section.emoji,
                            "button_text": section.button_text,
                            "button_emoji": section.button_emoji,
                            "is_active": section.is_active,
                            "show_in_menu": section.show_in_menu,
                            "order_index": section.order_index,
                            "created_at": section.created_at.isoformat(),
                            "updated_at": section.updated_at.isoformat()
                        }
                        for section in sections
                    ]
                }
            except Exception as e:
                logger.error(f"Error getting sections: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/sections")
        async def create_section(
            section_data: SectionCreate,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Создание нового раздела"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                section = await self.section_service.create_section(
                    title=section_data.title,
                    description=section_data.description,
                    emoji=section_data.emoji,
                    button_text=section_data.button_text,
                    button_emoji=section_data.button_emoji
                )
                
                return {
                    "id": section.id,
                    "title": section.title,
                    "message": "Раздел создан успешно"
                }
            except Exception as e:
                logger.error(f"Error creating section: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/sections/{section_id}")
        async def update_section(
            section_id: int,
            section_data: SectionUpdate,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Обновление раздела"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                section = await self.section_service.update_section(
                    section_id=section_id,
                    title=section_data.title,
                    description=section_data.description,
                    emoji=section_data.emoji,
                    button_text=section_data.button_text,
                    button_emoji=section_data.button_emoji,
                    is_active=section_data.is_active,
                    show_in_menu=section_data.show_in_menu
                )
                
                if not section:
                    raise HTTPException(status_code=404, detail="Раздел не найден")
                
                return {
                    "id": section.id,
                    "title": section.title,
                    "message": "Раздел обновлен успешно"
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating section: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/sections/{section_id}")
        async def delete_section(
            section_id: int,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Удаление раздела"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                success = await self.section_service.delete_section(section_id)
                
                if not success:
                    raise HTTPException(status_code=400, detail="Не удалось удалить раздел")
                
                return {"message": "Раздел удален успешно"}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting section: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Контент
        @self.app.get("/api/sections/{section_id}/contents")
        async def get_section_contents(
            section_id: int,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Получение контента раздела"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                contents = await self.content_service.get_content_by_section(section_id)
                
                return {
                    "contents": [
                        {
                            "id": content.id,
                            "title": content.title,
                            "text": content.text,
                            "photo_file_id": content.photo_file_id,
                            "video_file_id": content.video_file_id,
                            "document_file_id": content.document_file_id,
                            "button_text": content.button_text,
                            "button_url": content.button_url,
                            "button_callback": content.button_callback,
                            "is_active": content.is_active,
                            "order_index": content.order_index,
                            "created_at": content.created_at.isoformat(),
                            "updated_at": content.updated_at.isoformat()
                        }
                        for content in contents
                    ]
                }
            except Exception as e:
                logger.error(f"Error getting section contents: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/contents")
        async def create_content(
            content_data: ContentCreate,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Создание нового контента"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                content = await self.content_service.create_content(
                    section_id=content_data.section_id,
                    category_id=content_data.category_id,
                    title=content_data.title,
                    text=content_data.text,
                    photo_file_id=content_data.photo_file_id,
                    video_file_id=content_data.video_file_id,
                    document_file_id=content_data.document_file_id,
                    button_text=content_data.button_text,
                    button_url=content_data.button_url,
                    button_callback=content_data.button_callback
                )
                
                return {
                    "id": content.id,
                    "title": content.title,
                    "message": "Контент создан успешно"
                }
            except Exception as e:
                logger.error(f"Error creating content: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.put("/api/contents/{content_id}")
        async def update_content(
            content_id: int,
            content_data: ContentUpdate,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Обновление контента"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                content = await self.content_service.update_content(
                    content_id=content_id,
                    title=content_data.title,
                    text=content_data.text,
                    photo_file_id=content_data.photo_file_id,
                    video_file_id=content_data.video_file_id,
                    document_file_id=content_data.document_file_id,
                    button_text=content_data.button_text,
                    button_url=content_data.button_url,
                    button_callback=content_data.button_callback,
                    is_active=content_data.is_active
                )
                
                if not content:
                    raise HTTPException(status_code=404, detail="Контент не найден")
                
                return {
                    "id": content.id,
                    "title": content.title,
                    "message": "Контент обновлен успешно"
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error updating content: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.delete("/api/contents/{content_id}")
        async def delete_content(
            content_id: int,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Удаление контента"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                success = await self.content_service.delete_content(content_id)
                
                if not success:
                    raise HTTPException(status_code=400, detail="Не удалось удалить контент")
                
                return {"message": "Контент удален успешно"}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error deleting content: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Шаблоны
        @self.app.get("/api/templates")
        async def get_templates(credentials: HTTPAuthorizationCredentials = Depends(security)):
            """Получение доступных шаблонов"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                templates = await self.template_service.get_business_templates()
                
                return {"templates": templates}
            except Exception as e:
                logger.error(f"Error getting templates: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/templates/{template_id}/apply")
        async def apply_template(
            template_id: str,
            credentials: HTTPAuthorizationCredentials = Depends(security)
        ):
            """Применение шаблона"""
            try:
                user_id = await self._verify_token(credentials.credentials)
                
                success = await self.template_service.apply_template(template_id, user_id)
                
                if not success:
                    raise HTTPException(status_code=400, detail="Не удалось применить шаблон")
                
                return {"message": "Шаблон применен успешно"}
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error applying template: {e}")
                raise HTTPException(status_code=500, detail=str(e))
    
    async def _verify_token(self, token: str) -> int:
        """Проверка JWT токена"""
        try:
            payload = jwt.decode(
                token,
                self.config.security.jwt_secret_key,
                algorithms=["HS256"]
            )
            user_id = payload.get("user_id")
            
            if not user_id:
                raise HTTPException(status_code=401, detail="Неверный токен")
            
            # Проверка, что пользователь является админом
            if not await self.user_service.is_admin(user_id):
                raise HTTPException(status_code=403, detail="Недостаточно прав")
            
            return user_id
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Токен истек")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Неверный токен")
        except Exception as e:
            logger.error(f"Error verifying token: {e}")
            raise HTTPException(status_code=500, detail="Ошибка проверки токена")
    
    def create_jwt_token(self, user_id: int) -> str:
        """Создание JWT токена"""
        payload = {
            "user_id": user_id,
            "exp": datetime.utcnow() + timedelta(hours=24)
        }
        
        return jwt.encode(
            payload,
            self.config.security.jwt_secret_key,
            algorithm="HS256"
        )
