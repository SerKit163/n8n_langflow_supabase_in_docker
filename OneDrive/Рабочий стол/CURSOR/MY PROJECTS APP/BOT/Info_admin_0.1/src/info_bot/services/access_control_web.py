"""
Сервис контроля доступа для веб-админки
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import hashlib
import secrets

from ..database.database import DatabaseService
from ..database.models import Admin
from .role_service import RoleService, UserRole

logger = logging.getLogger(__name__)


class WebAccessControlService:
    """Сервис контроля доступа для веб-интерфейса"""
    
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
        self.role_service = RoleService()
        self.session_timeout = 3600  # 1 час
        self.active_sessions = {}  # В реальном приложении использовать Redis
    
    async def check_admin_access(self, ip_address: str, user_agent: str = "") -> Dict[str, Any]:
        """Проверка доступа администратора"""
        try:
            # Получаем список активных админов
            async with self.db_service.get_session() as session:
                from sqlalchemy import select
                result = await session.execute(
                    select(Admin).where(Admin.is_active == True)
                )
                admins = result.scalars().all()
                
                if not admins:
                    return {
                        "has_access": False,
                        "reason": "no_admins",
                        "message": "В системе нет активных администраторов"
                    }
                
                # Проверяем сессию
                session_key = self._generate_session_key(ip_address, user_agent)
                if session_key in self.active_sessions:
                    session_data = self.active_sessions[session_key]
                    if datetime.utcnow() < session_data["expires_at"]:
                        return {
                            "has_access": True,
                            "admin_id": session_data["admin_id"],
                            "session_key": session_key
                        }
                    else:
                        # Сессия истекла
                        del self.active_sessions[session_key]
                
                return {
                    "has_access": False,
                    "reason": "no_session",
                    "message": "Требуется авторизация администратора",
                    "admins_count": len(admins)
                }
                
        except Exception as e:
            logger.error(f"Error checking admin access: {e}")
            return {
                "has_access": False,
                "reason": "error",
                "message": "Ошибка проверки доступа"
            }
    
    async def authenticate_admin(self, telegram_id: int, ip_address: str, user_agent: str = "", password: Optional[str] = None) -> Dict[str, Any]:
        """
        Аутентификация администратора
        
        Args:
            telegram_id: Telegram ID администратора
            ip_address: IP адрес клиента
            user_agent: User-Agent заголовок
            password: Пароль (опционально, требуется если вход через Telegram ID)
        """
        try:
            try:
                telegram_id = int(telegram_id)
            except (TypeError, ValueError):
                return {
                    "success": False,
                    "message": "Некорректный Telegram ID"
                }
            async with self.db_service.get_session() as session:
                from sqlalchemy import select
                result = await session.execute(
                    select(Admin).where(
                        Admin.telegram_id == telegram_id,
                        Admin.is_active == True
                    )
                )
                admin = result.scalar_one_or_none()
                
                if not admin:
                    return {
                        "success": False,
                        "message": "Администратор не найден или неактивен"
                    }
                
                # Если пароль передан, проверяем его
                if password is not None:
                    from ..services.password_service import verify_password
                    
                    if not admin.password_hash:
                        return {
                            "success": False,
                            "message": "Пароль не установлен для этого администратора. Используйте Telegram Widget для входа."
                        }
                    
                    if not verify_password(password, admin.password_hash):
                        return {
                            "success": False,
                            "message": "Неверный пароль"
                        }
                
                # Создаем сессию
                session_key = self._generate_session_key(ip_address, user_agent)
                expires_at = datetime.utcnow() + timedelta(seconds=self.session_timeout)
                
                self.active_sessions[session_key] = {
                    "admin_id": admin.id,
                    "telegram_id": admin.telegram_id,
                    "username": admin.username,
                    "role": admin.role,
                    "permissions": self.role_service.get_user_permissions(admin.role),
                    "expires_at": expires_at,
                    "created_at": datetime.utcnow()
                }
                
                # Обновляем время последнего входа
                admin.last_login = datetime.utcnow()
                await session.commit()
                
                # Определяем роль (если is_super_admin, то role = "super_admin")
                role = "super_admin" if admin.is_super_admin else admin.role
                
                return {
                    "success": True,
                    "session_key": session_key,
                    "admin": {
                        "id": admin.id,
                        "telegram_id": admin.telegram_id,
                        "username": admin.username,
                        "first_name": admin.first_name,
                        "last_name": admin.last_name,
                        "role": role,
                        "is_super_admin": admin.is_super_admin,
                        "permissions": self.role_service.get_user_permissions(role),
                        "created_at": admin.created_at.isoformat() if admin.created_at else None,
                        "updated_at": admin.updated_at.isoformat() if admin.updated_at else None,
                    }
                }
                
        except Exception as e:
            logger.error(f"Error authenticating admin: {e}")
            return {
                "success": False,
                "message": "Ошибка аутентификации"
            }
    
    def _generate_session_key(self, ip_address: str, user_agent: str) -> str:
        """Генерация ключа сессии"""
        data = f"{ip_address}:{user_agent}:{datetime.utcnow().isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()[:32]
    
    async def logout_admin(self, session_key: str) -> bool:
        """Выход администратора"""
        try:
            if session_key in self.active_sessions:
                del self.active_sessions[session_key]
                return True
            return False
        except Exception as e:
            logger.error(f"Error logging out admin: {e}")
            return False
    
    async def get_session_info(self, session_key: str) -> Optional[Dict[str, Any]]:
        """Получение информации о сессии"""
        try:
            if session_key in self.active_sessions:
                session_data = self.active_sessions[session_key]
                if datetime.utcnow() < session_data["expires_at"]:
                    return session_data
                else:
                    del self.active_sessions[session_key]
            return None
        except Exception as e:
            logger.error(f"Error getting session info: {e}")
            return None
    
    def cleanup_expired_sessions(self):
        """Очистка истекших сессий"""
        try:
            current_time = datetime.utcnow()
            expired_keys = [
                key for key, session_data in self.active_sessions.items()
                if current_time >= session_data["expires_at"]
            ]
            for key in expired_keys:
                del self.active_sessions[key]
            logger.info(f"Cleaned up {len(expired_keys)} expired sessions")
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {e}")
    
    async def needs_initial_setup(self) -> bool:
        """Проверка необходимости первоначальной настройки (наличие суперадмина)"""
        try:
            async with self.db_service.get_session() as session:
                from sqlalchemy import select
                from ..database.models import Admin
                
                # Проверяем наличие суперадмина (не просто админов)
                super_admin_result = await session.execute(
                    select(Admin).where(
                        Admin.is_super_admin == True,
                        Admin.is_active == True
                    )
                )
                super_admin = super_admin_result.scalar_one_or_none()
                
                # Если нет суперадмина, нужна первоначальная настройка
                has_super_admin = super_admin is not None
                needs_setup = not has_super_admin
                
                logger.info(f"Проверка настройки: суперадминов: {1 if has_super_admin else 0}, нужна регистрация: {needs_setup}")
                return needs_setup
                
        except Exception as e:
            logger.error(f"Error checking initial setup: {e}")
            return True  # В случае ошибки показываем настройку
    
    async def validate_session(self, session_key: str) -> Dict[str, Any]:
        """Проверка валидности сессии"""
        try:
            if session_key in self.active_sessions:
                session_data = self.active_sessions[session_key]
                if datetime.utcnow() < session_data["expires_at"]:
                    return {
                        "valid": True,
                        "admin": {
                            "id": session_data.get("admin_id"),
                            "telegram_id": session_data.get("telegram_id"),
                            "username": session_data.get("username"),
                            "role": session_data.get("role"),
                            "permissions": session_data.get("permissions"),
                        },
                        "expires_at": session_data["expires_at"]
                    }
                else:
                    # Сессия истекла
                    del self.active_sessions[session_key]
                    return {"valid": False, "reason": "expired"}
            else:
                return {"valid": False, "reason": "not_found"}
                
        except Exception as e:
            logger.error(f"Error validating session: {e}")
            return {"valid": False, "reason": "error"}
