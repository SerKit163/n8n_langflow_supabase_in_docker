"""
Сервис контроля доступа для админов и редакторов
"""

import logging
from typing import List, Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass

from ..database.models import Admin, User
from ..database.database import DatabaseService
from sqlalchemy import select

logger = logging.getLogger(__name__)


class UserRole(Enum):
    """Роли пользователей"""
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"
    CONTENT_MANAGER = "content_manager"
    EDITOR = "editor"
    USER = "user"


class Permission(Enum):
    """Разрешения"""
    # Админские права
    MANAGE_ADMINS = "manage_admins"
    MANAGE_EDITORS = "manage_editors"
    MANAGE_SETTINGS = "manage_settings"
    MANAGE_BOT = "manage_bot"
    
    # Управление контентом
    MANAGE_SECTIONS = "manage_sections"
    MANAGE_CATEGORIES = "manage_categories"
    MANAGE_CONTENT = "manage_content"
    
    # Просмотр данных
    VIEW_ANALYTICS = "view_analytics"
    VIEW_USERS = "view_users"
    VIEW_FAVORITES = "view_favorites"
    
    # Системные права
    EXPORT_DATA = "export_data"
    IMPORT_DATA = "import_data"
    RESET_SYSTEM = "reset_system"


@dataclass
class UserPermissions:
    """Права пользователя"""
    user_id: int
    role: UserRole
    permissions: List[Permission]
    is_active: bool


class AccessControlService:
    """Сервис контроля доступа"""
    
    def __init__(self, database_service: DatabaseService):
        self.db_service = database_service
        
        # Определение прав по ролям
        self.role_permissions = {
            UserRole.SUPER_ADMIN: list(Permission),  # Все права
            UserRole.ADMIN: [
                Permission.MANAGE_EDITORS,
                Permission.MANAGE_SECTIONS,
                Permission.MANAGE_CATEGORIES,
                Permission.MANAGE_CONTENT,
                Permission.VIEW_ANALYTICS,
                Permission.VIEW_USERS,
                Permission.VIEW_FAVORITES,
                Permission.EXPORT_DATA,
            ],
            UserRole.CONTENT_MANAGER: [
                Permission.MANAGE_SECTIONS,
                Permission.MANAGE_CATEGORIES,
                Permission.MANAGE_CONTENT,
                Permission.VIEW_ANALYTICS,
                Permission.VIEW_USERS,
                Permission.VIEW_FAVORITES,
            ],
            UserRole.EDITOR: [
                Permission.MANAGE_CONTENT,
                Permission.VIEW_USERS,
            ],
            UserRole.USER: []  # Нет специальных прав
        }
    
    async def get_user_permissions(self, telegram_id: int) -> Optional[UserPermissions]:
        """Получение прав пользователя по Telegram ID"""
        try:
            async with self.db_service.get_session() as session:
                # Проверяем, является ли пользователь админом
                admin_result = await session.execute(
                    select(Admin).where(Admin.telegram_id == telegram_id)
                )
                admin = admin_result.scalar_one_or_none()
                
                if admin and admin.is_active:
                    role = UserRole(admin.role) if admin.role else UserRole.ADMIN
                    permissions = self.role_permissions.get(role, [])
                    
                    # Добавляем кастомные права из JSON
                    if admin.permissions:
                        try:
                            import json
                            custom_permissions = json.loads(admin.permissions)
                            for perm_str in custom_permissions:
                                try:
                                    perm = Permission(perm_str)
                                    if perm not in permissions:
                                        permissions.append(perm)
                                except ValueError:
                                    logger.warning(f"Unknown permission: {perm_str}")
                        except (json.JSONDecodeError, TypeError):
                            logger.warning(f"Invalid permissions JSON for admin {admin.id}")
                    
                    return UserPermissions(
                        user_id=admin.id,
                        role=role,
                        permissions=permissions,
                        is_active=admin.is_active
                    )
                
                # Проверяем, является ли пользователь редактором (активным пользователем)
                user_result = await session.execute(
                    select(User).where(User.telegram_id == telegram_id)
                )
                user = user_result.scalar_one_or_none()
                
                if user and user.is_active:
                    return UserPermissions(
                        user_id=user.id,
                        role=UserRole.EDITOR,
                        permissions=self.role_permissions[UserRole.EDITOR],
                        is_active=user.is_active
                    )
                
                # Обычный пользователь
                return UserPermissions(
                    user_id=telegram_id,
                    role=UserRole.USER,
                    permissions=self.role_permissions[UserRole.USER],
                    is_active=True
                )
                
        except Exception as e:
            logger.error(f"Error getting user permissions: {e}")
            return None
    
    async def has_permission(self, telegram_id: int, permission: Permission) -> bool:
        """Проверка наличия конкретного права у пользователя"""
        user_permissions = await self.get_user_permissions(telegram_id)
        if not user_permissions or not user_permissions.is_active:
            return False
        
        return permission in user_permissions.permissions
    
    async def is_admin(self, telegram_id: int) -> bool:
        """Проверка, является ли пользователь админом"""
        user_permissions = await self.get_user_permissions(telegram_id)
        if not user_permissions:
            return False
        
        return user_permissions.role in [UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.CONTENT_MANAGER]
    
    async def is_editor(self, telegram_id: int) -> bool:
        """Проверка, является ли пользователь редактором"""
        user_permissions = await self.get_user_permissions(telegram_id)
        if not user_permissions:
            return False
        
        return user_permissions.role == UserRole.EDITOR
    
    async def can_access_settings(self, telegram_id: int) -> bool:
        """Проверка доступа к настройкам (только для админов)"""
        return await self.has_permission(telegram_id, Permission.MANAGE_SETTINGS)
    
    async def can_manage_content(self, telegram_id: int) -> bool:
        """Проверка права управления контентом"""
        return await self.has_permission(telegram_id, Permission.MANAGE_CONTENT)
    
    async def can_view_analytics(self, telegram_id: int) -> bool:
        """Проверка права просмотра аналитики"""
        return await self.has_permission(telegram_id, Permission.VIEW_ANALYTICS)
    
    async def get_user_role_info(self, telegram_id: int) -> Dict[str, Any]:
        """Получение информации о роли пользователя"""
        user_permissions = await self.get_user_permissions(telegram_id)
        if not user_permissions:
            return {
                "role": "user",
                "permissions": [],
                "is_active": False,
                "can_access_settings": False,
                "can_manage_content": False,
                "can_view_analytics": False
            }
        
        return {
            "role": user_permissions.role.value,
            "permissions": [p.value for p in user_permissions.permissions],
            "is_active": user_permissions.is_active,
            "can_access_settings": await self.can_access_settings(telegram_id),
            "can_manage_content": await self.can_manage_content(telegram_id),
            "can_view_analytics": await self.can_view_analytics(telegram_id)
        }
