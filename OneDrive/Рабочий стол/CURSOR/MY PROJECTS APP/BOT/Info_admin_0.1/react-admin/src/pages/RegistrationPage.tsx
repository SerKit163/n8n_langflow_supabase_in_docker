import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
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
  IconButton,
  InputAdornment,
  Accordion,
  AccordionSummary,
  AccordionDetails,
} from '@mui/material';
import { Visibility, VisibilityOff, ExpandMore, Telegram, Info } from '@mui/icons-material';
import { apiService } from '../services/api';
import { setSessionKey, setAdminIds } from '../utils/session';

const RegistrationPage: React.FC = () => {
  const [telegramId, setTelegramId] = useState('');
  const [botToken, setBotToken] = useState('');
  const [password, setPassword] = useState('');
  const [passwordConfirm, setPasswordConfirm] = useState('');
  const [showBotToken, setShowBotToken] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showPasswordConfirm, setShowPasswordConfirm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  // Логирование для отладки
  React.useEffect(() => {
    console.log('RegistrationPage mounted');
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Валидация
    const idNumber = Number(telegramId);
    if (!idNumber || Number.isNaN(idNumber)) {
      setError('Введите корректный Telegram ID (число)');
      return;
    }

    if (!botToken.trim()) {
      setError('Введите токен бота');
      return;
    }

    if (!password) {
      setError('Введите пароль');
      return;
    }

    if (password.length < 8) {
      setError('Пароль должен содержать минимум 8 символов');
      return;
    }

    if (password !== passwordConfirm) {
      setError('Пароли не совпадают');
      return;
    }

    try {
      setLoading(true);
      const result = await apiService.register(idNumber, botToken.trim(), password, passwordConfirm);
      
      if (result.success) {
        // Если есть session_key, автоматически входим
        if (result.session_key) {
          setSessionKey(result.session_key);
          
          if (result.admin) {
            setAdminIds(result.admin.id, result.admin.telegram_id);
            const role = result.admin.is_super_admin ? 'super_admin' : (result.admin.role || 'admin');
            localStorage.setItem('userRole', role);
          }
          
          navigate('/', { replace: true });
        } else {
          // Если нет session_key, перенаправляем на страницу входа
          navigate('/login', { replace: true });
        }
      } else {
        setError(result.message || 'Ошибка регистрации');
      }
    } catch (err: any) {
      if (err?.status === 400) {
        setError(err?.detail || err?.message || 'Ошибка валидации данных');
      } else {
        setError(err?.detail || err?.message || 'Ошибка регистрации');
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
      <Card sx={{ width: 600, maxWidth: '100%' }}>
        <CardContent sx={{ p: 4 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Регистрация суперадмина
            </Typography>
            <Button
              variant="outlined"
              size="small"
              startIcon={<Info />}
              onClick={() => navigate('/login')}
              sx={{ textTransform: 'none' }}
            >
              Уже есть аккаунт?
            </Button>
          </Box>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 3, textAlign: 'center' }}>
            Первоначальная настройка системы
          </Typography>

          <Alert severity="info" sx={{ mb: 2 }}>
            <Typography variant="body2">
              Если суперадмин уже существует, регистрация будет отклонена.
            </Typography>
          </Alert>

          {error && (
            <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit}>
            <TextField
              fullWidth
              label="Telegram ID суперадмина"
              value={telegramId}
              onChange={(e) => setTelegramId(e.target.value)}
              margin="normal"
              required
              inputProps={{ inputMode: 'numeric', pattern: '[0-9]*' }}
              placeholder="123456789"
              helperText={
                <span>
                  Узнать свой Telegram ID через{' '}
                  <Link
                    href="https://t.me/userinfobot"
                    target="_blank"
                    rel="noreferrer"
                    underline="hover"
                  >
                    @userinfobot
                  </Link>
                </span>
              }
            />

            <TextField
              fullWidth
              label="Токен бота"
              type={showBotToken ? 'text' : 'password'}
              value={botToken}
              onChange={(e) => setBotToken(e.target.value)}
              margin="normal"
              required
              InputProps={{
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton
                      onClick={() => setShowBotToken(!showBotToken)}
                      edge="end"
                      size="small"
                    >
                      {showBotToken ? <VisibilityOff /> : <Visibility />}
                    </IconButton>
                  </InputAdornment>
                ),
              }}
              helperText="Токен бота от BotFather"
            />

            <TextField
              fullWidth
              label="Пароль"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              margin="normal"
              required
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
              helperText="Минимум 8 символов"
            />

            <TextField
              fullWidth
              label="Подтверждение пароля"
              type={showPasswordConfirm ? 'text' : 'password'}
              value={passwordConfirm}
              onChange={(e) => setPasswordConfirm(e.target.value)}
              margin="normal"
              required
              InputProps={{
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton
                      onClick={() => setShowPasswordConfirm(!showPasswordConfirm)}
                      edge="end"
                      size="small"
                    >
                      {showPasswordConfirm ? <VisibilityOff /> : <Visibility />}
                    </IconButton>
                  </InputAdornment>
                ),
              }}
            />

            {/* Инструкции */}
            <Box sx={{ mt: 3, mb: 2 }}>
              <Accordion>
                <AccordionSummary expandIcon={<ExpandMore />}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Info color="primary" />
                    <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                      Как создать бота в Telegram
                    </Typography>
                  </Box>
                </AccordionSummary>
                <AccordionDetails>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
                    <Typography variant="body2" component="div">
                      <strong>1. Откройте</strong> <Link href="https://t.me/BotFather" target="_blank" rel="noreferrer">@BotFather</Link> в Telegram
                    </Typography>
                    <Typography variant="body2" component="div">
                      <strong>2. Отправьте команду</strong> <code>/newbot</code> или <code>/new</code>
                    </Typography>
                    <Typography variant="body2" component="div">
                      <strong>3. Следуйте инструкциям:</strong>
                    </Typography>
                    <Typography variant="body2" component="div" sx={{ pl: 2 }}>
                      • Укажите имя бота (например: "My Info Bot")
                    </Typography>
                    <Typography variant="body2" component="div" sx={{ pl: 2 }}>
                      • Укажите username бота (например: "my_info_bot")
                    </Typography>
                    <Typography variant="body2" component="div" sx={{ pl: 2 }}>
                      • BotFather предоставит вам токен бота
                    </Typography>
                    <Typography variant="body2" component="div" sx={{ mt: 1, fontStyle: 'italic' }}>
                      Скопируйте токен и вставьте в поле выше
                    </Typography>
                  </Box>
                </AccordionDetails>
              </Accordion>

              <Accordion sx={{ mt: 1 }}>
                <AccordionSummary expandIcon={<ExpandMore />}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Telegram color="primary" />
                    <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                      Настройка Telegram Login Widget
                    </Typography>
                  </Box>
                </AccordionSummary>
                <AccordionDetails>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
                    <Typography variant="body2" component="div">
                      После регистрации для использования безопасного входа через Telegram Widget:
                    </Typography>
                    <Typography variant="body2" component="div">
                      <strong>1. Откройте</strong> <Link href="https://t.me/BotFather" target="_blank" rel="noreferrer">@BotFather</Link>
                    </Typography>
                    <Typography variant="body2" component="div">
                      <strong>2. Отправьте команду</strong> <code>/setdomain</code> или <code>/newapp</code>
                    </Typography>
                    <Typography variant="body2" component="div">
                      <strong>3. Выберите вашего бота</strong> из списка
                    </Typography>
                    <Typography variant="body2" component="div">
                      <strong>4. Укажите домен</strong> вашего приложения (например: <code>example.com</code>)
                    </Typography>
                    <Typography variant="body2" component="div" sx={{ mt: 1 }}>
                      <Link href="https://core.telegram.org/widgets/login" target="_blank" rel="noreferrer">
                        Подробная документация Telegram Login Widget
                      </Link>
                    </Typography>
                  </Box>
                </AccordionDetails>
              </Accordion>
            </Box>

            <Button
              fullWidth
              type="submit"
              variant="contained"
              sx={{ mt: 2 }}
              disabled={loading}
              startIcon={loading ? <CircularProgress size={16} /> : undefined}
            >
              {loading ? 'Регистрация...' : 'Зарегистрироваться'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </Box>
  );
};

export default RegistrationPage;
