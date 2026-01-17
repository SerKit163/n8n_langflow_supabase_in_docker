import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  CircularProgress,
  Alert,
  Tabs,
  Tab,
  TextField,
  Button,
  Switch,
  FormControlLabel,
  Divider,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Snackbar,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  Tooltip,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Menu,
  Collapse,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Checkbox,
} from '@mui/material';
import {
  Save,
  Security,
  SmartToy,
  Settings as SettingsIcon,
  Add,
  Delete,
  Edit,
  Visibility,
  VisibilityOff,
  CheckCircle,
  Error,
  Warning,
  Info,
  ViewList,
  DeleteForever,
  FileDownload,
  FileUpload,
  CloudDownload,
  CloudUpload,
  MoreVert,
  Notifications,
  ExpandMore,
  ExpandLess,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { SystemSettings, Admin } from '../types';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`settings-tabpanel-${index}`}
      aria-labelledby={`settings-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

const SettingsPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [tabValue, setTabValue] = useState(0);
  
  // Состояние для бота (удалено - теперь используется только управление ботами)
  
  // Состояние для администраторов
  const [admins, setAdmins] = useState<Admin[]>([]);
  const [adminLoading, setAdminLoading] = useState(false);
  const [adminDialogOpen, setAdminDialogOpen] = useState(false);
  const [newAdminId, setNewAdminId] = useState('');
  const [newAdminRole, setNewAdminRole] = useState('admin');
  
  // Состояние для системных настроек
  const [systemSettings, setSystemSettings] = useState<SystemSettings>({
    auto_update_stats: true,
    development_mode: false,
    user_action_logging: true,
    error_notifications: true,
    new_user_notifications: true,
    email_notifications: false,
    notification_email: '',
    content_sort_order: 'order',
  });
  const [systemLoading, setSystemLoading] = useState(false);
  const [devModeStatus, setDevModeStatus] = useState<{ development_mode: boolean; log_level: string } | null>(null);
  
  // Состояние для настроек пагинации
  const [paginationSettings, setPaginationSettings] = useState<{
    categories_per_page: number | null;
    content_per_page: number | null;
    favorites_per_page: number | null;
  }>({
    categories_per_page: 10,
    content_per_page: 5,
    favorites_per_page: 5,
  });
  const [paginationLoading, setPaginationLoading] = useState(false);
  
  // Общее состояние
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  // Состояние для управления ботами
  const [bots, setBots] = useState<any[]>([]);
  const [botsLoading, setBotsLoading] = useState(false);
  const [botDialogOpen, setBotDialogOpen] = useState(false);
  const [editingBot, setEditingBot] = useState<any | null>(null);
  const [newBotToken, setNewBotToken] = useState('');
  const [newBotName, setNewBotName] = useState('');
  const [newBotUsername, setNewBotUsername] = useState('');
  const [testingBotId, setTestingBotId] = useState<number | null>(null);
  const [botMenuAnchor, setBotMenuAnchor] = useState<null | HTMLElement>(null);
  const [selectedBot, setSelectedBot] = useState<any | null>(null);
  const [testingToken, setTestingToken] = useState(false);
  const [testedUsername, setTestedUsername] = useState<string | null>(null);
  const [showTokenInDialog, setShowTokenInDialog] = useState(false);
  const [activeBotToken, setActiveBotToken] = useState<string | null>(null);
  const [showActiveBotToken, setShowActiveBotToken] = useState(false);
  const [loadingActiveBotToken, setLoadingActiveBotToken] = useState(false);
  
  // Состояние для настроек уведомлений
  const [notificationRecipients, setNotificationRecipients] = useState<any[]>([]);
  const [privateChannelSettings, setPrivateChannelSettings] = useState<{ channel_id?: string; channel_invite_link?: string }>({});
  const [loadingNotifications, setLoadingNotifications] = useState(false);
  const [savingNotifications, setSavingNotifications] = useState(false);
  const [testingChannel, setTestingChannel] = useState(false);
  const [channelInstructionsOpen, setChannelInstructionsOpen] = useState(false);

  // Состояние для очистки базы данных
  const [clearDbDialogOpen, setClearDbDialogOpen] = useState(false);
  const [clearDbConfirmation, setClearDbConfirmation] = useState('');
  const [clearingDb, setClearingDb] = useState(false);
  const [keepSuperAdmin, setKeepSuperAdmin] = useState(true);
  const [keepAdmins, setKeepAdmins] = useState(true);
  const [keepEditors, setKeepEditors] = useState(true);

  // Состояние для экспорта/импорта
  const [exportDialogOpen, setExportDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [exportMode, setExportMode] = useState<'quick' | 'full'>('quick');
  const [exportTemplateName, setExportTemplateName] = useState('');
  const [exportDescription, setExportDescription] = useState('');
  const [exporting, setExporting] = useState(false);
  const [importing, setImporting] = useState(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importReplaceExisting, setImportReplaceExisting] = useState(false);
  const [importUploadMedia, setImportUploadMedia] = useState(true);


  const loadAdmins = async () => {
    try {
      setAdminLoading(true);
      const response = await apiService.getAdmins();
      setAdmins(response.admins || []);
    } catch (err) {
      console.error('Error loading admins:', err);
    } finally {
      setAdminLoading(false);
    }
  };

  const loadSystemSettings = async () => {
    try {
      setSystemLoading(true);
      const response = await apiService.getSystemSettings();
      setSystemSettings({
        auto_update_stats: response.auto_update_stats ?? true,
        development_mode: response.development_mode ?? false,
        user_action_logging: response.user_action_logging ?? true,
        error_notifications: response.error_notifications ?? true,
        new_user_notifications: response.new_user_notifications ?? true,
        email_notifications: response.email_notifications ?? false,
        notification_email: response.notification_email || '',
        content_sort_order: response.content_sort_order || 'order',
      });
      
      // Загружаем статус режима разработки
      try {
        const devStatus = await apiService.getDevModeStatus();
        setDevModeStatus(devStatus);
      } catch (err) {
        console.error('Error loading dev mode status:', err);
      }
    } catch (err) {
      console.error('Error loading system settings:', err);
    } finally {
      setSystemLoading(false);
    }
  };
  
  const validateEmail = (email: string): boolean => {
    if (!email) return true; // Пустой email допустим, если уведомления выключены
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const handleSaveSystemSettings = async () => {
    try {
      // Валидация email
      if (systemSettings.email_notifications) {
        if (!systemSettings.notification_email || !systemSettings.notification_email.trim()) {
          showNotification('Введите email адрес для уведомлений', 'error');
          return;
        }
        if (!validateEmail(systemSettings.notification_email)) {
          showNotification('Введите корректный email адрес', 'error');
          return;
        }
      }
      
      setSystemLoading(true);
      await apiService.updateSystemSettings(systemSettings);
      
      // Формируем сообщение с информацией о примененной сортировке
      const sortOrderText = systemSettings.content_sort_order === 'order' ? 'По порядку (order_index)' : 
        systemSettings.content_sort_order === 'created_desc' ? 'С конца по дате создания' :
        systemSettings.content_sort_order === 'created_asc' ? 'С начала по дате создания' :
        systemSettings.content_sort_order === 'updated_desc' ? 'С конца по дате обновления' :
        systemSettings.content_sort_order === 'updated_asc' ? 'С начала по дате обновления' : 'По порядку';
      
      showNotification(
        `Системные настройки успешно сохранены. Сортировка контента: ${sortOrderText}. Настройки применены к боту.`, 
        'success'
      );
      await loadSystemSettings(); // Перезагружаем для подтверждения
      
      // Обновляем статус режима разработки
      try {
        const devStatus = await apiService.getDevModeStatus();
        setDevModeStatus(devStatus);
      } catch (err) {
        console.error('Error loading dev mode status:', err);
      }
    } catch (err) {
      console.error('Error saving system settings:', err);
      showNotification('Ошибка сохранения системных настроек', 'error');
    } finally {
      setSystemLoading(false);
    }
  };

  const loadPaginationSettings = async () => {
    try {
      setPaginationLoading(true);
      const response = await apiService.getPaginationSettings();
      if (response.success && response.settings) {
        // Конвертируем undefined в null для внутреннего состояния
        setPaginationSettings({
          categories_per_page: response.settings.categories_per_page ?? null,
          content_per_page: response.settings.content_per_page ?? null,
          favorites_per_page: response.settings.favorites_per_page ?? null,
        });
      }
    } catch (err: any) {
      console.error('Error loading pagination settings:', err);
      // Не показываем ошибку пользователю, просто используем значения по умолчанию
      // Ошибка 403 может возникать из-за проблем с сессией, но это не критично
      if (err?.status !== 403) {
        // Показываем ошибку только если это не проблема с доступом
        showNotification(`Ошибка загрузки настроек пагинации: ${err?.message || 'Неизвестная ошибка'}`, 'error');
      }
    } finally {
      setPaginationLoading(false);
    }
  };

  const loadAllSettings = async () => {
    try {
      setLoading(true);
      setError(null);
      await Promise.all([
        loadAdmins(),
        loadSystemSettings(),
        loadPaginationSettings(),
      ]);
    } catch (err) {
      console.error('Error loading settings:', err);
      setError('Ошибка загрузки настроек');
    } finally {
      setLoading(false);
    }
  };

  // Функции для управления ботами
  const loadBots = async () => {
    setBotsLoading(true);
    try {
      const response = await apiService.getAllBots();
      if (response.success) {
        setBots(response.bots || []);
      }
    } catch (error: any) {
      console.error('Error loading bots:', error);
      setSnackbar({
        open: true,
        message: `Ошибка загрузки ботов: ${error.message}`,
        severity: 'error',
      });
    } finally {
      setBotsLoading(false);
    }
  };

  const handleOpenBotDialog = (bot?: any) => {
    if (bot) {
      setEditingBot(bot);
      setNewBotName(bot.bot_name);
      setNewBotToken('');
      setNewBotUsername(bot.bot_username || '');
    } else {
      setEditingBot(null);
      setNewBotName('');
      setNewBotToken('');
      setNewBotUsername('');
    }
    setBotDialogOpen(true);
  };

  const handleCloseBotDialog = () => {
    setBotDialogOpen(false);
    setEditingBot(null);
    setNewBotName('');
    setNewBotToken('');
    setNewBotUsername('');
    setTestedUsername(null);
    setTestingToken(false);
    setShowTokenInDialog(false);
  };

  const handleTestToken = async () => {
    if (!newBotToken || newBotToken.trim() === '') {
      setSnackbar({
        open: true,
        message: 'Введите токен бота для тестирования',
        severity: 'error',
      });
      return;
    }

    setTestingToken(true);
    setTestedUsername(null);
    try {
      const response = await apiService.testBotTokenByToken(newBotToken);
      
      if (response.success && response.bot_info) {
        const username = response.bot_info.username;
        setTestedUsername(username || null);
        if (username) {
          setNewBotUsername(username);
        }
        setSnackbar({
          open: true,
          message: username 
            ? `✅ Токен валиден! Username: @${username}`
            : '✅ Токен валиден, но username не получен',
          severity: 'success',
        });
      }
    } catch (error: any) {
      console.error('Error testing token:', error);
      setTestedUsername(null);
      setSnackbar({
        open: true,
        message: `❌ Ошибка: ${error.message || 'Неверный токен или проблемы с подключением'}`,
        severity: 'error',
      });
    } finally {
      setTestingToken(false);
    }
  };

  const handleSaveBot = async () => {
    if (!newBotToken && !editingBot) {
      setSnackbar({
        open: true,
        message: 'Введите токен бота',
        severity: 'error',
      });
      return;
    }

    if (!newBotName) {
      setSnackbar({
        open: true,
        message: 'Введите название бота',
        severity: 'error',
      });
      return;
    }

    setBotsLoading(true);
    try {
      if (editingBot) {
        // Обновление
        const finalName = newBotName || newBotUsername || 'Новый бот';
        await apiService.updateBot(editingBot.id, {
          bot_name: finalName,
          bot_username: newBotUsername || undefined,
        });
        setSnackbar({
          open: true,
          message: 'Бот успешно обновлен',
          severity: 'success',
        });
      } else {
        // Создание
        const finalName = newBotName || newBotUsername || 'Новый бот';
        const response = await apiService.createBot({
          bot_token: newBotToken,
          bot_name: finalName,
          bot_username: newBotUsername || undefined,
        });
        
        if (response.success) {
          const bot = response.bot;
          const usernameMessage = bot.bot_username 
            ? `Username автоматически получен: @${bot.bot_username}` 
            : 'Username не получен (будет получен при тесте)';
          
          setSnackbar({
            open: true,
            message: `✅ Бот успешно добавлен! ${usernameMessage}`,
            severity: 'success',
          });
        }
      }

      handleCloseBotDialog();
      await loadBots();
    } catch (error: any) {
      console.error('Error saving bot:', error);
      setSnackbar({
        open: true,
        message: `Ошибка: ${error.message}`,
        severity: 'error',
      });
    } finally {
      setBotsLoading(false);
    }
  };

  const handleActivateBot = async (botId: number) => {
    setBotsLoading(true);
    try {
      await apiService.activateBot(botId);
      setSnackbar({
        open: true,
        message: 'Бот успешно активирован',
        severity: 'success',
      });
      await loadBots();
    } catch (error: any) {
      console.error('Error activating bot:', error);
      setSnackbar({
        open: true,
        message: `Ошибка активации: ${error.message}`,
        severity: 'error',
      });
    } finally {
      setBotsLoading(false);
    }
  };

  const handleDeleteBot = async (botId: number) => {
    if (!window.confirm('Вы уверены, что хотите удалить этого бота?')) {
      return;
    }

    setBotsLoading(true);
    try {
      await apiService.deleteBot(botId);
      setSnackbar({
        open: true,
        message: 'Бот успешно удален',
        severity: 'success',
      });
      await loadBots();
    } catch (error: any) {
      console.error('Error deleting bot:', error);
      setSnackbar({
        open: true,
        message: `Ошибка удаления: ${error.message}`,
        severity: 'error',
      });
    } finally {
      setBotsLoading(false);
    }
  };

  const handleTestBot = async (botId: number) => {
    const adminId = parseInt(localStorage.getItem('adminId') || '0');
    if (!adminId) {
      setSnackbar({
        open: true,
        message: 'Ошибка: не найден ID администратора',
        severity: 'error',
      });
      return;
    }

    setTestingBotId(botId);
    try {
      const response = await apiService.testBot(botId, adminId);
      
      // Username автоматически обновляется на бэкенде при тесте
      // Обновляем список ботов, чтобы увидеть новый username
      await loadBots();
      
      setSnackbar({
        open: true,
        message: `✅ Тест успешен! Проверьте сообщение в Telegram от @${response.bot_info.username}. Username автоматически обновлен.`,
        severity: 'success',
      });
    } catch (error: any) {
      console.error('Error testing bot:', error);
      setSnackbar({
        open: true,
        message: `Ошибка теста: ${error.message}`,
        severity: 'error',
      });
    } finally {
      setTestingBotId(null);
    }
  };

  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>, bot: any) => {
    setBotMenuAnchor(event.currentTarget);
    setSelectedBot(bot);
  };

  const handleMenuClose = () => {
    setBotMenuAnchor(null);
    setSelectedBot(null);
  };

  const handleMenuActivate = () => {
    if (selectedBot) {
      handleActivateBot(selectedBot.id);
    }
    handleMenuClose();
  };

  const handleMenuEdit = () => {
    if (selectedBot) {
      handleOpenBotDialog(selectedBot);
    }
    handleMenuClose();
  };

  const handleMenuDelete = () => {
    if (selectedBot) {
      handleDeleteBot(selectedBot.id);
    }
    handleMenuClose();
  };

  // Загрузка токена активного бота
  const loadActiveBotTokenIfNeeded = async () => {
    if (!loadingActiveBotToken) {
      setLoadingActiveBotToken(true);
      try {
        const activeBot = bots.find(b => b.is_active);
        if (activeBot) {
          const response = await apiService.getActiveBotToken();
          if (response.success && response.bot_token) {
            setActiveBotToken(response.bot_token);
          }
        } else {
          setActiveBotToken(null);
        }
      } catch (error: any) {
        console.error('Error loading active bot token:', error);
        setActiveBotToken(null);
      } finally {
        setLoadingActiveBotToken(false);
      }
    }
  };

  // Загрузка настроек уведомлений
  const loadNotificationSettings = async () => {
    setLoadingNotifications(true);
    try {
      // Загружаем список получателей
      const recipientsResponse = await apiService.getNotificationRecipients();
      if (recipientsResponse.success) {
        setNotificationRecipients(recipientsResponse.recipients || []);
      }
      
      // Загружаем настройки приватного канала
      const channelResponse = await apiService.getPrivateChannelSettings();
      if (channelResponse.success) {
        setPrivateChannelSettings({
          channel_id: channelResponse.channel_id || '',
          channel_invite_link: channelResponse.channel_invite_link || ''
        });
      }
    } catch (error: any) {
      console.error('Error loading notification settings:', error);
      showNotification('Ошибка загрузки настроек уведомлений', 'error');
    } finally {
      setLoadingNotifications(false);
    }
  };

  // Обновление настроек получателя
  const handleRecipientPreferenceChange = async (telegramId: number, field: 'receive_in_bot' | 'receive_in_channel', value: boolean) => {
    try {
      const recipient = notificationRecipients.find(r => r.telegram_id === telegramId);
      if (!recipient) return;
      
      const updatedPreferences = {
        receive_in_bot: field === 'receive_in_bot' ? value : recipient.receive_in_bot,
        receive_in_channel: field === 'receive_in_channel' ? value : recipient.receive_in_channel
      };
      
      await apiService.updateNotificationPreference(telegramId, updatedPreferences);
      
      // Обновляем локальное состояние
      setNotificationRecipients(prev => 
        prev.map(r => 
          r.telegram_id === telegramId 
            ? { ...r, ...updatedPreferences }
            : r
        )
      );
      
      showNotification('Настройки обновлены', 'success');
    } catch (error: any) {
      console.error('Error updating preference:', error);
      showNotification('Ошибка обновления настроек', 'error');
    }
  };

  // Сохранение настроек приватного канала
  const handleSaveChannelSettings = async () => {
    setSavingNotifications(true);
    try {
      await apiService.savePrivateChannelSettings(privateChannelSettings);
      showNotification('Настройки приватного канала сохранены', 'success');
    } catch (error: any) {
      console.error('Error saving channel settings:', error);
      showNotification('Ошибка сохранения настроек канала', 'error');
    } finally {
      setSavingNotifications(false);
    }
  };

  // Тест приватного канала
  const handleTestChannel = async () => {
    setTestingChannel(true);
    try {
      await apiService.testPrivateChannel(privateChannelSettings.channel_id, privateChannelSettings.channel_invite_link);
      showNotification('Канал успешно протестирован', 'success');
    } catch (error: any) {
      console.error('Error testing channel:', error);
      showNotification('Ошибка тестирования канала', 'error');
    } finally {
      setTestingChannel(false);
    }
  };

  const handleClearDatabase = async () => {
    if (clearDbConfirmation !== 'DELETE ALL DATA') {
      setSnackbar({
        open: true,
        message: 'Для подтверждения введите "DELETE ALL DATA"',
        severity: 'error',
      });
      return;
    }

    setClearingDb(true);
    try {
      // Если супер-админ удаляется, то автоматически удаляем всех админов и редакторов
      const finalKeepAdmins = keepSuperAdmin ? keepAdmins : false;
      const finalKeepEditors = keepSuperAdmin ? keepEditors : false;
      
      const response = await apiService.clearDatabase(
        clearDbConfirmation, 
        keepSuperAdmin,
        finalKeepAdmins,
        finalKeepEditors
      );
      
      setSnackbar({
        open: true,
        message: `База данных успешно очищена! Удалено записей: ${JSON.stringify(response.deleted_records)}`,
        severity: 'success',
      });
      
      // Закрываем диалог и очищаем поле подтверждения
      setClearDbDialogOpen(false);
      setClearDbConfirmation('');
      setKeepSuperAdmin(true);
      setKeepAdmins(true);
      setKeepEditors(true);
      
      // Если удалили супер-админа, нужно выйти из системы
      if (!keepSuperAdmin) {
        setSnackbar({
          open: true,
          message: 'База данных полностью очищена. Перенаправление на страницу входа...',
          severity: 'warning',
        });
        
        // Очищаем сессию
        localStorage.removeItem('sessionKey');
        localStorage.removeItem('adminId');
        localStorage.removeItem('telegramId');
        localStorage.removeItem('userRole');
        
        // Перенаправляем на страницу входа через 2 секунды
        setTimeout(() => {
          window.location.href = '/login';
        }, 2000);
      } else {
        // Перезагружаем все настройки
        await loadAllSettings();
      }
      
    } catch (error: any) {
      console.error('Error clearing database:', error);
      setSnackbar({
        open: true,
        message: error?.detail || error?.message || 'Ошибка очистки базы данных',
        severity: 'error',
      });
    } finally {
      setClearingDb(false);
    }
  };

  const handleExportStructure = async () => {
    if (!exportTemplateName.trim()) {
      setSnackbar({
        open: true,
        message: 'Введите название шаблона',
        severity: 'error',
      });
      return;
    }

    setExporting(true);
    try {
      const blob = await apiService.exportStructure(
        exportMode === 'full',
        exportTemplateName,
        exportDescription
      );

      // Создаём ссылку для скачивания
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${exportTemplateName}.${exportMode === 'full' ? 'zip' : 'json'}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);

      setSnackbar({
        open: true,
        message: `Структура успешно экспортирована: ${exportTemplateName}.${exportMode === 'full' ? 'zip' : 'json'}`,
        severity: 'success',
      });

      setExportDialogOpen(false);
      setExportTemplateName('');
      setExportDescription('');
      setExportMode('quick');
    } catch (error: any) {
      console.error('Error exporting structure:', error);
      setSnackbar({
        open: true,
        message: error?.message || 'Ошибка экспорта структуры',
        severity: 'error',
      });
    } finally {
      setExporting(false);
    }
  };

  const handleImportStructure = async () => {
    if (!importFile) {
      setSnackbar({
        open: true,
        message: 'Выберите файл для импорта',
        severity: 'error',
      });
      return;
    }

    setImporting(true);
    try {
      const result = await apiService.importStructure(
        importFile,
        importReplaceExisting,
        importUploadMedia
      );

      if (result.success) {
        setSnackbar({
          open: true,
          message: `Структура успешно импортирована! Импортировано: ${JSON.stringify(result.imported)}`,
          severity: 'success',
        });

        setImportDialogOpen(false);
        setImportFile(null);
        setImportReplaceExisting(false);
        setImportUploadMedia(true);

        // Перезагружаем все настройки
        await loadAllSettings();
      } else {
        setSnackbar({
          open: true,
          message: `Ошибка импорта: ${result.message || 'Неизвестная ошибка'}`,
          severity: 'error',
        });
      }
    } catch (error: any) {
      console.error('Error importing structure:', error);
      setSnackbar({
        open: true,
        message: error?.message || 'Ошибка импорта структуры',
        severity: 'error',
      });
    } finally {
      setImporting(false);
    }
  };

  useEffect(() => {
    loadAllSettings();
    loadBots();
  }, []);

  // Автоматически загружаем токен активного бота после загрузки списка ботов
  useEffect(() => {
    if (bots.length > 0 && tabValue === 0) {
      const activeBot = bots.find(b => b.is_active);
      if (activeBot && !activeBotToken) {
        loadActiveBotTokenIfNeeded();
      } else if (!activeBot) {
        setActiveBotToken(null);
      }
    }
  }, [bots, tabValue]);

  // Автоматически удаляем админов и редакторов, если удаляется супер-админ
  useEffect(() => {
    if (!keepSuperAdmin) {
      setKeepAdmins(false);
      setKeepEditors(false);
    }
  }, [keepSuperAdmin]);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
    // Загружаем настройки уведомлений при переходе на таб
    if (newValue === 4) { // Таб "Уведомления" будет 4-м (0-3 уже есть)
      loadNotificationSettings();
      loadActiveBotTokenIfNeeded();
    }
  };


  const handleAddAdmin = async () => {
    try {
      setAdminLoading(true);
      const telegramId = parseInt(newAdminId);
      if (isNaN(telegramId)) {
        showNotification('Введите корректный Telegram ID', 'error');
        return;
      }
      
      await apiService.createAdmin(telegramId, newAdminRole);
      showNotification('Администратор успешно добавлен', 'success');
      setAdminDialogOpen(false);
      setNewAdminId('');
      setNewAdminRole('admin');
      await loadAdmins();
    } catch (err) {
      console.error('Error adding admin:', err);
      showNotification('Ошибка добавления администратора', 'error');
    } finally {
      setAdminLoading(false);
    }
  };

  const handleToggleAdmin = async (adminId: number) => {
    try {
      await apiService.toggleAdmin(adminId);
      showNotification('Статус администратора обновлен', 'success');
      await loadAdmins();
    } catch (err) {
      console.error('Error toggling admin:', err);
      showNotification('Ошибка изменения статуса администратора', 'error');
    }
  };

  const handleDeleteAdmin = async (adminId: number) => {
    if (window.confirm('Вы уверены, что хотите удалить этого администратора?')) {
      try {
        await apiService.deleteAdmin(adminId);
        showNotification('Администратор успешно удален', 'success');
        await loadAdmins();
      } catch (err) {
        console.error('Error deleting admin:', err);
        showNotification('Ошибка удаления администратора', 'error');
      }
    }
  };

  const handleSavePaginationSettings = async () => {
    try {
      setPaginationLoading(true);
      // Конвертируем null в undefined для совместимости с API
      const settingsToSave = {
        categories_per_page: paginationSettings.categories_per_page ?? undefined,
        content_per_page: paginationSettings.content_per_page ?? undefined,
        favorites_per_page: paginationSettings.favorites_per_page ?? undefined,
      };
      await apiService.updatePaginationSettings(settingsToSave);
      showNotification('Настройки пагинации успешно сохранены', 'success');
      await loadPaginationSettings();
    } catch (err) {
      console.error('Error saving pagination settings:', err);
      showNotification('Ошибка сохранения настроек пагинации', 'error');
    } finally {
      setPaginationLoading(false);
    }
  };

  const showNotification = (message: string, severity: 'success' | 'error' | 'info' | 'warning') => {
    setSnackbar({
      open: true,
      message,
      severity,
    });
  };

  const handleCloseSnackbar = () => {
    setSnackbar(prev => ({ ...prev, open: false }));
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
      {/* Header */}
      <Typography variant="h4" component="h1" sx={{ fontWeight: 600, mb: 3 }}>
        Настройки
      </Typography>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Tabs */}
      <Card
        sx={{
          background: isDarkMode
            ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
            : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        }}
      >
        <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Tabs value={tabValue} onChange={handleTabChange} aria-label="settings tabs">
            <Tab 
              icon={<SmartToy />} 
              label="Бот" 
              iconPosition="start"
              sx={{ minHeight: 60 }}
            />
            <Tab 
              icon={<Security />} 
              label="Администраторы" 
              iconPosition="start"
              sx={{ minHeight: 60 }}
            />
            <Tab 
              icon={<SettingsIcon />} 
              label="Система" 
              iconPosition="start"
              sx={{ minHeight: 60 }}
            />
            <Tab 
              icon={<ViewList />} 
              label="Пагинация" 
              iconPosition="start"
              sx={{ minHeight: 60 }}
            />
            <Tab 
              icon={<Notifications />} 
              label="Уведомления" 
              iconPosition="start"
              sx={{ minHeight: 60 }}
            />
          </Tabs>
        </Box>

        {/* Bot Settings Tab */}
        <TabPanel value={tabValue} index={0}>
          <Grid container spacing={3}>
            {/* Управление ботами */}
            <Grid item xs={12}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
                <Box>
                  <Typography variant="h6" sx={{ fontWeight: 600, mb: 0.5 }}>
                    Управление ботами
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Добавляйте и переключайтесь между ботами. Активен только один бот.
                  </Typography>
                </Box>
                <Button
                  variant="contained"
                  startIcon={<Add />}
                  onClick={() => handleOpenBotDialog()}
                  disabled={botsLoading}
                >
                  Добавить бота
                </Button>
              </Box>

              {botsLoading && bots.length === 0 ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
                  <CircularProgress />
                </Box>
              ) : bots.length === 0 ? (
                <Alert severity="info" icon={<Info />}>
                  <Typography variant="body2">
                    Добавьте первого бота, чтобы начать работу. 
                    Получите токен у <strong>@BotFather</strong> в Telegram.
                  </Typography>
                </Alert>
              ) : (
                <Grid container spacing={2}>
                  {bots.map((bot) => (
                    <Grid item xs={12} md={6} key={bot.id}>
                      <Card 
                        sx={{ 
                          border: bot.is_active ? '2px solid' : '1px solid',
                          borderColor: bot.is_active ? 'success.main' : 'divider',
                          backgroundColor: bot.is_active ? 'action.selected' : 'background.paper',
                          position: 'relative',
                          height: '100%',
                          '&:hover': {
                            boxShadow: 3
                          }
                        }}
                      >
                        <CardContent>
                          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
                            <Box sx={{ flex: 1, pr: 1 }}>
                              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                                <Typography variant="h6" sx={{ fontWeight: 600 }}>
                                  {bot.bot_name}
                                </Typography>
                                {bot.is_active && (
                                  <Chip
                                    icon={<CheckCircle />}
                                    label="Активный бот"
                                    color="success"
                                    size="small"
                                    sx={{ fontWeight: 600 }}
                                  />
                                )}
                              </Box>
                              {bot.bot_username ? (
                                <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                                  @{bot.bot_username}
                                </Typography>
                              ) : (
                                <Typography variant="body2" color="text.disabled" sx={{ mb: 1, fontStyle: 'italic' }}>
                                  Username не получен
                                </Typography>
                              )}
                              <Typography variant="caption" color="text.secondary">
                                ID: {bot.id} • Создан: {new Date(bot.created_at).toLocaleString('ru-RU')}
                              </Typography>
                              {/* Отображение токена для активного бота */}
                              {bot.is_active && (
                                <Box sx={{ mt: 2 }}>
                                  <TextField
                                    fullWidth
                                    size="small"
                                    label="Токен бота"
                                    value={showActiveBotToken && activeBotToken ? activeBotToken : '••••••••••••••••'}
                                    type={showActiveBotToken ? 'text' : 'password'}
                                    InputProps={{
                                      readOnly: true,
                                      sx: { fontFamily: 'monospace', bgcolor: 'action.hover' },
                                      endAdornment: (
                                        <IconButton
                                          onClick={async () => {
                                            if (!activeBotToken && !loadingActiveBotToken) {
                                              setLoadingActiveBotToken(true);
                                              try {
                                                const response = await apiService.getActiveBotToken();
                                                if (response.success && response.bot_token) {
                                                  setActiveBotToken(response.bot_token);
                                                }
                                              } catch (error: any) {
                                                console.error('Error loading active bot token:', error);
                                              } finally {
                                                setLoadingActiveBotToken(false);
                                              }
                                            }
                                            setShowActiveBotToken(!showActiveBotToken);
                                          }}
                                          size="small"
                                          edge="end"
                                        >
                                          {loadingActiveBotToken ? (
                                            <CircularProgress size={20} />
                                          ) : showActiveBotToken ? (
                                            <VisibilityOff />
                                          ) : (
                                            <Visibility />
                                          )}
                                        </IconButton>
                                      )
                                    }}
                                    helperText="Токен активного бота"
                                  />
                                </Box>
                              )}
                            </Box>
                            
                            {/* Меню действий */}
                            <IconButton
                              onClick={(e) => handleMenuOpen(e, bot)}
                              size="small"
                              disabled={botsLoading}
                            >
                              <MoreVert />
                            </IconButton>
                          </Box>

                          {/* Кнопка активации для неактивных ботов */}
                          {!bot.is_active && (
                            <Button
                              fullWidth
                              variant="outlined"
                              color="success"
                              startIcon={<SmartToy />}
                              onClick={() => handleActivateBot(bot.id)}
                              disabled={botsLoading}
                              sx={{ mt: 1 }}
                            >
                              Активировать этого бота
                            </Button>
                          )}
                        </CardContent>
                      </Card>
                    </Grid>
                  ))}
                </Grid>
              )}

              {/* Меню действий для бота */}
              <Menu
                anchorEl={botMenuAnchor}
                open={Boolean(botMenuAnchor)}
                onClose={handleMenuClose}
              >
                {!selectedBot?.is_active && (
                  <MenuItem onClick={handleMenuActivate} disabled={botsLoading}>
                    <SmartToy sx={{ mr: 1, fontSize: 20 }} />
                    Активировать
                  </MenuItem>
                )}
                <MenuItem onClick={handleMenuEdit} disabled={botsLoading}>
                  <Edit sx={{ mr: 1, fontSize: 20 }} />
                  Редактировать
                </MenuItem>
                {!selectedBot?.is_active && (
                  <MenuItem onClick={handleMenuDelete} disabled={botsLoading} sx={{ color: 'error.main' }}>
                    <Delete sx={{ mr: 1, fontSize: 20 }} />
                    Удалить
                  </MenuItem>
                )}
              </Menu>
            </Grid>
          </Grid>
        </TabPanel>

        {/* Admins Settings Tab */}
        <TabPanel value={tabValue} index={1}>
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                <Typography variant="h6" sx={{ fontWeight: 600 }}>
                  Управление администраторами
                </Typography>
                <Button
                  variant="contained"
                  startIcon={<Add />}
                  onClick={() => setAdminDialogOpen(true)}
                  size="small"
                >
                  Добавить администратора
                </Button>
              </Box>
            </Grid>

            <Grid item xs={12}>
              <List>
                {admins.map((admin) => (
                  <ListItem
                    key={admin.id}
                    sx={{
                      border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                      borderRadius: 1,
                      mb: 1,
                      display: 'block',
                      p: 2,
                    }}
                  >
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <Box sx={{ flex: 1 }}>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                          <Box>
                            <Typography variant="h6" sx={{ fontWeight: 600, mb: 0.5 }}>
                              {admin.username ? `@${admin.username}` : admin.first_name || 'Без имени'}
                            </Typography>
                            {(admin.first_name || admin.last_name) && (
                              <Typography variant="body2" color="text.secondary">
                                {[admin.first_name, admin.last_name].filter(Boolean).join(' ') || ''}
                              </Typography>
                            )}
                          </Box>
                          <Chip
                            label={
                              admin.is_super_admin || admin.role === 'super_admin' 
                                ? 'Супер-админ' 
                                : admin.role === 'editor' 
                                ? 'Редактор' 
                                : 'Админ'
                            }
                            size="small"
                            color={
                              admin.is_super_admin || admin.role === 'super_admin' 
                                ? 'error' 
                                : admin.role === 'editor' 
                                ? 'secondary' 
                                : 'primary'
                            }
                          />
                          <Chip
                            label={admin.is_active ? 'Активен' : 'Неактивен'}
                            size="small"
                            color={admin.is_active ? 'success' : 'default'}
                          />
                          {admin.is_bot && (
                            <Chip
                              label="Бот"
                              size="small"
                              color="info"
                            />
                          )}
                          {admin.is_premium && (
                            <Chip
                              label="Premium"
                              size="small"
                              color="warning"
                              variant="outlined"
                            />
                          )}
                        </Box>

                        <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                          <strong>Telegram ID:</strong> {admin.telegram_id}
                        </Typography>
                        
                        {admin.username && (
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                            <strong>Username:</strong> @{admin.username}
                          </Typography>
                        )}
                        
                        {admin.first_name && (
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                            <strong>Имя:</strong> {admin.first_name}
                          </Typography>
                        )}
                        
                        {admin.last_name && (
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                            <strong>Фамилия:</strong> {admin.last_name}
                          </Typography>
                        )}

                        <Typography variant="caption" color="text.secondary" display="block">
                          <strong>Создан:</strong> {new Date(admin.created_at).toLocaleString('ru-RU')}
                        </Typography>

                        {admin.updated_at && (
                          <Typography variant="caption" color="text.secondary" display="block">
                            <strong>Обновлен:</strong> {new Date(admin.updated_at).toLocaleString('ru-RU')}
                          </Typography>
                        )}

                        {admin.last_login && (
                          <Typography variant="caption" color="text.secondary" display="block">
                            <strong>Последний вход:</strong> {new Date(admin.last_login).toLocaleString('ru-RU')}
                          </Typography>
                        )}

                        {admin.language_code && (
                          <Typography variant="caption" color="text.secondary" display="block">
                            <strong>Язык:</strong> {admin.language_code.toUpperCase()}
                          </Typography>
                        )}
                      </Box>

                      <Box sx={{ display: 'flex', gap: 1 }}>
                        <Tooltip title={admin.is_active ? 'Деактивировать' : 'Активировать'}>
                          <IconButton
                            size="small"
                            onClick={() => handleToggleAdmin(admin.id)}
                            color={admin.is_active ? 'success' : 'default'}
                          >
                            {admin.is_active ? <CheckCircle /> : <Error />}
                          </IconButton>
                        </Tooltip>
                        {!admin.is_super_admin && (
                          <Tooltip title="Удалить">
                            <IconButton
                              size="small"
                              onClick={() => handleDeleteAdmin(admin.id)}
                              color="error"
                            >
                              <Delete />
                            </IconButton>
                          </Tooltip>
                        )}
                      </Box>
                    </Box>
                  </ListItem>
                ))}
              </List>
            </Grid>
          </Grid>
        </TabPanel>

        {/* Pagination Settings Tab */}
        <TabPanel value={tabValue} index={3}>
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
                Настройки пагинации
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                Настройте количество элементов, отображаемых на странице в боте
              </Typography>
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
                  <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 3 }}>
                    Количество элементов на странице
                  </Typography>
                  
                  <TextField
                    fullWidth
                    label="Категории"
                    type="number"
                    value={paginationSettings.categories_per_page || ''}
                    onChange={(e) => {
                      const value = e.target.value;
                      setPaginationSettings({
                        ...paginationSettings,
                        categories_per_page: value === '' ? null : (parseInt(value) || null)
                      });
                    }}
                    inputProps={{ min: 1, max: 50 }}
                    helperText="Количество категорий на странице (1-50). Оставьте пустым для отключения пагинации"
                    sx={{ mb: 2 }}
                  />
                  
                  <TextField
                    fullWidth
                    label="Контент"
                    type="number"
                    value={paginationSettings.content_per_page || ''}
                    onChange={(e) => {
                      const value = e.target.value;
                      setPaginationSettings({
                        ...paginationSettings,
                        content_per_page: value === '' ? null : (parseInt(value) || null)
                      });
                    }}
                    inputProps={{ min: 1, max: 50 }}
                    helperText="Количество постов на странице (1-50). Оставьте пустым для отключения пагинации"
                    sx={{ mb: 2 }}
                  />
                  
                  <TextField
                    fullWidth
                    label="Избранное"
                    type="number"
                    value={paginationSettings.favorites_per_page || ''}
                    onChange={(e) => {
                      const value = e.target.value;
                      setPaginationSettings({
                        ...paginationSettings,
                        favorites_per_page: value === '' ? null : (parseInt(value) || null)
                      });
                    }}
                    inputProps={{ min: 1, max: 50 }}
                    helperText="Количество элементов избранного на странице (1-50). Оставьте пустым для отключения пагинации"
                    sx={{ mb: 2 }}
                  />
                  
                  <Button
                    variant="contained"
                    startIcon={<Save />}
                    onClick={handleSavePaginationSettings}
                    disabled={paginationLoading}
                    fullWidth
                  >
                    {paginationLoading ? <CircularProgress size={24} /> : 'Сохранить настройки'}
                  </Button>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6}>
              <Alert severity="info">
                <Typography variant="body2" sx={{ fontWeight: 600, mb: 1 }}>
                  Информация о пагинации
                </Typography>
                <Typography variant="body2" sx={{ mb: 1 }}>
                  • <strong>Категории:</strong> Количество категорий, отображаемых на одной странице в списке категорий раздела
                </Typography>
                <Typography variant="body2" sx={{ mb: 1 }}>
                  • <strong>Контент:</strong> Количество постов, отображаемых на одной странице в категории или разделе
                </Typography>
                <Typography variant="body2">
                  • <strong>Избранное:</strong> Количество элементов, отображаемых на одной странице в списке избранного
                </Typography>
                <Typography variant="body2" sx={{ mt: 2, fontStyle: 'italic' }}>
                  Рекомендуемые значения: Категории - 10, Контент - 5, Избранное - 5
                </Typography>
              </Alert>
            </Grid>
          </Grid>
        </TabPanel>

        {/* Notifications Tab */}
        <TabPanel value={tabValue} index={4}>
          <Grid container spacing={3}>
            {loadingNotifications ? (
              <Grid item xs={12}>
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
                  <CircularProgress />
                </Box>
              </Grid>
            ) : (
              <>
                {/* Приватный канал */}
                <Grid item xs={12}>
                  <Card>
                    <CardContent>
                      <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
                        Приватный канал
                      </Typography>
                      
                      {/* Инструкция */}
                      <Accordion sx={{ mb: 2 }}>
                        <AccordionSummary expandIcon={<ExpandMore />}>
                          <Typography variant="subtitle2">📖 Инструкция по настройке приватного канала</Typography>
                        </AccordionSummary>
                        <AccordionDetails>
                          <Box sx={{ '& > *': { mb: 1 } }}>
                            <Typography variant="body2" paragraph>
                              <strong>1. Создание приватного канала:</strong>
                            </Typography>
                            <Typography variant="body2" component="div" sx={{ pl: 2, mb: 2 }}>
                              • Откройте Telegram → Создать канал<br/>
                              • Выберите "Приватный канал"<br/>
                              • Назовите канал (например: "Admin Notifications")
                            </Typography>
                            
                            <Typography variant="body2" paragraph>
                              <strong>2. Получение ID канала или пригласительной ссылки:</strong>
                            </Typography>
                            <Typography variant="body2" component="div" sx={{ pl: 2, mb: 2 }}>
                              • <strong>ID канала:</strong> Добавьте бота @getidsbot в канал и отправьте любое сообщение, затем получите ID (формат: -1001234567890)<br/>
                              • <strong>Пригласительная ссылка:</strong> Настройки канала → Пригласить пользователей → Создать ссылку (формат: https://t.me/+ABC...)
                            </Typography>
                            
                            <Typography variant="body2" paragraph>
                              <strong>3. Добавление бота в канал:</strong>
                            </Typography>
                            <Typography variant="body2" component="div" sx={{ pl: 2, mb: 2 }}>
                              • Настройки канала → Администраторы → Добавить администратора<br/>
                              • Найдите вашего бота по username<br/>
                              • Дайте боту права на отправку сообщений
                            </Typography>
                            
                            <Alert severity="info" sx={{ mt: 2 }}>
                              <Typography variant="body2">
                                <strong>Важно:</strong> Бот должен быть добавлен в канал как администратор с правами на отправку сообщений.
                              </Typography>
                            </Alert>
                          </Box>
                        </AccordionDetails>
                      </Accordion>
                      
                      <Grid container spacing={2}>
                        <Grid item xs={12} md={6}>
                          <TextField
                            fullWidth
                            label="ID канала"
                            value={privateChannelSettings.channel_id || ''}
                            onChange={(e) => setPrivateChannelSettings({ ...privateChannelSettings, channel_id: e.target.value })}
                            placeholder="-1001234567890"
                            helperText="ID приватного канала (опционально)"
                            sx={{ mb: 2 }}
                          />
                        </Grid>
                        <Grid item xs={12} md={6}>
                          <TextField
                            fullWidth
                            label="Пригласительная ссылка"
                            value={privateChannelSettings.channel_invite_link || ''}
                            onChange={(e) => setPrivateChannelSettings({ ...privateChannelSettings, channel_invite_link: e.target.value })}
                            placeholder="https://t.me/+ABC..."
                            helperText="Пригласительная ссылка канала (опционально)"
                            sx={{ mb: 2 }}
                          />
                        </Grid>
                      </Grid>
                      
                      <Box sx={{ display: 'flex', gap: 2, mt: 2 }}>
                        <Button
                          variant="contained"
                          startIcon={<Save />}
                          onClick={handleSaveChannelSettings}
                          disabled={savingNotifications || (!privateChannelSettings.channel_id && !privateChannelSettings.channel_invite_link)}
                        >
                          Сохранить
                        </Button>
                        <Button
                          variant="outlined"
                          startIcon={testingChannel ? <CircularProgress size={16} /> : <CheckCircle />}
                          onClick={handleTestChannel}
                          disabled={testingChannel || (!privateChannelSettings.channel_id && !privateChannelSettings.channel_invite_link)}
                        >
                          Тест канала
                        </Button>
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>

                {/* Получатели уведомлений */}
                <Grid item xs={12}>
                  <Card>
                    <CardContent>
                      <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
                        Получатели уведомлений
                      </Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                        Выберите, кто будет получать уведомления и каким способом
                      </Typography>
                      
                      {notificationRecipients.length === 0 ? (
                        <Alert severity="info">
                          Нет активных администраторов или редакторов для настройки уведомлений
                        </Alert>
                      ) : (
                        <List>
                          {notificationRecipients.map((recipient, index) => {
                            const displayName = recipient.first_name && recipient.last_name
                              ? `${recipient.first_name} ${recipient.last_name}`
                              : recipient.first_name || recipient.username || `ID: ${recipient.telegram_id}`;
                            const roleLabel = recipient.role === 'super_admin' ? 'Супер-админ' : 
                                            recipient.role === 'admin' ? 'Администратор' : 'Редактор';
                            
                            return (
                              <React.Fragment key={recipient.telegram_id}>
                                <ListItem>
                                  <ListItemText
                                    primary={
                                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                        <Typography variant="body1" fontWeight={600}>
                                          {displayName}
                                        </Typography>
                                        <Chip label={roleLabel} size="small" color={recipient.role === 'super_admin' ? 'error' : recipient.role === 'admin' ? 'primary' : 'default'} />
                                        {recipient.username && (
                                          <Typography variant="caption" color="text.secondary">
                                            @{recipient.username}
                                          </Typography>
                                        )}
                                      </Box>
                                    }
                                    secondary={`Telegram ID: ${recipient.telegram_id}`}
                                  />
                                  <ListItemSecondaryAction>
                                    <Box sx={{ display: 'flex', gap: 2 }}>
                                      <FormControlLabel
                                        control={
                                          <Checkbox
                                            checked={recipient.receive_in_bot || false}
                                            onChange={(e) => handleRecipientPreferenceChange(recipient.telegram_id, 'receive_in_bot', e.target.checked)}
                                          />
                                        }
                                        label="В бот"
                                        labelPlacement="start"
                                      />
                                      <FormControlLabel
                                        control={
                                          <Checkbox
                                            checked={recipient.receive_in_channel || false}
                                            onChange={(e) => handleRecipientPreferenceChange(recipient.telegram_id, 'receive_in_channel', e.target.checked)}
                                          />
                                        }
                                        label="В канал"
                                        labelPlacement="start"
                                      />
                                    </Box>
                                  </ListItemSecondaryAction>
                                </ListItem>
                                {index < notificationRecipients.length - 1 && <Divider />}
                              </React.Fragment>
                            );
                          })}
                        </List>
                      )}
                    </CardContent>
                  </Card>
                </Grid>
              </>
            )}
          </Grid>
        </TabPanel>

        {/* System Settings Tab */}
        <TabPanel value={tabValue} index={2}>
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
                Системные настройки
              </Typography>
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
                  <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 2 }}>
                    Общие настройки
                  </Typography>
                  
                  <FormControlLabel
                    control={
                      <Switch
                        checked={systemSettings.auto_update_stats ?? true}
                        onChange={(e) => setSystemSettings({
                          ...systemSettings,
                          auto_update_stats: e.target.checked
                        })}
                      />
                    }
                    label="Автоматическое обновление статистики"
                    sx={{ mb: 1, display: 'block' }}
                  />
                  
                  <FormControlLabel
                    control={
                      <Switch
                        checked={systemSettings.user_action_logging ?? true}
                        onChange={(e) => setSystemSettings({
                          ...systemSettings,
                          user_action_logging: e.target.checked
                        })}
                      />
                    }
                    label="Логирование действий пользователей"
                    sx={{ mb: 1, display: 'block' }}
                  />
                  
                  <FormControlLabel
                    control={
                      <Switch
                        checked={systemSettings.development_mode ?? false}
                        onChange={(e) => setSystemSettings({
                          ...systemSettings,
                          development_mode: e.target.checked
                        })}
                      />
                    }
                    label="Режим разработки"
                    sx={{ display: 'block', mb: 2 }}
                  />
                  
                  <Divider sx={{ my: 2 }} />
                  
                  <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
                    Сортировка контента в боте
                  </Typography>
                  
                  <FormControl fullWidth size="small" sx={{ mt: 1, mb: 2 }}>
                    <InputLabel>Порядок отображения контента</InputLabel>
                    <Select
                      value={systemSettings.content_sort_order || 'order'}
                      onChange={(e) => setSystemSettings({
                        ...systemSettings,
                        content_sort_order: e.target.value as any
                      })}
                      label="Порядок отображения контента"
                      MenuProps={{ 
                        disableScrollLock: true,
                        PaperProps: {
                          style: {
                            maxHeight: 400,
                          },
                        },
                      }}
                    >
                      <MenuItem value="order">По порядку (order_index)</MenuItem>
                      <MenuItem value="created_desc">С конца по дате создания (новые сначала)</MenuItem>
                      <MenuItem value="created_asc">С начала по дате создания (старые сначала)</MenuItem>
                      <MenuItem value="updated_desc">С конца по дате обновления</MenuItem>
                      <MenuItem value="updated_asc">С начала по дате обновления</MenuItem>
                    </Select>
                  </FormControl>
                  
                  <Button
                    variant="contained"
                    color="primary"
                    size="medium"
                    onClick={handleSaveSystemSettings}
                    disabled={systemLoading}
                    sx={{ 
                      mt: 1, 
                      mb: 2,
                      width: '100%',
                      py: 1.5,
                      fontWeight: 600,
                      boxShadow: 2,
                      '&:hover': {
                        boxShadow: 4,
                      }
                    }}
                    startIcon={systemLoading ? <CircularProgress size={20} color="inherit" /> : <Save />}
                  >
                    {systemLoading ? 'Применение...' : '✅ Применить сортировку к боту'}
                  </Button>
                  
                  <Alert severity="info" sx={{ mt: 2, mb: 1 }}>
                    <Typography variant="body2" sx={{ fontSize: '0.875rem' }}>
                      <strong>💡 Информация:</strong> Выбранная сортировка будет применяться ко всему контенту в боте автоматически при каждом запросе. Нажмите кнопку выше, чтобы сохранить настройку.
                    </Typography>
                  </Alert>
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
                  <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 2 }}>
                    Уведомления
                  </Typography>
                  
                  <FormControlLabel
                    control={
                      <Switch
                        checked={systemSettings.error_notifications ?? true}
                        onChange={(e) => setSystemSettings({
                          ...systemSettings,
                          error_notifications: e.target.checked
                        })}
                      />
                    }
                    label="Уведомления об ошибках"
                    sx={{ mb: 1, display: 'block' }}
                  />
                  
                  <FormControlLabel
                    control={
                      <Switch
                        checked={systemSettings.new_user_notifications ?? true}
                        onChange={(e) => setSystemSettings({
                          ...systemSettings,
                          new_user_notifications: e.target.checked
                        })}
                      />
                    }
                    label="Уведомления о новых пользователях"
                    sx={{ mb: 1, display: 'block' }}
                  />
                  
                  <FormControlLabel
                    control={
                      <Switch
                        checked={systemSettings.email_notifications ?? false}
                        onChange={(e) => setSystemSettings({
                          ...systemSettings,
                          email_notifications: e.target.checked
                        })}
                      />
                    }
                    label="Email уведомления"
                    sx={{ mb: 2, display: 'block' }}
                  />
                  
                  <TextField
                    fullWidth
                    label="Email для уведомлений"
                    type="email"
                    value={systemSettings.notification_email || ''}
                    onChange={(e) => setSystemSettings({
                      ...systemSettings,
                      notification_email: e.target.value
                    })}
                    placeholder="example@mail.com"
                    helperText={
                      systemSettings.email_notifications
                        ? "Email адрес для отправки уведомлений (обязательно, если включены email уведомления)"
                        : "Включите 'Email уведомления' для использования"
                    }
                    disabled={!systemSettings.email_notifications}
                    required={systemSettings.email_notifications}
                    error={
                      systemSettings.email_notifications &&
                      systemSettings.notification_email !== '' &&
                      !validateEmail(systemSettings.notification_email || '')
                    }
                    size="small"
                    sx={{ mt: 1 }}
                  />
                </CardContent>
              </Card>
            </Grid>
            
            <Grid item xs={12}>
              <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
                <Button
                  variant="contained"
                  startIcon={systemLoading ? <CircularProgress size={16} /> : <Save />}
                  onClick={handleSaveSystemSettings}
                  disabled={systemLoading}
                  size="small"
                >
                  Сохранить настройки
                </Button>
              </Box>
            </Grid>

            <Grid item xs={12}>
              <Alert 
                severity={systemSettings.development_mode ? "warning" : "info"}
                sx={{
                  borderLeft: systemSettings.development_mode ? '4px solid #ff9800' : undefined
                }}
              >
                <Typography variant="body2">
                  <strong>Версия системы:</strong> 4.17.0
                </Typography>
                <Typography variant="body2">
                  <strong>Последнее обновление:</strong> {new Date().toLocaleDateString()}
                </Typography>
                <Typography variant="body2">
                  <strong>Статус:</strong> Все системы работают нормально
                </Typography>
                {systemSettings.development_mode && (
                  <>
                    <Divider sx={{ my: 1 }} />
                    <Typography variant="body2" sx={{ color: 'warning.main', fontWeight: 600 }}>
                      🔧 Режим разработки ВКЛЮЧЕН
                    </Typography>
                    {devModeStatus && (
                      <Typography variant="body2" sx={{ fontSize: '0.85rem', mt: 0.5 }}>
                        Уровень логирования: <strong>{devModeStatus.log_level}</strong>
                      </Typography>
                    )}
                    <Typography variant="body2" sx={{ fontSize: '0.85rem', mt: 0.5, fontStyle: 'italic' }}>
                      В этом режиме включено детальное логирование, отключен кэш и показываются детальные ошибки
                    </Typography>
                  </>
                )}
              </Alert>
            </Grid>

            {/* Секция экспорта/импорта структуры */}
            <Grid item xs={12}>
              <Divider sx={{ my: 2 }} />
              <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
                📦 Экспорт/Импорт структуры
              </Typography>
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
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
                    <CloudDownload color="primary" />
                    <Typography variant="h6" sx={{ fontWeight: 600 }}>
                      Экспорт структуры
                    </Typography>
                  </Box>
                  
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    Сохраните структуру бота (разделы, категории, контент, настройки) 
                    в файл для резервного копирования или переноса на другой бот.
                  </Typography>
                  
                  <Button
                    variant="contained"
                    startIcon={<FileDownload />}
                    onClick={() => setExportDialogOpen(true)}
                    fullWidth
                    sx={{ py: 1.5 }}
                  >
                    Экспортировать структуру
                  </Button>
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
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
                    <CloudUpload color="primary" />
                    <Typography variant="h6" sx={{ fontWeight: 600 }}>
                      Импорт структуры
                    </Typography>
                  </Box>
                  
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    Загрузите ранее экспортированную структуру бота. 
                    Можно импортировать на текущий или другой бот.
                  </Typography>
                  
                  <Button
                    variant="contained"
                    startIcon={<FileUpload />}
                    onClick={() => setImportDialogOpen(true)}
                    fullWidth
                    sx={{ py: 1.5 }}
                  >
                    Импортировать структуру
                  </Button>
                </CardContent>
              </Card>
            </Grid>

            {/* Секция очистки базы данных - только для супер-админа и админов */}
            <Grid item xs={12}>
              <Divider sx={{ my: 2 }} />
              <Typography variant="h6" sx={{ fontWeight: 600, mb: 2, color: 'error.main' }}>
                ⚠️ Опасная зона
              </Typography>
            </Grid>

            <Grid item xs={12}>
              <Card
                sx={{
                  background: isDarkMode
                    ? 'linear-gradient(135deg, #3c1f1f 0%, #4c2c2c 100%)'
                    : 'linear-gradient(135deg, #fff5f5 0%, #ffe5e5 100%)',
                  border: `2px solid ${isDarkMode ? '#804040' : '#ffcccc'}`,
                }}
              >
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                    <DeleteForever sx={{ mr: 1, color: 'error.main', fontSize: 32 }} />
                    <Typography variant="h6" sx={{ fontWeight: 600, color: 'error.main' }}>
                      Полная очистка базы данных
                    </Typography>
                  </Box>
                  
                  <Alert severity="error" sx={{ mb: 2 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600, mb: 1 }}>
                      ВНИМАНИЕ! Эта операция удалит ВСЕ данные из базы:
                    </Typography>
                    <Typography component="ul" variant="body2" sx={{ mb: 0, pl: 2 }}>
                      <li>Все пользователи</li>
                      <li>Все разделы, категории и контент</li>
                      <li>Все приветственные сообщения и рассылки</li>
                      <li>Все избранное и аналитику</li>
                      <li>Все кастомные теги</li>
                      <li>Все контактные запросы</li>
                      <li>Все настройки ботов (кроме текущего)</li>
                    </Typography>
                    <Typography variant="body2" sx={{ mt: 1, fontWeight: 600 }}>
                      ⚙️ В диалоге можно выбрать: сохранить супер-админа или удалить АБСОЛЮТНО ВСЁ
                    </Typography>
                  </Alert>
                  
                  <Typography variant="body2" sx={{ mb: 2, color: 'text.secondary' }}>
                    Эта функция полезна для начала работы с чистой базой данных или тестирования.
                    После очистки вам нужно будет заново настроить все параметры системы.
                  </Typography>
                  
                  <Button
                    variant="contained"
                    color="error"
                    size="large"
                    onClick={() => setClearDbDialogOpen(true)}
                    startIcon={<DeleteForever />}
                    sx={{ 
                      width: '100%',
                      py: 1.5,
                      fontWeight: 600,
                      fontSize: '1rem',
                    }}
                  >
                    Очистить всю базу данных
                  </Button>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </TabPanel>
      </Card>

      {/* Диалог подтверждения очистки БД */}
      <Dialog
        open={clearDbDialogOpen}
        onClose={() => {
          setClearDbDialogOpen(false);
          setClearDbConfirmation('');
          setKeepSuperAdmin(true);
          setKeepAdmins(true);
          setKeepEditors(true);
        }}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle sx={{ 
          bgcolor: 'error.main', 
          color: 'error.contrastText',
          display: 'flex',
          alignItems: 'center',
          gap: 1,
        }}>
          <Warning sx={{ fontSize: 32 }} />
          <Typography variant="h6" component="span" sx={{ fontWeight: 600 }}>
            Подтверждение очистки базы данных
          </Typography>
        </DialogTitle>
        <DialogContent sx={{ mt: 2 }}>
          <Alert severity="error" sx={{ mb: 2 }}>
            <Typography variant="body1" sx={{ fontWeight: 600, mb: 1 }}>
              ⚠️ КРИТИЧЕСКИ ВАЖНО!
            </Typography>
            <Typography variant="body2">
              Эта операция безвозвратно удалит ВСЕ данные из базы данных.
              Восстановление будет невозможно!
            </Typography>
          </Alert>
          
          <Typography variant="body1" sx={{ mb: 2 }}>
            Для подтверждения введите: <strong>DELETE ALL DATA</strong>
          </Typography>
          
          <TextField
            fullWidth
            label="Подтверждение"
            value={clearDbConfirmation}
            onChange={(e) => setClearDbConfirmation(e.target.value)}
            placeholder="DELETE ALL DATA"
            error={clearDbConfirmation !== '' && clearDbConfirmation !== 'DELETE ALL DATA'}
            helperText={
              clearDbConfirmation !== '' && clearDbConfirmation !== 'DELETE ALL DATA'
                ? 'Введите точно: DELETE ALL DATA'
                : 'Введите фразу в точности как указано выше'
            }
            autoComplete="off"
            sx={{ mb: 2 }}
          />
          
          <Divider sx={{ my: 2 }} />
          
          <FormControlLabel
            control={
              <Switch
                checked={keepSuperAdmin}
                onChange={(e) => setKeepSuperAdmin(e.target.checked)}
                color="primary"
              />
            }
            label={
              <Box>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  Сохранить учётную запись супер-администратора
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {keepSuperAdmin 
                    ? "После очистки вы сможете войти обратно в систему" 
                    : "⚠️ База будет полностью очищена! Нужно будет заново регистрироваться"}
                </Typography>
              </Box>
            }
            sx={{ mb: 2, alignItems: 'flex-start' }}
          />
          
          {/* Чекбоксы для админов и редакторов (активны только если супер-админ сохраняется) */}
          {keepSuperAdmin && (
            <>
              <Divider sx={{ my: 1 }} />
              <FormControlLabel
                control={
                  <Switch
                    checked={keepAdmins}
                    onChange={(e) => setKeepAdmins(e.target.checked)}
                    color="primary"
                    disabled={!keepSuperAdmin}
                  />
                }
                label={
                  <Box>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      Сохранить администраторов
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {keepAdmins 
                        ? "Администраторы останутся в системе" 
                        : "Все администраторы будут удалены"}
                    </Typography>
                  </Box>
                }
                sx={{ mb: 2, alignItems: 'flex-start' }}
              />
              
              <FormControlLabel
                control={
                  <Switch
                    checked={keepEditors}
                    onChange={(e) => setKeepEditors(e.target.checked)}
                    color="primary"
                    disabled={!keepSuperAdmin}
                  />
                }
                label={
                  <Box>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      Сохранить редакторов
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {keepEditors 
                        ? "Редакторы останутся в системе" 
                        : "Все редакторы будут удалены"}
                    </Typography>
                  </Box>
                }
                sx={{ mb: 2, alignItems: 'flex-start' }}
              />
            </>
          )}
          
          <Alert severity={keepSuperAdmin ? "info" : "error"}>
            <Typography variant="body2">
              {keepSuperAdmin 
                ? (() => {
                    const saved = [];
                    saved.push("супер-администратор");
                    if (keepAdmins) saved.push("администраторы");
                    if (keepEditors) saved.push("редакторы");
                    return `После очистки будут сохранены: ${saved.join(", ")}. Все остальные данные будут удалены.`;
                  })()
                : "⚠️ ВНИМАНИЕ! Будут удалены АБСОЛЮТНО ВСЕ данные, включая супер-администратора, всех администраторов и редакторов! Вы НЕ сможете войти в систему после этого и потребуется полная регистрация заново."}
            </Typography>
          </Alert>
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button
            onClick={() => {
              setClearDbDialogOpen(false);
              setClearDbConfirmation('');
              setKeepSuperAdmin(true);
              setKeepAdmins(true);
              setKeepEditors(true);
            }}
            variant="outlined"
            disabled={clearingDb}
          >
            Отмена
          </Button>
          <Button
            onClick={handleClearDatabase}
            variant="contained"
            color="error"
            disabled={clearDbConfirmation !== 'DELETE ALL DATA' || clearingDb}
            startIcon={clearingDb ? <CircularProgress size={20} color="inherit" /> : <DeleteForever />}
          >
            {clearingDb ? 'Очистка...' : 'Удалить все данные'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Export Structure Dialog */}
      <Dialog open={exportDialogOpen} onClose={() => setExportDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Экспорт структуры бота</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            fullWidth
            label="Название шаблона"
            value={exportTemplateName}
            onChange={(e) => setExportTemplateName(e.target.value)}
            placeholder="structure_backup"
            sx={{ mb: 2 }}
          />
          
          <TextField
            fullWidth
            label="Описание (необязательно)"
            value={exportDescription}
            onChange={(e) => setExportDescription(e.target.value)}
            placeholder="Описание шаблона..."
            multiline
            rows={3}
            sx={{ mb: 2 }}
          />
          
          <Divider sx={{ my: 2 }} />
          
          <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
            Режим экспорта:
          </Typography>
          
          <FormControlLabel
            control={
              <Switch
                checked={exportMode === 'full'}
                onChange={(e) => setExportMode(e.target.checked ? 'full' : 'quick')}
                color="primary"
              />
            }
            label={
              <Box>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {exportMode === 'full' ? 'Полный экспорт (с медиа-файлами)' : 'Быстрый экспорт (только структура)'}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {exportMode === 'full' 
                    ? 'Скачает все медиа-файлы. Работает на любом боте.' 
                    : 'Только структура с File ID. Работает только на текущем боте.'}
                </Typography>
              </Box>
            }
            sx={{ mb: 2, alignItems: 'flex-start' }}
          />
          
          <Alert severity={exportMode === 'full' ? 'info' : 'warning'}>
            <Typography variant="body2">
              {exportMode === 'full' 
                ? '✅ Полный экспорт включает все медиа-файлы. Структура будет работать на любом боте после импорта.'
                : '⚠️ Быстрый экспорт сохраняет только File ID. Медиа-файлы будут работать только на текущем боте. Для импорта на другой бот используйте полный экспорт.'}
            </Typography>
          </Alert>
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button
            onClick={() => {
              setExportDialogOpen(false);
              setExportTemplateName('');
              setExportDescription('');
              setExportMode('quick');
            }}
            variant="outlined"
            disabled={exporting}
          >
            Отмена
          </Button>
          <Button
            onClick={handleExportStructure}
            variant="contained"
            disabled={!exportTemplateName.trim() || exporting}
            startIcon={exporting ? <CircularProgress size={20} color="inherit" /> : <FileDownload />}
          >
            {exporting ? 'Экспорт...' : 'Экспортировать'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Import Structure Dialog */}
      <Dialog open={importDialogOpen} onClose={() => setImportDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Импорт структуры бота</DialogTitle>
        <DialogContent>
          <Box sx={{ mb: 2 }}>
            <input
              accept=".json,.zip"
              style={{ display: 'none' }}
              id="import-file-input"
              type="file"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) {
                  setImportFile(file);
                }
              }}
            />
            <label htmlFor="import-file-input">
              <Button
                variant="outlined"
                component="span"
                startIcon={<FileUpload />}
                fullWidth
                sx={{ mb: 2 }}
              >
                {importFile ? importFile.name : 'Выбрать файл (.json или .zip)'}
              </Button>
            </label>
            
            {importFile && (
              <Alert severity="info" sx={{ mb: 2 }}>
                <Typography variant="body2">
                  Выбран файл: <strong>{importFile.name}</strong><br />
                  Размер: {(importFile.size / 1024 / 1024).toFixed(2)} MB
                </Typography>
              </Alert>
            )}
          </Box>
          
          <Divider sx={{ my: 2 }} />
          
          <FormControlLabel
            control={
              <Switch
                checked={importReplaceExisting}
                onChange={(e) => setImportReplaceExisting(e.target.checked)}
                color="primary"
              />
            }
            label={
              <Box>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  Заменить существующие данные
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Если включено, все существующие разделы, категории и контент будут удалены перед импортом
                </Typography>
              </Box>
            }
            sx={{ mb: 2, alignItems: 'flex-start' }}
          />
          
          <FormControlLabel
            control={
              <Switch
                checked={importUploadMedia}
                onChange={(e) => setImportUploadMedia(e.target.checked)}
                color="primary"
                disabled={!importFile || !importFile.name.endsWith('.zip')}
              />
            }
            label={
              <Box>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  Загрузить медиа-файлы в бот
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {importFile?.name.endsWith('.zip') 
                    ? 'Автоматически загрузит все медиа-файлы из архива в текущий бот и обновит File ID'
                    : 'Доступно только для ZIP-архивов с медиа-файлами'}
                </Typography>
              </Box>
            }
            sx={{ mb: 2, alignItems: 'flex-start' }}
          />
          
          <Alert severity="info">
            <Typography variant="body2">
              {importFile?.name.endsWith('.zip')
                ? '✅ Обнаружен ZIP-архив с медиа-файлами. Медиа будет автоматически загружено в бот.'
                : importFile?.name.endsWith('.json')
                ? '⚠️ Обнаружен JSON-файл (быстрый экспорт). File ID будут проверены на валидность. Если File ID не работают на этом боте, медиа может не отображаться.'
                : 'Выберите файл для импорта (.json или .zip)'}
            </Typography>
          </Alert>
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button
            onClick={() => {
              setImportDialogOpen(false);
              setImportFile(null);
              setImportReplaceExisting(false);
              setImportUploadMedia(true);
            }}
            variant="outlined"
            disabled={importing}
          >
            Отмена
          </Button>
          <Button
            onClick={handleImportStructure}
            variant="contained"
            disabled={!importFile || importing}
            startIcon={importing ? <CircularProgress size={20} color="inherit" /> : <FileUpload />}
          >
            {importing ? 'Импорт...' : 'Импортировать'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Add Admin Dialog */}
      <Dialog open={adminDialogOpen} onClose={() => setAdminDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Добавить администратора</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Telegram ID"
            fullWidth
            variant="outlined"
            value={newAdminId}
            onChange={(e) => setNewAdminId(e.target.value)}
            helperText="Введите Telegram ID пользователя"
            sx={{ mb: 2 }}
          />
          <FormControl fullWidth sx={{ mb: 2 }}>
            <InputLabel>Роль</InputLabel>
            <Select
              value={newAdminRole}
              onChange={(e) => setNewAdminRole(e.target.value)}
              label="Роль"
              MenuProps={{ disableScrollLock: true }}
            >
              <MenuItem value="admin">
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Chip label="admin" size="small" color="primary" />
                  <Typography variant="body2">Администратор</Typography>
                </Box>
              </MenuItem>
              <MenuItem value="super_admin">
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Chip label="super_admin" size="small" color="error" />
                  <Typography variant="body2">Супер-администратор</Typography>
                </Box>
              </MenuItem>
              <MenuItem value="editor">
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Chip label="editor" size="small" color="secondary" />
                  <Typography variant="body2">Редактор</Typography>
                </Box>
              </MenuItem>
            </Select>
            <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
              Выберите роль: admin (обычный), super_admin (полный доступ), editor (редактор)
            </Typography>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAdminDialogOpen(false)} color="secondary">
            Отмена
          </Button>
          <Button onClick={handleAddAdmin} color="primary" variant="contained" disabled={adminLoading}>
            {adminLoading ? <CircularProgress size={24} /> : 'Добавить'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Диалог добавления/редактирования бота */}
      <Dialog open={botDialogOpen} onClose={handleCloseBotDialog} maxWidth="sm" fullWidth>
        <DialogTitle>{editingBot ? 'Редактировать бота' : 'Добавить бота'}</DialogTitle>
        <DialogContent>
          {!editingBot && (
            <>
              <TextField
                autoFocus
                margin="dense"
                label="Токен бота"
                fullWidth
                variant="outlined"
                type={showTokenInDialog ? 'text' : 'password'}
                value={newBotToken}
                onChange={(e) => {
                  setNewBotToken(e.target.value);
                  setTestedUsername(null); // Сбрасываем username при изменении токена
                }}
                helperText="Токен от @BotFather (например: 123456:ABC-DEF1234...)"
                InputProps={{
                  endAdornment: (
                    <IconButton
                      onClick={() => setShowTokenInDialog(!showTokenInDialog)}
                      edge="end"
                      size="small"
                      sx={{ mr: -1 }}
                    >
                      {showTokenInDialog ? <VisibilityOff /> : <Visibility />}
                    </IconButton>
                  ),
                }}
                sx={{ mb: 2 }}
              />
              <TextField
                margin="dense"
                label="Имя бота"
                fullWidth
                variant="outlined"
                value={newBotName}
                onChange={(e) => setNewBotName(e.target.value)}
                helperText="Произвольное имя. Если пусто — подставится username."
                sx={{ mb: 2 }}
              />
              <TextField
                margin="dense"
                label="Username"
                fullWidth
                variant="outlined"
                value={newBotUsername}
                onChange={(e) => setNewBotUsername(e.target.value)}
                placeholder="username без @ (при тесте подставится автоматически)"
                sx={{ mb: 2 }}
              />
              <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
                <Button
                  variant="outlined"
                  startIcon={testingToken ? <CircularProgress size={16} /> : <CheckCircle />}
                  onClick={handleTestToken}
                  disabled={!newBotToken || testingToken || botsLoading}
                  size="small"
                >
                  {testingToken ? 'Проверка...' : 'Тест токена'}
                </Button>
                {testedUsername && (
                  <Chip
                    label={`Username: @${testedUsername}`}
                    color="success"
                    size="small"
                    icon={<CheckCircle />}
                  />
                )}
              </Box>
            </>
          )}
          {editingBot && (
            <>
              <TextField
                margin="dense"
                label="Имя бота"
                fullWidth
                variant="outlined"
                value={newBotName}
                onChange={(e) => setNewBotName(e.target.value)}
                helperText="Произвольное имя. Если пусто — подставится username."
                sx={{ mb: 2 }}
              />
              <TextField
                margin="dense"
                label="Username"
                fullWidth
                variant="outlined"
                value={newBotUsername}
                onChange={(e) => setNewBotUsername(e.target.value)}
                placeholder="username без @ (можно обновить через тест)"
                sx={{ mb: 2 }}
              />
              <Button
                variant="outlined"
                startIcon={<CheckCircle />}
                onClick={async () => {
                  try {
                    if (!editingBot) return;
                    const info = await apiService.getBotInfoFromTelegram(editingBot.id);
                    const uname = info?.bot_info?.username;
                    if (uname) {
                      setNewBotUsername(uname);
                      setSnackbar({
                        open: true,
                        message: `Username получен: @${uname}`,
                        severity: 'success',
                      });
                    } else {
                      setSnackbar({
                        open: true,
                        message: 'Username не получен',
                        severity: 'warning',
                      });
                    }
                  } catch (e: any) {
                    setSnackbar({
                      open: true,
                      message: `Ошибка получения username: ${e.message || ''}`,
                      severity: 'error',
                    });
                  }
                }}
                size="small"
                sx={{ mb: 1 }}
              >
                Получить username
              </Button>
            </>
          )}
          {editingBot && (
            <Alert severity="info" sx={{ mt: 1 }}>
              <Typography variant="body2">
                Токен бота нельзя изменить после создания. Для смены токена создайте нового бота.
              </Typography>
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseBotDialog} color="secondary" disabled={botsLoading || testingToken}>
            Отмена
          </Button>
          <Button 
            onClick={handleSaveBot} 
            color="primary" 
            variant="contained" 
            disabled={botsLoading || testingToken || (!editingBot && !newBotToken)}
          >
            {botsLoading ? <CircularProgress size={24} /> : editingBot ? 'Сохранить' : 'Добавить'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Уведомления */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={handleCloseSnackbar}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          onClose={handleCloseSnackbar}
          severity={snackbar.severity}
          sx={{ width: '100%' }}
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default SettingsPage;
