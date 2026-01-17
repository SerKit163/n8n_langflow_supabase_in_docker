import React, { useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { apiService } from '../services/api';
import RegistrationPage from '../pages/RegistrationPage';
import { CircularProgress, Box } from '@mui/material';

/**
 * Компонент для обработки корневого пути
 * Проверяет наличие суперадмина и показывает страницу регистрации или логина
 */
const InitialRoute: React.FC = () => {
  const [needsRegistration, setNeedsRegistration] = useState<boolean | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const checkRegistration = async () => {
      try {
        console.log('InitialRoute: Checking registration status...');
        const result = await apiService.needsRegistration();
        console.log('InitialRoute: Registration status:', result);
        setNeedsRegistration(result.needs_registration);
      } catch (error: any) {
        // В случае ошибки показываем регистрацию (безопасный выбор)
        console.error('InitialRoute: Error checking registration status:', error);
        console.error('InitialRoute: Error details:', {
          status: error?.status,
          message: error?.message,
          detail: error?.detail
        });
        setNeedsRegistration(true);
      } finally {
        setLoading(false);
      }
    };

    checkRegistration();
  }, []);

  if (loading) {
    return (
      <Box
        sx={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <CircularProgress />
      </Box>
    );
  }

  // Показываем страницу регистрации напрямую, если нужна регистрация
  if (needsRegistration) {
    console.log('InitialRoute: Showing registration page directly');
    return <RegistrationPage />;
  }

  // Если регистрация не нужна, редиректим на логин
  console.log('InitialRoute: Redirecting to login');
  return <Navigate to="/login" replace />;
};

export default InitialRoute;
