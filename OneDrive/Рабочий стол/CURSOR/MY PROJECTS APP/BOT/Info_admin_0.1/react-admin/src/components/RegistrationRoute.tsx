import React, { useEffect, useState } from 'react';
import { Navigate, useSearchParams } from 'react-router-dom';
import { apiService } from '../services/api';
import RegistrationPage from '../pages/RegistrationPage';
import { CircularProgress, Box } from '@mui/material';

/**
 * Компонент для проверки необходимости регистрации
 * Показывает RegistrationPage если нужна регистрация, иначе редиректит на /login
 */
const RegistrationRoute: React.FC = () => {
  const [needsRegistration, setNeedsRegistration] = useState<boolean | null>(null);
  const [loading, setLoading] = useState(true);
  const [searchParams] = useSearchParams();
  const forceShow = searchParams.get('force') === 'true';

  useEffect(() => {
    const checkRegistration = async () => {
      try {
        console.log('RegistrationRoute: Checking registration status...');
        const result = await apiService.needsRegistration();
        console.log('RegistrationRoute: Registration status:', result);
        setNeedsRegistration(result.needs_registration);
      } catch (error: any) {
        // В случае ошибки показываем регистрацию
        console.error('RegistrationRoute: Error checking registration status:', error);
        console.error('RegistrationRoute: Error details:', {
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

  // Если регистрация нужна или принудительно показать, показываем страницу регистрации
  if (needsRegistration || forceShow) {
    console.log('RegistrationRoute: Showing registration page', { needsRegistration, forceShow });
    return <RegistrationPage />;
  }

  // Если регистрация не нужна, редиректим на логин
  console.log('RegistrationRoute: Registration not needed, redirecting to login');
  return <Navigate to="/login" replace />;
};

export default RegistrationRoute;
