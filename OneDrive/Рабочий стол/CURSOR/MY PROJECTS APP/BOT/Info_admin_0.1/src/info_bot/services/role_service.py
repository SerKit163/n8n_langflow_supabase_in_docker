"""
Сервис управления ролями и правами доступа
"""

import logging
from typing import Dict, Any, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class UserRole(Enum):
    """Роли пользователей"""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    EDITOR = "editor"


class Permission(Enum):
    """Права доступа"""
    # Управление контентом
    MANAGE_SECTIONS = "manage_sections"
    MANAGE_CATEGORIES = "manage_categories"
    MANAGE_CONTENT = "manage_content"
    MANAGE_FAVORITES = "manage_favorites"
    
    # Управление пользователями
    MANAGE_ADMINS = "manage_admins"
    MANAGE_EDITORS = "manage_editors"
    VIEW_ANALYTICS = "view_analytics"
    
    # Системные настройки
    MANAGE_BOT_SETTINGS = "manage_bot_settings"
    MANAGE_SYSTEM_SETTINGS = "manage_system_settings"
    MANAGE_ENV_FILE = "manage_env_file"
    CLEAR_DATABASE = "clear_database"
    
    # Безопасность
    MANAGE_SECURITY = "manage_security"
    MANAGE_SYNC = "manage_sync"
    MANAGE_BACKUPS = "manage_backups"


class RolePermissions:
    """Права доступа для каждой роли"""
    
    PERMISSIONS = {
        UserRole.SUPER_ADMIN: [
            # Полный доступ ко всему
            Permission.MANAGE_SECTIONS,
            Permission.MANAGE_CATEGORIES,
            Permission.MANAGE_CONTENT,
            Permission.MANAGE_FAVORITES,
            Permission.MANAGE_ADMINS,
            Permission.MANAGE_EDITORS,
            Permission.VIEW_ANALYTICS,
            Permission.MANAGE_BOT_SETTINGS,
            Permission.MANAGE_SYSTEM_SETTINGS,
            Permission.MANAGE_ENV_FILE,
            Permission.CLEAR_DATABASE,
            Permission.MANAGE_SECURITY,
            Permission.MANAGE_SYNC,
            Permission.MANAGE_BACKUPS,
        ],
        UserRole.ADMIN: [
            # Доступ ко всему кроме критических системных операций
            Permission.MANAGE_SECTIONS,
            Permission.MANAGE_CATEGORIES,
            Permission.MANAGE_CONTENT,
            Permission.MANAGE_FAVORITES,
            Permission.MANAGE_EDITORS,
            Permission.VIEW_ANALYTICS,
            Permission.MANAGE_BOT_SETTINGS,
            Permission.MANAGE_SYSTEM_SETTINGS,
            Permission.MANAGE_SECURITY,
            Permission.MANAGE_SYNC,
            Permission.MANAGE_BACKUPS,
            # НЕТ доступа к:
            # - MANAGE_ADMINS (не может управлять другими админами)
            # - MANAGE_ENV_FILE (не может изменять .env файл)
            # - CLEAR_DATABASE (не может очищать БД)
        ],
        UserRole.EDITOR: [
            # Только управление контентом
            Permission.MANAGE_SECTIONS,
            Permission.MANAGE_CATEGORIES,
            Permission.MANAGE_CONTENT,
            Permission.MANAGE_FAVORITES,
            Permission.VIEW_ANALYTICS,
            # НЕТ доступа к настройкам и системным функциям
        ]
    }
    
    @classmethod
    def get_permissions(cls, role: UserRole) -> List[Permission]:
        """Получение списка прав для роли"""
        return cls.PERMISSIONS.get(role, [])
    
    @classmethod
    def has_permission(cls, role: UserRole, permission: Permission) -> bool:
        """Проверка наличия права у роли"""
        return permission in cls.get_permissions(role)
    
    @classmethod
    def get_role_description(cls, role: UserRole) -> str:
        """Получение описания роли"""
        descriptions = {
            UserRole.SUPER_ADMIN: "Супер-администратор - полный доступ ко всем функциям системы",
            UserRole.ADMIN: "Администратор - доступ ко всем функциям кроме критических системных операций",
            UserRole.EDITOR: "Редактор - доступ только к управлению контентом"
        }
        return descriptions.get(role, "Неизвестная роль")


class RoleService:
    """Сервис управления ролями"""
    
    def __init__(self):
        self.logger = logger
    
    def check_permission(self, user_role: str, permission: Permission) -> bool:
        """Проверка права доступа пользователя"""
        try:
            role = UserRole(user_role)
            return RolePermissions.has_permission(role, permission)
        except ValueError:
            self.logger.warning(f"Unknown role: {user_role}")
            return False
    
    def get_user_permissions(self, user_role: str) -> List[str]:
        """Получение списка прав пользователя"""
        try:
            role = UserRole(user_role)
            return [perm.value for perm in RolePermissions.get_permissions(role)]
        except ValueError:
            self.logger.warning(f"Unknown role: {user_role}")
            return []
    
    def get_role_info(self, user_role: str) -> Dict[str, Any]:
        """Получение информации о роли"""
        try:
            role = UserRole(user_role)
            return {
                "role": role.value,
                "description": RolePermissions.get_role_description(role),
                "permissions": [perm.value for perm in RolePermissions.get_permissions(role)],
                "permissions_count": len(RolePermissions.get_permissions(role))
            }
        except ValueError:
            return {
                "role": user_role,
                "description": "Неизвестная роль",
                "permissions": [],
                "permissions_count": 0
            }
    
    def get_all_roles_info(self) -> List[Dict[str, Any]]:
        """Получение информации о всех ролях"""
        return [
            self.get_role_info(role.value) 
            for role in UserRole
        ]
    
    def can_manage_admins(self, user_role: str) -> bool:
        """Проверка права управления администраторами"""
        return self.check_permission(user_role, Permission.MANAGE_ADMINS)
    
    def can_manage_env_file(self, user_role: str) -> bool:
        """Проверка права управления .env файлом"""
        return self.check_permission(user_role, Permission.MANAGE_ENV_FILE)
    
    def can_clear_database(self, user_role: str) -> bool:
        """Проверка права очистки базы данных"""
        return self.check_permission(user_role, Permission.CLEAR_DATABASE)
    
    def can_manage_system_settings(self, user_role: str) -> bool:
        """Проверка права управления системными настройками"""
        return self.check_permission(user_role, Permission.MANAGE_SYSTEM_SETTINGS)
    
    def can_manage_security(self, user_role: str) -> bool:
        """Проверка права управления безопасностью"""
        return self.check_permission(user_role, Permission.MANAGE_SECURITY)
    
    def can_manage_content(self, user_role: str) -> bool:
        """Проверка права управления контентом"""
        return self.check_permission(user_role, Permission.MANAGE_CONTENT)
    
    def can_view_analytics(self, user_role: str) -> bool:
        """Проверка права просмотра аналитики"""
        return self.check_permission(user_role, Permission.VIEW_ANALYTICS)
