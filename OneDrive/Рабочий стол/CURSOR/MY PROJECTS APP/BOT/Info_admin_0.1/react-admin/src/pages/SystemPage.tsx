import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  CircularProgress,
  Alert,
  Chip,
  IconButton,
  Tooltip,
  Button,
  Divider,
  Paper,
  List,
} from '@mui/material';
import {
  CheckCircle,
  Error,
  Warning,
  Refresh,
  Storage,
  SmartToy,
  PlayArrow,
  Stop,
  RestartAlt,
  Description,
  Dns,
  Update,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { MigrationStatus, Migration, ApplyMigrationsResponse } from '../types';

interface SystemStatus {
  database: {
    status: 'online' | 'offline' | 'error';
    connection_time?: number;
    last_check?: string;
  };
  bot: {
    status: 'running' | 'stopped' | 'error';
    uptime?: string;
    last_activity?: string;
    is_running?: boolean;
  };
  stats: {
    total_users: number;
    active_users: number;
    total_content: number;
    active_content: number;
    total_sections: number;
    total_categories: number;
  };
}

const SystemPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());
  const [botActionLoading, setBotActionLoading] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [showLogs, setShowLogs] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [migrationStatus, setMigrationStatus] = useState<MigrationStatus | null>(null);
  const [migrationLoading, setMigrationLoading] = useState(false);
  const [applyingMigrations, setApplyingMigrations] = useState(false);

  const loadSystemStatus = async () => {
    try {
      setError(null);
      const isRefreshing = refreshing;
      if (!isRefreshing) setLoading(true);

      // Загружаем статистику
      const statsResponse = await apiService.getStats();
      
      // Получаем статус бота через API
      let botStatus: {
        status: 'running' | 'stopped' | 'error';
        is_running?: boolean;
        uptime?: string;
        last_activity?: string;
      } = {
        status: 'stopped',
        is_running: false,
      };

      try {
        const botStatusResponse = await apiService.getBotStatus();
        if (botStatusResponse) {
          botStatus = {
            status: botStatusResponse.is_running ? 'running' : 'stopped',
            is_running: botStatusResponse.is_running || false,
            uptime: botStatusResponse.uptime,
            last_activity: botStatusResponse.last_activity || botStatusResponse.start_time,
          };
        }
      } catch (err) {
        console.warn('Bot status not available:', err);
        // Пробуем получить из stats
        if ((statsResponse as any).bot_status) {
          botStatus = {
            status: (statsResponse as any).bot_status.is_running ? 'running' : 'stopped',
            is_running: (statsResponse as any).bot_status.is_running || false,
            uptime: (statsResponse as any).bot_status.uptime,
            last_activity: (statsResponse as any).bot_status.last_activity,
          };
        }
      }

      // Формируем статус системы
      const status: SystemStatus = {
        database: {
          status: 'online', // Если запрос прошел, БД работает
          connection_time: 0,
          last_check: new Date().toISOString(),
        },
        bot: botStatus,
        stats: {
          total_users: (statsResponse as any).users?.total || (statsResponse as any).users || 0,
          active_users: (statsResponse as any).users?.active_day || (statsResponse as any).active_users || 0,
          total_content: (statsResponse as any).content?.total || (statsResponse as any).contents || 0,
          active_content: (statsResponse as any).content?.active || 0,
          total_sections: (statsResponse as any).sections?.total || (statsResponse as any).sections || 0,
          total_categories: (statsResponse as any).categories?.total || (statsResponse as any).categories || 0,
        },
      };

      setSystemStatus(status);
      setLastUpdate(new Date());
    } catch (err) {
      console.error('Error loading system status:', err);
      setError('Ошибка загрузки статуса системы');
      setSystemStatus(null);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadSystemStatus();
    loadLogs();
    loadMigrationStatus();
    
    // Автообновление каждые 30 секунд
    const interval = setInterval(() => {
      setRefreshing(true);
      loadSystemStatus();
      loadMigrationStatus();
    }, 30000);

    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleRefresh = () => {
    setRefreshing(true);
    loadSystemStatus();
  };

  const handleBotAction = async (action: 'start' | 'stop' | 'restart') => {
    try {
      setBotActionLoading(true);
      setError(null);
      setSuccessMessage(null);
      
      let response;
      const actionText = action === 'start' ? 'запуске' : action === 'stop' ? 'остановке' : 'перезапуске';
      const successText = action === 'start' ? 'запущен' : action === 'stop' ? 'остановлен' : 'перезапущен';
      
      switch (action) {
        case 'start':
          response = await apiService.startBot();
          break;
        case 'stop':
          response = await apiService.stopBot();
          break;
        case 'restart':
          response = await apiService.restartBot();
          break;
      }

      if (response && response.success) {
        setSuccessMessage(`✅ Бот успешно ${successText}! Статус обновлен в базе данных.`);
        setError(null);
        
        // Обновляем статус через небольшую задержку
        setTimeout(async () => {
          await loadSystemStatus();
        }, 1000);
      } else {
        const errorMsg = response?.message || `Ошибка при ${actionText} бота`;
        setError(errorMsg);
        setSuccessMessage(null);
      }
    } catch (err: any) {
      console.error(`Error ${action}ing bot:`, err);
      const errorMsg = err?.response?.data?.detail || err?.message || `Ошибка при ${action === 'start' ? 'запуске' : action === 'stop' ? 'остановке' : 'перезапуске'} бота`;
      setError(errorMsg);
      setSuccessMessage(null);
    } finally {
      setBotActionLoading(false);
    }
  };

  const loadLogs = async () => {
    // Заглушка для логов - в реальности нужно получить через API
    // Пока показываем моковые логи
    const mockLogs = [
      `${new Date().toLocaleString()} - INFO: Bot started successfully`,
      `${new Date(Date.now() - 60000).toLocaleString()} - INFO: Processing message from user 123456`,
      `${new Date(Date.now() - 120000).toLocaleString()} - WARNING: Rate limit reached for user 123456`,
      `${new Date(Date.now() - 180000).toLocaleString()} - INFO: Content updated: Section "Test"`,
    ];
    setLogs(mockLogs);
  };

  const loadMigrationStatus = async () => {
    try {
      setMigrationLoading(true);
      const status = await apiService.getMigrationStatus();
      setMigrationStatus(status);
    } catch (err: any) {
      console.error('Error loading migration status:', err);
      setError(err?.response?.data?.detail || err?.message || 'Ошибка загрузки статуса миграций');
    } finally {
      setMigrationLoading(false);
    }
  };

  const handleApplyMigrations = async () => {
    if (!migrationStatus || migrationStatus.pending_count === 0) {
      return;
    }

    if (!window.confirm(`Применить ${migrationStatus.pending_count} миграций?`)) {
      return;
    }

    try {
      setApplyingMigrations(true);
      setError(null);
      const result: ApplyMigrationsResponse = await apiService.applyAllMigrations();
      
      if (result.success) {
        setSuccessMessage(
          `Успешно применено ${result.successful} из ${result.total} миграций`
        );
        // Перезагружаем статус миграций
        await loadMigrationStatus();
        // Перезагружаем статус системы
        await loadSystemStatus();
      } else {
        setError(
          `Применено ${result.successful} из ${result.total} миграций. Ошибки: ${result.failed}`
        );
      }
    } catch (err: any) {
      console.error('Error applying migrations:', err);
      setError(err?.response?.data?.detail || err?.message || 'Ошибка применения миграций');
    } finally {
      setApplyingMigrations(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online':
      case 'running':
        return 'success';
      case 'offline':
      case 'stopped':
        return 'error';
      case 'error':
        return 'error';
      default:
        return 'warning';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'online':
      case 'running':
        return <CheckCircle color="success" />;
      case 'offline':
      case 'stopped':
        return <Error color="error" />;
      case 'error':
        return <Error color="error" />;
      default:
        return <Warning color="warning" />;
    }
  };

  const formatUptime = (uptime?: string) => {
    if (!uptime) return 'Недоступно';
    // Простое форматирование, можно улучшить
    return uptime;
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1" sx={{ fontWeight: 600 }}>
          Мониторинг системы
        </Typography>
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <Typography variant="body2" color="text.secondary">
            Обновлено: {lastUpdate.toLocaleTimeString()}
          </Typography>
          <Tooltip title="Обновить">
            <IconButton onClick={handleRefresh} disabled={refreshing} color="primary">
              <Refresh sx={{ animation: refreshing ? 'spin 1s linear infinite' : 'none' }} />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {successMessage && (
        <Alert severity="success" sx={{ mb: 3 }} onClose={() => setSuccessMessage(null)}>
          {successMessage}
        </Alert>
      )}

      {systemStatus && (
        <>
          {/* Статус сервисов */}
          <Grid container spacing={3} sx={{ mb: 3 }}>
            <Grid item xs={12} md={6}>
              <Card
                sx={{
                  background: isDarkMode
                    ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                    : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
                  border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                }}
              >
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                    <Storage sx={{ fontSize: 24, mr: 1, color: 'primary.main' }} />
                    <Typography variant="h6" sx={{ fontWeight: 600 }}>
                      База данных
                    </Typography>
                  </Box>
                  
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      {getStatusIcon(systemStatus.database.status)}
                      <Typography variant="body1">
                        {systemStatus.database.status === 'online' ? 'Онлайн' : 'Офлайн'}
                      </Typography>
                    </Box>
                    <Chip
                      label={systemStatus.database.status === 'online' ? 'Работает' : 'Недоступна'}
                      color={getStatusColor(systemStatus.database.status) as any}
                      size="small"
                    />
                  </Box>

                  {systemStatus.database.last_check && (
                    <Typography variant="caption" color="text.secondary">
                      Последняя проверка: {new Date(systemStatus.database.last_check).toLocaleString()}
                    </Typography>
                  )}
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6}>
              <Card
                sx={{
                  background: isDarkMode
                    ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                    : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
                  border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                }}
              >
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                    <SmartToy sx={{ fontSize: 24, mr: 1, color: 'primary.main' }} />
                    <Typography variant="h6" sx={{ fontWeight: 600 }}>
                      Telegram Bot
                    </Typography>
                  </Box>
                  
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      {getStatusIcon(systemStatus.bot.status)}
                      <Typography variant="body1">
                        {systemStatus.bot.status === 'running' ? 'Запущен' : 'Остановлен'}
                      </Typography>
                    </Box>
                    <Chip
                      label={systemStatus.bot.status === 'running' ? 'Активен' : 'Неактивен'}
                      color={getStatusColor(systemStatus.bot.status) as any}
                      size="small"
                    />
                  </Box>

                  {systemStatus.bot.uptime && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                      Время работы: {formatUptime(systemStatus.bot.uptime)}
                    </Typography>
                  )}
                  {systemStatus.bot.last_activity && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 2 }}>
                      Последняя активность: {new Date(systemStatus.bot.last_activity).toLocaleString()}
                    </Typography>
                  )}

                  <Divider sx={{ my: 2 }} />

                  <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
                    Управление ботом
                  </Typography>
                  
                  <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                    <Button
                      variant="contained"
                      color="success"
                      size="small"
                      startIcon={botActionLoading ? <CircularProgress size={16} /> : <PlayArrow />}
                      onClick={() => handleBotAction('start')}
                      disabled={botActionLoading || systemStatus.bot.status === 'running'}
                    >
                      Запустить
                    </Button>
                    <Button
                      variant="contained"
                      color="error"
                      size="small"
                      startIcon={botActionLoading ? <CircularProgress size={16} /> : <Stop />}
                      onClick={() => handleBotAction('stop')}
                      disabled={botActionLoading || systemStatus.bot.status === 'stopped'}
                    >
                      Остановить
                    </Button>
                    <Button
                      variant="outlined"
                      color="primary"
                      size="small"
                      startIcon={botActionLoading ? <CircularProgress size={16} /> : <RestartAlt />}
                      onClick={() => handleBotAction('restart')}
                      disabled={botActionLoading}
                    >
                      Перезапустить
                    </Button>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Миграции БД */}
          <Grid container spacing={3} sx={{ mb: 3 }}>
            <Grid item xs={12}>
              <Card
                sx={{
                  background: isDarkMode
                    ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                    : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
                  border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                }}
              >
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Dns sx={{ fontSize: 24, color: 'primary.main' }} />
                      <Typography variant="h6" sx={{ fontWeight: 600 }}>
                        Миграции базы данных
                      </Typography>
                    </Box>
                    <Box sx={{ display: 'flex', gap: 1 }}>
                      <IconButton
                        size="small"
                        onClick={loadMigrationStatus}
                        disabled={migrationLoading}
                        color="primary"
                      >
                        {migrationLoading ? <CircularProgress size={20} /> : <Refresh />}
                      </IconButton>
                    </Box>
                  </Box>

                  {migrationLoading ? (
                    <Box sx={{ display: 'flex', justifyContent: 'center', py: 3 }}>
                      <CircularProgress />
                    </Box>
                  ) : migrationStatus ? (
                    <>
                      <Box sx={{ display: 'flex', gap: 2, mb: 3, flexWrap: 'wrap' }}>
                        <Chip
                          icon={<CheckCircle />}
                          label={`Применено: ${migrationStatus.applied_count}`}
                          color="success"
                          variant="outlined"
                        />
                        <Chip
                          icon={migrationStatus.pending_count > 0 ? <Warning /> : <CheckCircle />}
                          label={`Ожидает: ${migrationStatus.pending_count}`}
                          color={migrationStatus.pending_count > 0 ? 'warning' : 'success'}
                          variant="outlined"
                        />
                      </Box>

                      {migrationStatus.pending_count > 0 && (
                        <>
                          <Alert severity="warning" sx={{ mb: 2 }}>
                            Обнаружено {migrationStatus.pending_count} миграций, требующих применения.
                            Рекомендуется применить их перед использованием системы.
                          </Alert>

                          <Box sx={{ mb: 2 }}>
                            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
                              Ожидающие миграции:
                            </Typography>
                            <List sx={{ bgcolor: isDarkMode ? '#1e1e1e' : '#f5f5f5', borderRadius: 1, p: 1 }}>
                              {migrationStatus.pending_migrations.map((migration: Migration) => (
                                <Box
                                  key={migration.version}
                                  sx={{
                                    p: 1.5,
                                    mb: 1,
                                    borderRadius: 1,
                                    bgcolor: isDarkMode ? '#2c2c2c' : '#ffffff',
                                    border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                                  }}
                                >
                                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                                    {migration.name}
                                  </Typography>
                                  {migration.description && (
                                    <Typography variant="caption" color="text.secondary">
                                      {migration.description}
                                    </Typography>
                                  )}
                                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                                    Версия: {migration.version}
                                  </Typography>
                                </Box>
                              ))}
                            </List>
                          </Box>

                          <Button
                            variant="contained"
                            color="warning"
                            startIcon={applyingMigrations ? <CircularProgress size={16} /> : <Update />}
                            onClick={handleApplyMigrations}
                            disabled={applyingMigrations}
                            fullWidth
                          >
                            {applyingMigrations ? 'Применение миграций...' : `Применить все миграции (${migrationStatus.pending_count})`}
                          </Button>
                        </>
                      )}

                      {migrationStatus.pending_count === 0 && (
                        <Alert severity="success">
                          Все миграции применены. База данных актуальна.
                        </Alert>
                      )}

                      {migrationStatus.error && (
                        <Alert severity="error" sx={{ mt: 2 }}>
                          Ошибка: {migrationStatus.error}
                        </Alert>
                      )}
                    </>
                  ) : (
                    <Alert severity="info">Не удалось загрузить статус миграций</Alert>
                  )}
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Статистика */}
          <Grid container spacing={3} sx={{ mb: 3 }}>
            <Grid item xs={12}>
              <Card
                sx={{
                  background: isDarkMode
                    ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                    : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
                  border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                }}
              >
                <CardContent>
                  <Typography variant="h6" sx={{ fontWeight: 600, mb: 3 }}>
                    Статистика системы
      </Typography>

                  <Grid container spacing={3}>
                    <Grid item xs={12} sm={6} md={4}>
                      <Box sx={{ textAlign: 'center' }}>
                        <Typography variant="h4" sx={{ fontWeight: 700, color: '#2196f3', mb: 1 }}>
                          {systemStatus.stats.total_users}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Всего пользователей
                        </Typography>
                        <Typography variant="caption" color="success.main" sx={{ display: 'block', mt: 0.5 }}>
                          Активных: {systemStatus.stats.active_users}
                        </Typography>
                      </Box>
                    </Grid>
                    
                    <Grid item xs={12} sm={6} md={4}>
                      <Box sx={{ textAlign: 'center' }}>
                        <Typography variant="h4" sx={{ fontWeight: 700, color: '#4caf50', mb: 1 }}>
                          {systemStatus.stats.total_content}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Всего контента
                        </Typography>
                        <Typography variant="caption" color="success.main" sx={{ display: 'block', mt: 0.5 }}>
                          Активного: {systemStatus.stats.active_content}
                        </Typography>
                      </Box>
                    </Grid>
                    
                    <Grid item xs={12} sm={6} md={4}>
                      <Box sx={{ textAlign: 'center' }}>
                        <Typography variant="h4" sx={{ fontWeight: 700, color: '#ff9800', mb: 1 }}>
                          {systemStatus.stats.total_sections}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Разделов
                        </Typography>
                        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                          Категорий: {systemStatus.stats.total_categories}
                        </Typography>
                      </Box>
                    </Grid>
                  </Grid>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Логи системы */}
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Card
                sx={{
                  background: isDarkMode
                    ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                    : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
                  border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                }}
              >
        <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Description sx={{ fontSize: 24, color: 'primary.main' }} />
                      <Typography variant="h6" sx={{ fontWeight: 600 }}>
                        Логи системы
                      </Typography>
                    </Box>
                    <Button
                      variant="outlined"
                      size="small"
                      onClick={() => {
                        setShowLogs(!showLogs);
                        if (!showLogs) {
                          loadLogs();
                        }
                      }}
                    >
                      {showLogs ? 'Скрыть' : 'Показать'} логи
                    </Button>
                  </Box>

                  {showLogs && (
                    <Paper
                      sx={{
                        p: 2,
                        backgroundColor: isDarkMode ? '#1a1a1a' : '#f5f5f5',
                        maxHeight: 400,
                        overflow: 'auto',
                        fontFamily: 'monospace',
                        fontSize: '0.875rem',
                      }}
                    >
                      {logs.length > 0 ? (
                        logs.map((log, index) => (
                          <Typography
                            key={index}
                            variant="body2"
                            sx={{
                              color: log.includes('ERROR') ? 'error.main' :
                                     log.includes('WARNING') ? 'warning.main' :
                                     log.includes('INFO') ? 'info.main' : 'text.primary',
                              mb: 0.5,
                              whiteSpace: 'pre-wrap',
                            }}
                          >
                            {log}
                          </Typography>
                        ))
                      ) : (
                        <Typography variant="body2" color="text.secondary">
                          Логи отсутствуют
                        </Typography>
                      )}
                    </Paper>
                  )}

                  {!showLogs && (
                    <Typography variant="body2" color="text.secondary">
                      Нажмите "Показать логи" для просмотра системных логов
          </Typography>
                  )}
        </CardContent>
      </Card>
            </Grid>
          </Grid>
        </>
      )}
    </Box>
  );
};

export default SystemPage;
