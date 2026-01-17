import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  TextField,
  Button,
  Alert,
  CircularProgress,
  Link,
  Tab,
  Tabs,
  IconButton,
  InputAdornment,
} from '@mui/material';
import { Telegram, Key, Visibility, VisibilityOff } from '@mui/icons-material';
import { apiService } from '../services/api';
import { setSessionKey, setAdminIds } from '../utils/session';

const LoginPage: React.FC = () => {
  const [telegramId, setTelegramId] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [botUsername, setBotUsername] = useState<string | null>(null);
  const [tabValue, setTabValue] = useState(0);
  const [needsRegistration, setNeedsRegistration] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    // Загружаем информацию о боте для Telegram Widget
    loadBotInfo();
    
    // Проверяем необходимость регистрации
    checkRegistrationStatus();
    
    // Настраиваем глобальную функцию для обработки авторизации через Telegram
    // Это должно быть глобальной функцией для работы с Telegram Widget
    (window as any).onTelegramAuth = handleTelegramAuth;
    
    return () => {
      // Очищаем глобальную функцию при размонтировании
      delete (window as any).onTelegramAuth;
    };
  }, []);

  useEffect(() => {
    // Загружаем скрипт Telegram Widget когда известен username бота
    // Согласно документации: https://core.telegram.org/widgets/login
    if (botUsername && tabValue === 0) {
      const container = document.getElementById('telegram-login-container');
      if (!container) return;
      
      // Очищаем контейнер перед добавлением нового виджета
      container.innerHTML = '';
      
      // Создаем скрипт Telegram Login Widget
      const script = document.createElement('script');
      script.src = 'https://telegram.org/js/telegram-widget.js?22';
      script.setAttribute('data-telegram-login', botUsername);
      script.setAttribute('data-size', 'large');
      script.setAttribute('data-radius', '8');
      script.setAttribute('data-onauth', 'onTelegramAuth(user)');
      script.setAttribute('data-request-access', 'write');
      script.async = true;
      
      // Обработка ошибок загрузки виджета
      script.onerror = () => {
        console.error('Failed to load Telegram Widget');
        setError('Не удалось загрузить Telegram Login Widget. Проверьте настройки домена в BotFather.');
      };
      
      container.appendChild(script);
    }
  }, [botUsername, tabValue]);

  const checkRegistrationStatus = async () => {
    try {
      const result = await apiService.needsRegistration();
      setNeedsRegistration(result.needs_registration);
    } catch (error) {
      console.error('Error checking registration status:', error);
      // В случае ошибки не показываем кнопку регистрации
      setNeedsRegistration(false);
    }
  };

  const loadBotInfo = async () => {
    try {
      // Получаем список ботов
      const response = await apiService.getAllBots();
      if (response.success && response.bots && response.bots.length > 0) {
        // Находим активного бота
        const activeBot = response.bots.find((bot: any) => bot.is_active);
        if (activeBot && activeBot.bot_username) {
          setBotUsername(activeBot.bot_username);
        } else if (response.bots[0].bot_username) {
          // Если нет активного, берем первого с username
          setBotUsername(response.bots[0].bot_username);
        }
      }
    } catch (err) {
      console.error('Error loading bot info:', err);
      // Не показываем ошибку пользователю, просто скрываем Telegram Widget
    }
  };

  const handleTelegramAuth = async (user: any) => {
    try {
      setLoading(true);
      setError(null);
      
      // Проверяем наличие обязательных полей от Telegram Widget
      // Согласно документации: id, first_name, last_name, username, photo_url, auth_date, hash
      if (!user || !user.id || !user.hash) {
        setError('Неполные данные от Telegram. Попробуйте еще раз.');
        return;
      }
      
      // Отправляем все данные от Telegram на сервер для проверки
      // Сервер проверит hash и валидность данных
      const result = await apiService.loginWithTelegram(user);
      
      const sessionKey = result?.session_key || result?.data?.session_key;
      const adminPayload = result?.admin || result?.data?.admin;
      
      if (sessionKey) {
        setSessionKey(sessionKey);
        
        if (adminPayload) {
          setAdminIds(adminPayload.id, adminPayload.telegram_id);
          // Сохраняем роль пользователя
          const role = adminPayload.is_super_admin ? 'super_admin' : (adminPayload.role || 'admin');
          localStorage.setItem('userRole', role);
        }
        
        const from = (location.state as any)?.from?.pathname || '/';
        navigate(from, { replace: true });
      } else {
        setError('Не удалось получить session_key. Проверьте права администратора.');
      }
    } catch (err: any) {
      if (err?.status === 403) {
        setError('Доступ запрещён. Только администраторы могут войти в систему.');
      } else if (err?.status === 401) {
        const errorMessage = err?.detail || err?.message;
        if (errorMessage?.includes('domain') || errorMessage?.includes('invalid')) {
          setError('Ошибка настройки домена. Настройте домен в BotFather согласно инструкции выше.');
        } else {
          setError('Ошибка авторизации. Проверьте данные Telegram и настройки домена.');
        }
      } else {
        setError(err?.detail || err?.message || 'Ошибка авторизации через Telegram');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const idNumber = Number(telegramId);
    if (!idNumber || Number.isNaN(idNumber)) {
      setError('Введите корректный Telegram ID (число)');
      return;
    }

    try {
      setLoading(true);
      // Передаем пароль, если он указан
      const result = await apiService.login(idNumber, password || undefined);
      
      const sessionKey =
        (result as any)?.session_key ||
        (result as any)?.data?.session_key ||
        (result as any)?.data?.sessionKey ||
        (result as any)?.sessionKey;
      const adminPayload =
        (result as any)?.admin ||
        (result as any)?.data?.admin ||
        null;
        
      if (sessionKey) {
        setSessionKey(sessionKey);
        
        if (adminPayload) {
          setAdminIds(adminPayload.id, adminPayload.telegram_id);
          localStorage.setItem('userRole', adminPayload.role || adminPayload.is_super_admin ? 'super_admin' : 'editor');
        }
        
        const from = (location.state as any)?.from?.pathname || '/';
        navigate(from, { replace: true });
      } else {
        setError('Не удалось получить session_key. Проверьте права администратора.');
      }
    } catch (err: any) {
      if (err?.status === 401) {
        const errorMessage = err?.detail || err?.message;
        if (errorMessage?.includes('пароль') || errorMessage?.includes('password')) {
          setError(errorMessage);
        } else if (errorMessage?.includes('не установлен')) {
          setError('Пароль не установлен. Используйте Telegram Widget для входа или обратитесь к администратору.');
        } else {
          setError('ID не найден в списке администраторов или неверный пароль. Обратитесь к владельцу бота.');
        }
      } else {
        setError(err?.detail || err?.message || 'Ошибка авторизации');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        p: 2,
      }}
    >
      <Card sx={{ width: 480, maxWidth: '100%' }}>
        <CardContent sx={{ p: 4 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Вход в админ-панель
            </Typography>
            {needsRegistration && (
              <Button
                variant="outlined"
                size="small"
                startIcon={<Telegram />}
                onClick={() => navigate('/registration')}
                sx={{ textTransform: 'none' }}
              >
                Регистрация
              </Button>
            )}
          </Box>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 3, textAlign: 'center' }}>
            Выберите способ авторизации
          </Typography>

          {error && (
            <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
              {error}
            </Alert>
          )}

          <Tabs 
            value={tabValue} 
            onChange={(_, newValue) => setTabValue(newValue)} 
            centered
            sx={{ mb: 3 }}
          >
            <Tab 
              icon={<Telegram />} 
              label="Telegram" 
              iconPosition="start"
            />
            <Tab 
              icon={<Key />} 
              label="Telegram ID" 
              iconPosition="start"
            />
          </Tabs>

          {tabValue === 0 && (
            <Box>
              {botUsername ? (
                <>
                  <Alert severity="info" sx={{ mb: 3 }}>
                    <Typography variant="body2">
                      <strong>Безопасный вход через Telegram</strong>
                    </Typography>
                    <Typography variant="caption" display="block" sx={{ mt: 0.5 }}>
                      • Не нужно запоминать пароли<br />
                      • Официальная авторизация от Telegram<br />
                      • Защита от несанкционированного доступа
                    </Typography>
                  </Alert>

                  {/* Показываем предупреждение о необходимости настройки домена */}
                  <Alert severity="warning" sx={{ mb: 2 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600, mb: 1 }}>
                      ⚠️ Требуется настройка домена
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 1 }}>
                      Для работы Telegram Login Widget необходимо настроить домен вашего бота через BotFather:
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      1. Откройте <Link href="https://t.me/BotFather" target="_blank" rel="noreferrer">@BotFather</Link> в Telegram
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      2. Отправьте команду <code>/setdomain</code> или <code>/newapp</code>
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      3. Выберите вашего бота из списка
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      4. Укажите домен вашего приложения
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mt: 1, fontStyle: 'italic' }}>
                      После настройки домена обновите страницу
                    </Typography>
                  </Alert>

                  <Box 
                    id="telegram-login-container" 
                    sx={{ 
                      display: 'flex', 
                      justifyContent: 'center',
                      alignItems: 'center',
                      minHeight: 50,
                      my: 2
                    }} 
                  />

                  {/* Обработка ошибки "Bot domain invalid" */}
                  {error && (error.toLowerCase().includes('domain') || error.toLowerCase().includes('invalid')) && (
                    <Alert severity="error" sx={{ mb: 2 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600, mb: 1 }}>
                        ❌ Ошибка настройки домена
                      </Typography>
                      <Typography variant="caption" component="div">
                        Необходимо настроить домен для вашего бота через BotFather
                      </Typography>
                      <Typography variant="caption" component="div" sx={{ mt: 1 }}>
                        Следуйте инструкциям выше или используйте альтернативный способ входа
                      </Typography>
                    </Alert>
                  )}

                  {loading && (
                    <Box sx={{ display: 'flex', justifyContent: 'center', mt: 2 }}>
                      <CircularProgress size={24} />
                      <Typography variant="body2" sx={{ ml: 2 }}>
                        Авторизация...
                      </Typography>
                    </Box>
                  )}

                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block', textAlign: 'center', mt: 3 }}>
                    Нажмите кнопку выше для входа через Telegram
                  </Typography>

                  <Button
                    fullWidth
                    variant="outlined"
                    onClick={() => setTabValue(1)}
                    sx={{ mt: 2 }}
                  >
                    Использовать вход по Telegram ID
                  </Button>
                </>
              ) : (
                <>
                  <Alert severity="warning" sx={{ mb: 2 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600, mb: 1 }}>
                      ⚠️ Telegram Widget недоступен
                    </Typography>
                    <Typography variant="body2" sx={{ mb: 1 }}>
                      <strong>Причина:</strong> У бота отсутствует username
                    </Typography>
                    <Typography variant="caption" display="block" sx={{ mb: 2 }}>
                      Для использования безопасного входа через Telegram необходимо установить username боту.
                    </Typography>
                  </Alert>

                  <Alert severity="info" sx={{ mb: 2 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600, mb: 1 }}>
                      📋 Как установить username боту:
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      1. Откройте <Link href="https://t.me/BotFather" target="_blank" rel="noreferrer">@BotFather</Link> в Telegram
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      2. Отправьте команду <code>/setusername</code>
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      3. Выберите вашего бота из списка
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mb: 0.5 }}>
                      4. Укажите username для вашего бота
                    </Typography>
                    <Typography variant="caption" component="div" sx={{ mt: 1, fontStyle: 'italic' }}>
                      После установки username обновите страницу
                    </Typography>
                  </Alert>

                  <Button
                    fullWidth
                    variant="outlined"
                    onClick={() => setTabValue(1)}
                    sx={{ mt: 2 }}
                  >
                    Использовать вход по Telegram ID
                  </Button>
                </>
              )}
            </Box>
          )}

          {tabValue === 1 && (
            <form onSubmit={handleSubmit}>
              <TextField
                fullWidth
                label="Telegram ID"
                value={telegramId}
                onChange={(e) => setTelegramId(e.target.value)}
                margin="normal"
                inputProps={{ inputMode: 'numeric', pattern: '[0-9]*' }}
                placeholder="123456789"
              />

              <TextField
                fullWidth
                label="Пароль"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                margin="normal"
                InputProps={{
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton
                        onClick={() => setShowPassword(!showPassword)}
                        edge="end"
                        size="small"
                      >
                        {showPassword ? <VisibilityOff /> : <Visibility />}
                      </IconButton>
                    </InputAdornment>
                  ),
                }}
                helperText="Пароль требуется для входа через Telegram ID"
              />

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, my: 2 }}>
                <Link
                  href="https://t.me/userinfobot"
                  target="_blank"
                  rel="noreferrer"
                  underline="hover"
                  sx={{ fontSize: 14 }}
                >
                  Узнать свой Telegram ID через @userinfobot
                </Link>
              </Box>

              <Button
                fullWidth
                type="submit"
                variant="contained"
                sx={{ mt: 2 }}
                disabled={loading}
                startIcon={loading ? <CircularProgress size={16} /> : undefined}
              >
                {loading ? 'Вход...' : 'Войти'}
              </Button>

              <Alert severity="warning" sx={{ mt: 2 }}>
                <Typography variant="caption">
                  ⚠️ Вход по ID менее безопасен. Рекомендуется использовать Telegram Widget.
                </Typography>
              </Alert>
            </form>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default LoginPage;

