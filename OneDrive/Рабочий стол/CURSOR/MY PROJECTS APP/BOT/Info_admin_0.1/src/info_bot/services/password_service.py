"""
Сервис для работы с паролями
Использует bcrypt для безопасного хэширования паролей
"""

import bcrypt
import logging

logger = logging.getLogger(__name__)

# Cost factor для bcrypt (12 - хороший баланс между безопасностью и производительностью)
BCRYPT_ROUNDS = 12


def hash_password(password: str) -> str:
    """
    Хэширование пароля с использованием bcrypt
    
    Args:
        password: Пароль в открытом виде
        
    Returns:
        Хэшированный пароль (bcrypt hash string)
    """
    try:
        # Генерируем соль и хэшируем пароль
        salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
        password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)
        return password_hash.decode('utf-8')
    except Exception as e:
        logger.error(f"Error hashing password: {e}")
        raise


def verify_password(password: str, password_hash: str) -> bool:
    """
    Проверка пароля против хэша
    
    Args:
        password: Пароль в открытом виде
        password_hash: Хэшированный пароль из базы данных
        
    Returns:
        True если пароль совпадает, False в противном случае
    """
    try:
        if not password_hash:
            return False
        
        # Проверяем пароль
        return bcrypt.checkpw(
            password.encode('utf-8'),
            password_hash.encode('utf-8')
        )
    except Exception as e:
        logger.error(f"Error verifying password: {e}")
        return False


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Валидация силы пароля
    
    Args:
        password: Пароль для проверки
        
    Returns:
        Tuple (is_valid, error_message)
    """
    if not password:
        return False, "Пароль не может быть пустым"
    
    if len(password) < 8:
        return False, "Пароль должен содержать минимум 8 символов"
    
    if len(password) > 128:
        return False, "Пароль не может быть длиннее 128 символов"
    
    return True, ""
