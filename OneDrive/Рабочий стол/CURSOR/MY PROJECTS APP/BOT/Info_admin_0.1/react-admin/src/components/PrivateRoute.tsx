import React, { useEffect, useState } from 'react';
import { Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { getSessionKey, clearSessionKey } from '../utils/session';
import { apiService } from '../services/api';

/**
 * Простой приватный роут.
 * Проверяет наличие и валидность session_key.
 */
const PrivateRoute: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const [status, setStatus] = useState<'checking' | 'ok' | 'no-session'>('checking');

  useEffect(() => {
    const run = async () => {
      const key = getSessionKey();
      if (!key) {
        setStatus('no-session');
        return;
      }
      // Сразу даём доступ, затем валидируем; при явной невалидности выходим, при сетевой ошибке не трогаем сессию
      setStatus('ok');
      try {
        const result = await apiService.validateSession();
        // ожидаем {valid: bool}
        // @ts-expect-error гибкий ответ
        if (!result?.valid) {
          clearSessionKey();
          setStatus('no-session');
          navigate('/login', { replace: true, state: { from: location } });
        }
      } catch {
        // Не выкидываем пользователя при сетевых/серверных ошибках валидации
        setStatus('ok');
      }
    };
    run();
  // Проверяем только один раз на монтирование
  }, [navigate, location]);

  if (status === 'checking') {
    return null;
  }

  if (status === 'no-session') {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return <Outlet />;
};

export default PrivateRoute;

