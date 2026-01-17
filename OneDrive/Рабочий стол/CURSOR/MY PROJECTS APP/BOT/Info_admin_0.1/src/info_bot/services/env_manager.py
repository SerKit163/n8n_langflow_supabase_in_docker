"""
Сервис управления .env файлом
"""

import os
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)


class EnvManager:
    """Сервис управления .env файлом"""
    
    def __init__(self, env_file_path: str = ".env"):
        self.env_file_path = Path(env_file_path)
        self.backup_dir = Path("env_backups")
        self.backup_dir.mkdir(exist_ok=True)
    
    def file_exists(self) -> bool:
        """Проверка существования .env файла"""
        return self.env_file_path.exists()
    
    def get_file_info(self) -> Dict[str, Any]:
        """Получение информации о .env файле"""
        try:
            if not self.file_exists():
                return {
                    "exists": False,
                    "size": 0,
                    "modified": None,
                    "readable": False,
                    "writable": False
                }
            
            stat = self.env_file_path.stat()
            return {
                "exists": True,
                "size": stat.st_size,
                "modified": stat.st_mtime,
                "readable": os.access(self.env_file_path, os.R_OK),
                "writable": os.access(self.env_file_path, os.W_OK)
            }
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            return {
                "exists": False,
                "size": 0,
                "modified": None,
                "readable": False,
                "writable": False
            }
    
    def read_env_file(self) -> Dict[str, str]:
        """Чтение .env файла"""
        try:
            if not self.file_exists():
                return {}
            
            env_vars = {}
            with open(self.env_file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key.strip()] = value.strip()
            
            return env_vars
        except Exception as e:
            logger.error(f"Error reading .env file: {e}")
            return {}
    
    def write_env_file(self, env_vars: Dict[str, str]) -> bool:
        """Запись .env файла"""
        try:
            # Создаем резервную копию
            if self.file_exists():
                self._create_backup()
            
            with open(self.env_file_path, 'w', encoding='utf-8') as f:
                f.write("# Info Bot Configuration\n")
                f.write("# Generated automatically - DO NOT EDIT MANUALLY\n\n")
                
                for key, value in env_vars.items():
                    f.write(f"{key}={value}\n")
            
            logger.info("✅ .env файл успешно обновлен")
            return True
        except Exception as e:
            logger.error(f"Error writing .env file: {e}")
            return False
    
    def update_env_variable(self, key: str, value: str) -> bool:
        """Обновление одной переменной в .env файле"""
        try:
            env_vars = self.read_env_file()
            env_vars[key] = value
            return self.write_env_file(env_vars)
        except Exception as e:
            logger.error(f"Error updating env variable {key}: {e}")
            return False
    
    def remove_env_variable(self, key: str) -> bool:
        """Удаление переменной из .env файла"""
        try:
            env_vars = self.read_env_file()
            if key in env_vars:
                del env_vars[key]
                return self.write_env_file(env_vars)
            return True
        except Exception as e:
            logger.error(f"Error removing env variable {key}: {e}")
            return False
    
    def clear_env_file(self) -> bool:
        """Очистка .env файла"""
        try:
            if self.file_exists():
                self._create_backup()
            
            # Создаем пустой файл с комментарием
            with open(self.env_file_path, 'w', encoding='utf-8') as f:
                f.write("# Info Bot Configuration\n")
                f.write("# File cleared - all variables removed\n")
            
            logger.info("🗑️ .env файл очищен")
            return True
        except Exception as e:
            logger.error(f"Error clearing .env file: {e}")
            return False
    
    def delete_env_file(self) -> bool:
        """Удаление .env файла"""
        try:
            if self.file_exists():
                self._create_backup()
                self.env_file_path.unlink()
                logger.info("🗑️ .env файл удален")
            return True
        except Exception as e:
            logger.error(f"Error deleting .env file: {e}")
            return False
    
    def _create_backup(self) -> bool:
        """Создание резервной копии .env файла"""
        try:
            if not self.file_exists():
                return True
            
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = self.backup_dir / f".env_backup_{timestamp}"
            
            import shutil
            shutil.copy2(self.env_file_path, backup_path)
            
            logger.info(f"📦 Создана резервная копия: {backup_path}")
            return True
        except Exception as e:
            logger.error(f"Error creating backup: {e}")
            return False
    
    def get_backups(self) -> List[Dict[str, Any]]:
        """Получение списка резервных копий"""
        try:
            backups = []
            for backup_file in self.backup_dir.glob(".env_backup_*"):
                stat = backup_file.stat()
                backups.append({
                    "name": backup_file.name,
                    "path": str(backup_file),
                    "size": stat.st_size,
                    "created": stat.st_mtime
                })
            
            # Сортируем по дате создания (новые сначала)
            backups.sort(key=lambda x: x["created"], reverse=True)
            return backups
        except Exception as e:
            logger.error(f"Error getting backups: {e}")
            return []
    
    def restore_backup(self, backup_name: str) -> bool:
        """Восстановление из резервной копии"""
        try:
            backup_path = self.backup_dir / backup_name
            if not backup_path.exists():
                logger.error(f"Backup file not found: {backup_name}")
                return False
            
            # Создаем резервную копию текущего файла
            if self.file_exists():
                self._create_backup()
            
            import shutil
            shutil.copy2(backup_path, self.env_file_path)
            
            logger.info(f"🔄 Восстановлен из резервной копии: {backup_name}")
            return True
        except Exception as e:
            logger.error(f"Error restoring backup {backup_name}: {e}")
            return False
    
    def get_env_status(self) -> Dict[str, Any]:
        """Получение статуса .env файла"""
        try:
            file_info = self.get_file_info()
            env_vars = self.read_env_file()
            backups = self.get_backups()
            
            return {
                "file_info": file_info,
                "variables_count": len(env_vars),
                "variables": env_vars,
                "backups_count": len(backups),
                "backups": backups[:5]  # Последние 5 резервных копий
            }
        except Exception as e:
            logger.error(f"Error getting env status: {e}")
            return {
                "file_info": {"exists": False},
                "variables_count": 0,
                "variables": {},
                "backups_count": 0,
                "backups": []
            }
