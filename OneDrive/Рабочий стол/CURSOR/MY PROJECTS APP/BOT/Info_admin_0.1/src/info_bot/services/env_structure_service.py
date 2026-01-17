"""
Сервис структурированного управления .env файлом
"""

import logging
from typing import Dict, Any, List, Optional
from .env_manager import EnvManager

logger = logging.getLogger(__name__)


class EnvStructureService:
    """Сервис структурированного управления .env файлом"""
    
    def __init__(self, env_file_path: str = ".env"):
        self.env_manager = EnvManager(env_file_path)
        
        # Структура переменных .env файла
        self.env_variables = {
            # Настройки базы данных
            "DATABASE_URL": {
                "description": "URL подключения к базе данных",
                "required": True,
                "type": "string",
                "example": "sqlite+aiosqlite:///./info_bot.db"
            },
            "DB_URL": {
                "description": "Альтернативный URL подключения к базе данных (приоритетнее DATABASE_URL)",
                "required": False,
                "type": "string",
                "example": "postgresql+asyncpg://user:pass@db-host.example/info_bot"
            },
            
            # Настройки веб-приложения
            "PUBLIC_ADMIN_URL": {
                "description": "Публичный URL админ-панели",
                "required": False,
                "type": "string",
                "example": "https://yourdomain.com"
            },
            "MINI_APP_URL": {
                "description": "URL мини-приложения",
                "required": False,
                "type": "string",
                "example": "https://yourdomain.com/mini-app"
            },
            "ALLOWED_ORIGINS": {
                "description": "Разрешенные источники CORS (через запятую)",
                "required": False,
                "type": "string",
                "example": "https://yourdomain.com,https://admin.yourdomain.com"
            },
            
            # Настройки безопасности
            "WEBHOOK_SECRET": {
                "description": "Секретный ключ для webhook",
                "required": False,
                "type": "string",
                "example": "your_webhook_secret_here"
            },
            
            "WEBHOOK_URL": {
                "description": "URL для webhook",
                "required": False,
                "type": "string",
                "example": "https://yourdomain.com/webhook"
            },
            
            "JWT_SECRET_KEY": {
                "description": "Секретный ключ для JWT",
                "required": False,
                "type": "string",
                "example": "your_jwt_secret_key_here"
            },
            
            "ENCRYPTION_KEY": {
                "description": "Ключ шифрования",
                "required": False,
                "type": "string",
                "example": "your_encryption_key_here"
            },
            
            # Настройки отладки
            "DEBUG": {
                "description": "Режим отладки",
                "required": False,
                "type": "boolean",
                "example": "True"
            },
            
            "LOG_LEVEL": {
                "description": "Уровень логирования",
                "required": False,
                "type": "string",
                "example": "INFO"
            }
        }
    
    def get_env_structure(self) -> Dict[str, Any]:
        """Получение структуры .env файла"""
        return {
            "variables": self.env_variables,
            "categories": {
                "database": ["DATABASE_URL", "DB_URL"],
                "web_app": ["PUBLIC_ADMIN_URL", "MINI_APP_URL", "WEBHOOK_SECRET", "WEBHOOK_URL", "ALLOWED_ORIGINS"],
                "security": ["JWT_SECRET_KEY", "ENCRYPTION_KEY"],
                "debug": ["DEBUG", "LOG_LEVEL"]
            }
        }
    
    def get_current_env_status(self) -> Dict[str, Any]:
        """Получение текущего статуса .env файла"""
        try:
            env_vars = self.env_manager.read_env_file()
            file_info = self.env_manager.get_file_info()
            
            # Анализируем каждую переменную
            variables_status = {}
            for var_name, var_info in self.env_variables.items():
                current_value = env_vars.get(var_name, "")
                variables_status[var_name] = {
                    "name": var_name,
                    "description": var_info["description"],
                    "required": var_info["required"],
                    "type": var_info["type"],
                    "example": var_info["example"],
                    "current_value": current_value,
                    "is_set": bool(current_value),
                    "is_valid": self._validate_variable(var_name, current_value)
                }
            
            return {
                "file_info": file_info,
                "variables": variables_status,
                "summary": {
                    "total_variables": len(self.env_variables),
                    "set_variables": sum(1 for v in variables_status.values() if v["is_set"]),
                    "required_variables": sum(1 for v in variables_status.values() if v["required"]),
                    "set_required_variables": sum(1 for v in variables_status.values() if v["required"] and v["is_set"]),
                    "valid_variables": sum(1 for v in variables_status.values() if v["is_valid"])
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting env status: {e}")
            return {"error": str(e)}
    
    def _validate_variable(self, var_name: str, value: str) -> bool:
        """Валидация переменной"""
        if not value:
            return True  # Пустые значения считаем валидными
        
        var_info = self.env_variables.get(var_name, {})
        var_type = var_info.get("type", "string")
        
        try:
            if var_type == "integer":
                int(value)
            elif var_type == "boolean":
                return value.lower() in ["true", "false", "1", "0", "yes", "no"]
            elif var_type == "list":
                # Проверяем, что это список чисел через запятую
                if value:
                    ids = [int(x.strip()) for x in value.split(",") if x.strip()]
                    return len(ids) > 0
            elif var_name == "TELEGRAM_TOKEN":
                # Специальная валидация для токена
                import re
                return bool(re.match(r'^\d{8,10}:[A-Za-z0-9_-]{35}$', value))
            
            return True
        except (ValueError, TypeError):
            return False
    
    def set_variable(self, var_name: str, value: str) -> Dict[str, Any]:
        """Установка переменной"""
        try:
            # Валидация
            if not self._validate_variable(var_name, value):
                return {
                    "success": False,
                    "message": f"Неверное значение для переменной {var_name}",
                    "error": "validation_error"
                }
            
            # Проверяем, существует ли переменная в структуре
            if var_name not in self.env_variables:
                return {
                    "success": False,
                    "message": f"Неизвестная переменная: {var_name}",
                    "error": "unknown_variable"
                }
            
            # Устанавливаем переменную
            success = self.env_manager.update_env_variable(var_name, value)
            
            if success:
                return {
                    "success": True,
                    "message": f"Переменная {var_name} успешно установлена",
                    "variable": {
                        "name": var_name,
                        "value": value,
                        "description": self.env_variables[var_name]["description"]
                    }
                }
            else:
                return {
                    "success": False,
                    "message": f"Ошибка установки переменной {var_name}",
                    "error": "update_error"
                }
                
        except Exception as e:
            logger.error(f"Error setting variable {var_name}: {e}")
            return {
                "success": False,
                "message": f"Ошибка установки переменной: {str(e)}",
                "error": "exception"
            }
    
    def add_user_id(self, user_type: str, telegram_id: int) -> Dict[str, Any]:
        """Добавление ID пользователя в соответствующую переменную"""
        try:
            if user_type == "super_admin":
                return self.set_variable("SUPER_ADMIN_TELEGRAM_ID", str(telegram_id))
            elif user_type == "admin":
                return self._add_to_list_variable("ADMIN_TELEGRAM_IDS", telegram_id)
            elif user_type == "editor":
                return self._add_to_list_variable("EDITOR_TELEGRAM_IDS", telegram_id)
            else:
                return {
                    "success": False,
                    "message": f"Неизвестный тип пользователя: {user_type}",
                    "error": "unknown_user_type"
                }
                
        except Exception as e:
            logger.error(f"Error adding user ID: {e}")
            return {
                "success": False,
                "message": f"Ошибка добавления ID пользователя: {str(e)}",
                "error": "exception"
            }
    
    def remove_user_id(self, user_type: str, telegram_id: int) -> Dict[str, Any]:
        """Удаление ID пользователя из соответствующей переменной"""
        try:
            if user_type == "super_admin":
                return self.set_variable("SUPER_ADMIN_TELEGRAM_ID", "")
            elif user_type == "admin":
                return self._remove_from_list_variable("ADMIN_TELEGRAM_IDS", telegram_id)
            elif user_type == "editor":
                return self._remove_from_list_variable("EDITOR_TELEGRAM_IDS", telegram_id)
            else:
                return {
                    "success": False,
                    "message": f"Неизвестный тип пользователя: {user_type}",
                    "error": "unknown_user_type"
                }
                
        except Exception as e:
            logger.error(f"Error removing user ID: {e}")
            return {
                "success": False,
                "message": f"Ошибка удаления ID пользователя: {str(e)}",
                "error": "exception"
            }
    
    def _add_to_list_variable(self, var_name: str, telegram_id: int) -> Dict[str, Any]:
        """Добавление ID в список"""
        try:
            current_value = self.env_manager.read_env_file().get(var_name, "")
            current_ids = []
            
            if current_value:
                current_ids = [int(x.strip()) for x in current_value.split(",") if x.strip()]
            
            if telegram_id not in current_ids:
                current_ids.append(telegram_id)
                new_value = ",".join(map(str, current_ids))
                return self.set_variable(var_name, new_value)
            else:
                return {
                    "success": True,
                    "message": f"ID {telegram_id} уже существует в {var_name}",
                    "variable": {
                        "name": var_name,
                        "value": current_value
                    }
                }
                
        except Exception as e:
            logger.error(f"Error adding to list variable: {e}")
            return {
                "success": False,
                "message": f"Ошибка добавления в список: {str(e)}",
                "error": "exception"
            }
    
    def _remove_from_list_variable(self, var_name: str, telegram_id: int) -> Dict[str, Any]:
        """Удаление ID из списка"""
        try:
            current_value = self.env_manager.read_env_file().get(var_name, "")
            current_ids = []
            
            if current_value:
                current_ids = [int(x.strip()) for x in current_value.split(",") if x.strip()]
            
            if telegram_id in current_ids:
                current_ids.remove(telegram_id)
                new_value = ",".join(map(str, current_ids)) if current_ids else ""
                return self.set_variable(var_name, new_value)
            else:
                return {
                    "success": True,
                    "message": f"ID {telegram_id} не найден в {var_name}",
                    "variable": {
                        "name": var_name,
                        "value": current_value
                    }
                }
                
        except Exception as e:
            logger.error(f"Error removing from list variable: {e}")
            return {
                "success": False,
                "message": f"Ошибка удаления из списка: {str(e)}",
                "error": "exception"
            }
    
    def get_user_ids(self, user_type: str) -> List[int]:
        """Получение списка ID пользователей определенного типа"""
        try:
            if user_type == "super_admin":
                value = self.env_manager.read_env_file().get("SUPER_ADMIN_TELEGRAM_ID", "")
                return [int(value)] if value else []
            elif user_type == "admin":
                value = self.env_manager.read_env_file().get("ADMIN_TELEGRAM_IDS", "")
                return [int(x.strip()) for x in value.split(",") if x.strip()] if value else []
            elif user_type == "editor":
                value = self.env_manager.read_env_file().get("EDITOR_TELEGRAM_IDS", "")
                return [int(x.strip()) for x in value.split(",") if x.strip()] if value else []
            else:
                return []
                
        except Exception as e:
            logger.error(f"Error getting user IDs: {e}")
            return []
    
    def create_default_env(self) -> Dict[str, Any]:
        """Создание .env файла с настройками по умолчанию"""
        try:
            default_vars = {
                "DATABASE_URL": "sqlite+aiosqlite:///./info_bot.db",
                "DEBUG": "True",
                "LOG_LEVEL": "INFO"
            }
            
            for var_name, value in default_vars.items():
                self.env_manager.update_env_variable(var_name, value)
            
            return {
                "success": True,
                "message": "Создан .env файл с настройками по умолчанию",
                "variables": default_vars
            }
            
        except Exception as e:
            logger.error(f"Error creating default env: {e}")
            return {
                "success": False,
                "message": f"Ошибка создания .env файла: {str(e)}",
                "error": "exception"
            }
