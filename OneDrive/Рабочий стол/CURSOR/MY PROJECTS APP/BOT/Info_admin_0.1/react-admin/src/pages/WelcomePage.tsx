import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Typography,
  Paper,
  Grid,
  Card,
  CardContent,
  CardActions,
  Button,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Switch,
  FormControlLabel,
  Checkbox,
  CircularProgress,
  Alert,
  Tabs,
  Tab,
  Snackbar,
  InputAdornment,
  Tooltip,
  IconButton,
  LinearProgress,
  Avatar,
  Divider,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
} from '@mui/material';
import {
  Add,
  Edit,
  Delete,
  WavingHand,
  Message,
  Image,
  PlayArrow,
  Search,
  Visibility,
  VisibilityOff,
  UploadFile,
  Close,
  CheckCircle,
  Error,
  Info,
  Warning,
  Description,
  AudioFile,
  KeyboardVoice,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { pageSettings } from '../utils/localStorage';
import { renderTextPreview } from '../utils/markdownRenderer';
import { Tag } from '../types';

type WelcomeMessage = {
  id: number;
  title: string;
  text?: string;
  is_active: boolean;
  created_at: string;
  // дополнительные поля могут приходить из API
  [key: string]: any;
};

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
      id={`welcome-tabpanel-${index}`}
      aria-labelledby={`welcome-tab-${index}`}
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

const WelcomePage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const textRef = useRef<HTMLTextAreaElement | null>(null);
  const contactInfoRef = useRef<HTMLTextAreaElement | null>(null);
  const [welcomeMessages, setWelcomeMessages] = useState<WelcomeMessage[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [openDialog, setOpenDialog] = useState(false);
  const [editingMessage, setEditingMessage] = useState<WelcomeMessage | null>(null);
  const [tabValue, setTabValue] = useState(0);
  const [selectedContactTag, setSelectedContactTag] = useState<string>('');
  const [formData, setFormData] = useState({
    title: '',
    text: '',
    photo_file_id: '',
    video_file_id: '',
    document_file_id: '',
    audio_file_id: '',
    voice_file_id: '',
    button_text: '',
    button_url: '',
    button_callback: '',
    parse_mode: 'HTML',
    disable_web_page_preview: false,
    order_index: 1,
    is_active: true,
    show_contact_button: false,
    contact_button_text: '',
    contact_type: '',
    contact_info: '',
    contact_request_name: true,
    contact_request_phone: true,
    contact_request_message: true,
  });
  
  // Состояние для пользовательских тегов
  const [tags, setTags] = useState<Tag[]>([]);
  
  // Состояние для поиска и фильтрации с сохранением в localStorage
  const defaultSettings = {
    searchTerm: '',
    statusFilter: 'all' as 'all' | 'active' | 'inactive',
    mediaFilter: 'all' as 'all' | 'photo' | 'video' | 'text_only',
    viewMode: 'grid' as 'grid' | 'list',
  };
  
  const savedSettings = pageSettings.load('welcome', defaultSettings);
  
  const [searchTerm, setSearchTerm] = useState(savedSettings.searchTerm);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>(savedSettings.statusFilter);
  const [mediaFilter, setMediaFilter] = useState<'all' | 'photo' | 'video' | 'text_only'>(savedSettings.mediaFilter);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>(savedSettings.viewMode);
  
  // Сохранение настроек при изменении
  useEffect(() => {
    pageSettings.save('welcome', {
      searchTerm,
      statusFilter,
      mediaFilter,
      viewMode,
    });
  }, [searchTerm, statusFilter, mediaFilter, viewMode]);
  
  // Состояние для загрузки файлов
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  const [uploadingVideo, setUploadingVideo] = useState(false);
  const [uploadingDoc, setUploadingDoc] = useState(false);
  const [uploadingAudio, setUploadingAudio] = useState(false);
  const [uploadingVoice, setUploadingVoice] = useState(false);
  const [photoUploadProgress, setPhotoUploadProgress] = useState(0);
  const [videoUploadProgress, setVideoUploadProgress] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await apiService.getWelcomeMessages(true);
      setWelcomeMessages(data.messages || []);
    } catch (err) {
      console.error('Error loading welcome messages:', err);
      setError('Ошибка загрузки данных');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Загружаем пользовательские теги при открытии диалога
  useEffect(() => {
    if (openDialog) {
      apiService.getTags(true).then((res) => setTags(res.tags || [])).catch(() => {});
    }
  }, [openDialog]);

  const handleCreate = () => {
    setEditingMessage(null);
    setSelectedContactTag('');
    setFormData({
      title: '',
      text: '',
      photo_file_id: '',
      video_file_id: '',
      document_file_id: '',
      audio_file_id: '',
      voice_file_id: '',
      button_text: '',
      button_url: '',
      button_callback: '',
      parse_mode: 'HTML',
      disable_web_page_preview: false,
      order_index: 1,
      is_active: true,
      show_contact_button: false,
      contact_button_text: '',
      contact_type: '',
      contact_info: '',
      contact_request_name: true,
      contact_request_phone: true,
      contact_request_message: true,
    });
    setOpenDialog(true);
  };

  const handleEdit = (message: WelcomeMessage) => {
    setEditingMessage(message);
    const contactInfo = (message as any).contact_info || '';
    // Попытка найти тег по значению contact_info
    const foundTag = tags.find((t) => t.tag_value === contactInfo);
    setSelectedContactTag(foundTag ? foundTag.id?.toString() || '' : '');
    setFormData({
      title: message.title,
      text: message.text || '',
      photo_file_id: message.photo_file_id || '',
      video_file_id: message.video_file_id || '',
      document_file_id: message.document_file_id || '',
      audio_file_id: message.audio_file_id || '',
      voice_file_id: message.voice_file_id || '',
      button_text: (message as any).button_text || '',
      button_url: (message as any).button_url || '',
      button_callback: (message as any).button_callback || '',
      parse_mode: (message as any).parse_mode || 'HTML',
      disable_web_page_preview: !!(message as any).disable_web_page_preview,
      order_index: (message as any).order_index || 1,
      is_active: message.is_active,
      show_contact_button: !!(message as any).show_contact_button,
      contact_button_text: (message as any).contact_button_text || '',
      contact_type: (message as any).contact_type || '',
      contact_info: contactInfo,
      contact_request_name: (message as any).contact_request_name !== undefined ? !!(message as any).contact_request_name : true,
      contact_request_phone: (message as any).contact_request_phone !== undefined ? !!(message as any).contact_request_phone : true,
      contact_request_message: (message as any).contact_request_message !== undefined ? !!(message as any).contact_request_message : true,
    });
    setOpenDialog(true);
  };

  const handleSave = async () => {
    try {
      if (editingMessage) {
        // Update existing message
        await apiService.updateWelcomeMessage(editingMessage.id, formData);
        showNotification('Приветственное сообщение успешно обновлено', 'success');
      } else {
        // Create new message
        await apiService.createWelcomeMessage(formData);
        showNotification('Приветственное сообщение успешно создано', 'success');
      }
      
      setOpenDialog(false);
      loadData();
    } catch (err) {
      console.error('Error saving welcome message:', err);
      showNotification('Ошибка сохранения приветственного сообщения', 'error');
    }
  };

  const handleDelete = async (id: number) => {
    if (window.confirm('Вы уверены, что хотите удалить это приветственное сообщение?')) {
      try {
        await apiService.deleteWelcomeMessage(id);
        showNotification('Приветственное сообщение успешно удалено', 'success');
        loadData();
      } catch (err) {
        console.error('Error deleting welcome message:', err);
        showNotification('Ошибка удаления приветственного сообщения', 'error');
      }
    }
  };

  const handleToggleActive = async (id: number, currentStatus: boolean) => {
    try {
      await apiService.updateWelcomeMessage(id, { is_active: !currentStatus });
      showNotification(`Приветственное сообщение ${!currentStatus ? 'активировано' : 'деактивировано'}`, 'success');
      loadData();
    } catch (err) {
      console.error('Error toggling message status:', err);
      showNotification('Ошибка изменения статуса сообщения', 'error');
    }
  };

  const handleFileUpload = async (type: 'photo' | 'video' | 'document' | 'audio' | 'voice', file: File) => {
    setUploadError(null);
    const setUploadingMap: Record<string, (v: boolean) => void> = {
      photo: setUploadingPhoto,
      video: setUploadingVideo,
      document: setUploadingDoc,
      audio: setUploadingAudio,
      voice: setUploadingVoice,
    };
    const setProgress = type === 'photo' ? setPhotoUploadProgress : type === 'video' ? setVideoUploadProgress : undefined;

    setUploadingMap[type](true);
    if (setProgress) setProgress(0);

    try {
      const response = await apiService.uploadFile(file, type);

      if (response.file_id) {
        setFormData(prev => ({
          ...prev,
          [`${type}_file_id`]: response.file_id
        }));
        const labelMap: Record<string, string> = {
          photo: 'Фото',
          video: 'Видео',
          document: 'Документ',
          audio: 'Аудио',
          voice: 'Голосовое',
        };
        showNotification(`${labelMap[type]} успешно загружено`, 'success');
      } else {
        console.error('File ID not received from server');
        setUploadError('File ID not received from server');
      }
    } catch (err) {
      console.error(`Error uploading ${type}:`, err);
      const labelMap: Record<string, string> = {
        photo: 'фото',
        video: 'видео',
        document: 'документа',
        audio: 'аудио',
        voice: 'голосового',
      };
      setUploadError(`Ошибка загрузки ${labelMap[type]}.`);
      showNotification(`Ошибка загрузки ${labelMap[type]}`, 'error');
    } finally {
      setUploadingMap[type](false);
      if (setProgress) setProgress(0);
    }
  };

  const handleRemoveFile = (type: 'photo' | 'video' | 'document' | 'audio' | 'voice') => {
    setFormData(prev => ({
      ...prev,
      [`${type}_file_id`]: ''
    }));
    const labelMap: Record<string, string> = {
      photo: 'Фото',
      video: 'Видео',
      document: 'Документ',
      audio: 'Аудио',
      voice: 'Голосовое',
    };
    showNotification(`${labelMap[type]} удалено`, 'info');
  };

  const insertAtCursor = (textToInsert: string) => {
    const textarea = textRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const next = current.slice(0, start) + textToInsert + current.slice(end);
    textarea.value = next;
    setFormData(prev => ({ ...prev, text: next }));
    const pos = start + textToInsert.length;
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

  // Функции для форматирования текста (как в ContentModal)
  const getWrap = (mode: string, type: 'bold' | 'italic' | 'underline' | 'strike' | 'code' | 'link') => {
    if (mode === 'HTML') {
      const map: Record<string, [string, string]> = {
        bold: ['<b>', '</b>'],
        italic: ['<i>', '</i>'],
        underline: ['<u>', '</u>'],
        strike: ['<s>', '</s>'],
        code: ['<code>', '</code>'],
        link: ['<a href="https://example.com">', '</a>'],
      };
      return map[type];
    }
    if (mode === 'Markdown') {
      const map: Record<string, [string, string]> = {
        bold: ['**', '**'],
        italic: ['*', '*'],
        underline: ['__', '__'],
        strike: ['~~', '~~'],
        code: ['`', '`'],
        link: ['[', '](https://example.com)'],
      };
      return map[type];
    }
    if (mode === 'MarkdownV2') {
      const map: Record<string, [string, string]> = {
        bold: ['*', '*'],
        italic: ['_', '_'],
        underline: ['__', '__'],
        strike: ['~', '~'],
        code: ['`', '`'],
        link: ['[', '](https://example.com)'],
      };
      return map[type];
    }
    return ['', ''];
  };

  const wrapSelection = (type: 'bold' | 'italic' | 'underline' | 'strike' | 'code' | 'link') => {
    const textarea = textRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const selected = current.slice(start, end) || '';
    const [before, after] = getWrap(formData.parse_mode || 'HTML', type);
    const next = current.slice(0, start) + before + selected + after + current.slice(end);
    const pos = start + before.length + selected.length;
    textarea.value = next;
    setFormData(prev => ({ ...prev, text: next }));
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

  const renderPreview = () => {
    const text = formData.text || '';
    const parseMode = formData.parse_mode || 'HTML';
    const renderedHtml = renderTextPreview(text, parseMode);
    
    return (
      <Box 
        sx={{ 
          whiteSpace: 'pre-wrap',
          '& b': { fontWeight: 'bold' },
          '& i': { fontStyle: 'italic' },
          '& u': { textDecoration: 'underline' },
          '& s': { textDecoration: 'line-through' },
          '& code': { 
            fontFamily: 'monospace',
            backgroundColor: isDarkMode ? '#2c2c2c' : '#f5f5f5',
            padding: '2px 4px',
            borderRadius: '3px',
            fontSize: '0.9em',
          },
          '& a': {
            color: 'primary.main',
            textDecoration: 'none',
            '&:hover': {
              textDecoration: 'underline',
            },
          },
        }} 
        dangerouslySetInnerHTML={{ __html: renderedHtml }} 
      />
    );
  };

  const renderFormattingHelper = () => (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        gap: 1,
        p: 1.5,
        border: `1px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        borderRadius: 1,
        backgroundColor: isDarkMode ? '#1a1a1a' : '#fafafa',
        mb: 2,
      }}
    >
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, alignItems: 'center' }}>
        <Typography variant="body2" sx={{ mr: 1, fontWeight: 600 }}>
          Формат:
        </Typography>
        {(['bold', 'italic', 'underline', 'strike', 'code', 'link'] as const).map((t) => (
          <Button
            key={t}
            size="small"
            variant="outlined"
            onClick={() => wrapSelection(t)}
          >
            {t === 'bold' && 'Жирный'}
            {t === 'italic' && 'Курсив'}
            {t === 'underline' && 'Подчеркнутый'}
            {t === 'strike' && 'Зачеркнутый'}
            {t === 'code' && 'Код'}
            {t === 'link' && 'Ссылка'}
          </Button>
        ))}
      </Box>
      
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, alignItems: 'center' }}>
        <Typography variant="body2" sx={{ fontWeight: 600, mr: 1 }}>
          Переменные:
        </Typography>
        {['{first_name}', '{last_name}', '{username}', '{full_name}'].map((v) => (
          <Chip
            key={v}
            label={v}
            size="small"
            onClick={() => insertAtCursor(v)}
            clickable
          />
        ))}
      </Box>
      
      {/* Пользовательские теги */}
      {tags.filter((t) => t.is_active !== false).length > 0 && (
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, alignItems: 'center', mt: 1 }}>
          <Typography variant="body2" sx={{ fontWeight: 600, mr: 1 }}>
            Теги:
          </Typography>
          {tags
            .filter((t) => t.is_active !== false)
            .map((t) => (
              <Chip
                key={t.id}
                label={t.display_name || t.tag_name}
                size="small"
                onClick={() => insertAtCursor(t.tag_value || '')}
                clickable
                color="primary"
                variant="outlined"
              />
            ))}
        </Box>
      )}
    </Box>
  );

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

  // Фильтрация сообщений
  const filteredMessages = welcomeMessages.filter(message => {
    const matchesSearch = message.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         (message.text && message.text.toLowerCase().includes(searchTerm.toLowerCase()));
    
    const matchesStatus = statusFilter === 'all' || 
                         (statusFilter === 'active' && message.is_active) ||
                         (statusFilter === 'inactive' && !message.is_active);
    
    const matchesMedia = mediaFilter === 'all' ||
                        (mediaFilter === 'photo' && message.photo_file_id) ||
                        (mediaFilter === 'video' && message.video_file_id) ||
                        (mediaFilter === 'text_only' && !message.photo_file_id && !message.video_file_id && !message.document_file_id && !message.audio_file_id && !message.voice_file_id);
    
    return matchesSearch && matchesStatus && matchesMedia;
  });

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" sx={{ mb: 3, fontWeight: 600 }}>
        Управление приветствием
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Statistics */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card
            sx={{
              background: isDarkMode
                ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
              border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
            }}
          >
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Всего сообщений
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#2196f3' }}>
                    {welcomeMessages.length}
                  </Typography>
                </Box>
                <WavingHand color="primary" sx={{ fontSize: 40 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card
            sx={{
              background: isDarkMode
                ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
              border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
            }}
          >
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Активных
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#4caf50' }}>
                    {welcomeMessages.filter(m => m.is_active).length}
                  </Typography>
                </Box>
                <CheckCircle color="success" sx={{ fontSize: 40 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card
            sx={{
              background: isDarkMode
                ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
              border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
            }}
          >
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    С фото
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#ff9800' }}>
                    {welcomeMessages.filter(m => m.photo_file_id).length}
                  </Typography>
                </Box>
                <Image color="warning" sx={{ fontSize: 40 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card
            sx={{
              background: isDarkMode
                ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
              border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
            }}
          >
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    С видео
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#9c27b0' }}>
                    {welcomeMessages.filter(m => m.video_file_id).length}
                  </Typography>
                </Box>
                <PlayArrow color="secondary" sx={{ fontSize: 40 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Search and Filters */}
      <Card
        sx={{
          background: isDarkMode
            ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
            : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
          mb: 3,
        }}
      >
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                placeholder="Поиск сообщений..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <Search />
                    </InputAdornment>
                  ),
                }}
              />
            </Grid>
            
            <Grid item xs={12} md={2}>
              <FormControl fullWidth>
                <InputLabel>Статус</InputLabel>
                <Select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as 'all' | 'active' | 'inactive')}
                  label="Статус"
                  MenuProps={{ 
                    disableScrollLock: true,
                    PaperProps: {
                      style: {
                        maxHeight: 400,
                      },
                    },
                  }}
                >
                  <MenuItem value="all">Все</MenuItem>
                  <MenuItem value="active">Активные</MenuItem>
                  <MenuItem value="inactive">Неактивные</MenuItem>
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} md={2}>
              <FormControl fullWidth>
                <InputLabel>Медиа</InputLabel>
                <Select
                  value={mediaFilter}
                  onChange={(e) => setMediaFilter(e.target.value as 'all' | 'photo' | 'video' | 'text_only')}
                  label="Медиа"
                  MenuProps={{ 
                    disableScrollLock: true,
                    PaperProps: {
                      style: {
                        maxHeight: 400,
                      },
                    },
                  }}
                >
                  <MenuItem value="all">Все</MenuItem>
                  <MenuItem value="photo">С фото</MenuItem>
                  <MenuItem value="video">С видео</MenuItem>
                  <MenuItem value="text_only">Только текст</MenuItem>
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} md={2}>
              <FormControl fullWidth>
                <InputLabel>Вид</InputLabel>
                <Select
                  value={viewMode}
                  onChange={(e) => setViewMode(e.target.value as 'grid' | 'list')}
                  label="Вид"
                  MenuProps={{ 
                    disableScrollLock: true,
                    PaperProps: {
                      style: {
                        maxHeight: 400,
                      },
                    },
                  }}
                >
                  <MenuItem value="grid">Сетка</MenuItem>
                  <MenuItem value="list">Список</MenuItem>
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} md={2}>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Button
                  variant="contained"
                  startIcon={<Add />}
                  onClick={handleCreate}
                  size="small"
                  fullWidth
                >
                  Создать
                </Button>
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Welcome Messages List */}
      <Card
        sx={{
          background: isDarkMode
            ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
            : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        }}
      >
        <CardContent>
          <Typography variant="h6" sx={{ mb: 2, fontWeight: 600 }}>
            Приветственные сообщения ({filteredMessages.length})
          </Typography>
          
          {filteredMessages.length === 0 ? (
            <Box textAlign="center" py={4}>
              <Typography color="textSecondary">
                {searchTerm || statusFilter !== 'all' || mediaFilter !== 'all'
                  ? 'Сообщения не найдены по заданным критериям' 
                  : 'Приветственные сообщения не найдены'}
              </Typography>
            </Box>
          ) : viewMode === 'grid' ? (
            <Grid container spacing={2}>
              {filteredMessages.map((message) => (
                <Grid item xs={12} sm={6} md={4} key={message.id}>
                  <Card
                    sx={{
                      background: isDarkMode ? '#1a1a1a' : '#ffffff',
                      border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                      '&:hover': {
                        boxShadow: theme => theme.shadows[4],
                        transform: 'translateY(-2px)',
                        transition: 'all 0.2s ease-in-out',
                      },
                    }}
                  >
                    <CardContent>
                      <Box display="flex" alignItems="center" justifyContent="space-between" mb={1}>
                        <Typography variant="h6" component="div" sx={{ fontWeight: 600 }}>
                          {message.title}
                        </Typography>
                        <Chip
                          label={message.is_active ? 'Активно' : 'Неактивно'}
                          color={message.is_active ? 'success' : 'default'}
                          size="small"
                        />
                      </Box>
                      
                      {message.text && (
                        <Typography color="textSecondary" sx={{ mb: 1 }}>
                          {message.text.length > 100 ? `${message.text.substring(0, 100)}...` : message.text}
                        </Typography>
                      )}
                      
                      <Box display="flex" gap={1} sx={{ mb: 1 }}>
                        {message.photo_file_id && (
                          <Chip icon={<Image />} label="Фото" size="small" color="primary" />
                        )}
                        {message.video_file_id && (
                          <Chip icon={<PlayArrow />} label="Видео" size="small" color="secondary" />
                        )}
                      </Box>
                      
                      <Typography variant="body2" color="textSecondary">
                        Создан: {new Date(message.created_at).toLocaleDateString('ru-RU')}
                      </Typography>
                    </CardContent>
                    
                    <CardActions>
                      <Tooltip title={message.is_active ? 'Деактивировать' : 'Активировать'}>
                        <IconButton
                          size="small"
                          onClick={() => handleToggleActive(message.id, message.is_active)}
                          color={message.is_active ? 'success' : 'default'}
                        >
                          {message.is_active ? <Visibility /> : <VisibilityOff />}
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Редактировать">
                        <IconButton
                          size="small"
                          onClick={() => handleEdit(message)}
                          color="primary"
                        >
                          <Edit />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Удалить">
                        <IconButton
                          size="small"
                          onClick={() => handleDelete(message.id)}
                          color="error"
                        >
                          <Delete />
                        </IconButton>
                      </Tooltip>
                    </CardActions>
                  </Card>
                </Grid>
              ))}
            </Grid>
          ) : (
            <List>
              {filteredMessages.map((message) => (
                <ListItem
                  key={message.id}
                  sx={{
                    border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                    borderRadius: 1,
                    mb: 1,
                    backgroundColor: isDarkMode ? '#2c2c2c' : '#ffffff',
                  }}
                >
                  <ListItemAvatar>
                    <Avatar sx={{ bgcolor: 'primary.main' }}>
                      <WavingHand />
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                          {message.title}
                        </Typography>
                        <Chip
                          label={message.is_active ? 'Активно' : 'Неактивно'}
                          color={message.is_active ? 'success' : 'default'}
                          size="small"
                        />
                        {(message as any).parse_mode && (
                          <Chip
                            label={(message as any).parse_mode}
                            size="small"
                            color="primary"
                            variant="outlined"
                          />
                        )}
                      </Box>
                    }
                    secondary={
                      <Box>
                        {message.text && (
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                            {message.text.length > 150 ? `${message.text.substring(0, 150)}...` : message.text}
                          </Typography>
                        )}
                        <Box sx={{ display: 'flex', gap: 1, mb: 0.5 }}>
                          {message.photo_file_id && (
                            <Chip icon={<Image />} label="Фото" size="small" color="primary" />
                          )}
                          {message.video_file_id && (
                            <Chip icon={<PlayArrow />} label="Видео" size="small" color="secondary" />
                          )}
                          {(message as any).document_file_id && (
                            <Chip icon={<Description />} label="Документ" size="small" />
                          )}
                          {(message as any).audio_file_id && (
                            <Chip icon={<AudioFile />} label="Аудио" size="small" color="primary" />
                          )}
                          {(message as any).voice_file_id && (
                            <Chip icon={<KeyboardVoice />} label="Голосовое" size="small" color="secondary" />
                          )}
                        </Box>
                        <Typography variant="caption" color="text.secondary">
                          Создан: {new Date(message.created_at).toLocaleDateString('ru-RU')}
                        </Typography>
                      </Box>
                    }
                  />
                  <Box sx={{ display: 'flex', gap: 1 }}>
                    <Tooltip title={message.is_active ? 'Деактивировать' : 'Активировать'}>
                      <IconButton
                        size="small"
                        onClick={() => handleToggleActive(message.id, message.is_active)}
                        color={message.is_active ? 'success' : 'default'}
                      >
                        {message.is_active ? <Visibility /> : <VisibilityOff />}
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Редактировать">
                      <IconButton
                        size="small"
                        onClick={() => handleEdit(message)}
                        color="primary"
                      >
                        <Edit />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Удалить">
                      <IconButton
                        size="small"
                        onClick={() => handleDelete(message.id)}
                        color="error"
                      >
                        <Delete />
                      </IconButton>
                    </Tooltip>
                  </Box>
                </ListItem>
              ))}
            </List>
          )}
        </CardContent>
      </Card>

      {/* Create/Edit Dialog */}
      <Dialog open={openDialog} onClose={() => setOpenDialog(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          {editingMessage ? 'Редактировать приветствие' : 'Создать приветствие'}
        </DialogTitle>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3, pt: 1 }}>
            {/* Название */}
            <TextField
              fullWidth
              label="Название"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            />
            
            {/* Текст сообщения */}
            <TextField
              fullWidth
              label="Текст сообщения"
              multiline
              rows={6}
              value={formData.text}
              onChange={(e) => setFormData({ ...formData, text: e.target.value })}
              inputRef={textRef}
              placeholder="Введите текст приветственного сообщения..."
            />

            {/* Панель форматирования */}
            {renderFormattingHelper()}

            {/* Формат текста */}
            <FormControl fullWidth>
              <InputLabel>Формат текста</InputLabel>
              <Select
                value={formData.parse_mode}
                label="Формат текста"
                onChange={(e) => setFormData({ ...formData, parse_mode: e.target.value })}
                MenuProps={{ 
                  disableScrollLock: true,
                  PaperProps: { style: { maxHeight: 400 } }
                }}
              >
                <MenuItem value="HTML">HTML</MenuItem>
                <MenuItem value="Markdown">Markdown</MenuItem>
                <MenuItem value="MarkdownV2">MarkdownV2</MenuItem>
                <MenuItem value="">Без форматирования</MenuItem>
              </Select>
            </FormControl>

            {/* Отключить предпросмотр ссылок */}
            <FormControlLabel
              control={
                <Switch
                  checked={formData.disable_web_page_preview}
                  onChange={(e) => setFormData({ ...formData, disable_web_page_preview: e.target.checked })}
                />
              }
              label="Отключить предпросмотр ссылок"
            />

            {/* Предпросмотр */}
            {formData.text && (
              <Card
                sx={{
                  backgroundColor: isDarkMode ? '#161616' : '#f7f7f7',
                  border: `1px solid ${isDarkMode ? '#333' : '#ddd'}`,
                }}
              >
                <CardContent>
                  <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>
                    Предпросмотр
                  </Typography>
                  {renderPreview()}
                  <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mt: 1 }}>
                    {formData.photo_file_id && <Chip size="small" label={`Фото: ${formData.photo_file_id}`} />}
                    {formData.video_file_id && <Chip size="small" label={`Видео: ${formData.video_file_id}`} />}
                    {formData.document_file_id && <Chip size="small" label={`Документ: ${formData.document_file_id}`} />}
                    {formData.audio_file_id && <Chip size="small" label={`Аудио: ${formData.audio_file_id}`} />}
                    {formData.voice_file_id && <Chip size="small" label={`Голосовое: ${formData.voice_file_id}`} />}
                  </Box>
                </CardContent>
              </Card>
            )}

            <Divider />

            {/* Показывать кнопку контакта */}
            <FormControlLabel
              control={
                <Switch
                  checked={formData.show_contact_button}
                  onChange={(e) => setFormData({ ...formData, show_contact_button: e.target.checked })}
                />
              }
              label="Показывать кнопку контакта"
            />

            {/* Настройки кнопки контакта */}
            {formData.show_contact_button && (
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, pl: 4 }}>
                <TextField
                  fullWidth
                  label="Текст кнопки контакта"
                  value={formData.contact_button_text}
                  onChange={(e) => setFormData({ ...formData, contact_button_text: e.target.value })}
                />
                <FormControl fullWidth>
                  <InputLabel>Тип связи</InputLabel>
                  <Select
                    value={formData.contact_type}
                    onChange={(e) => setFormData({ ...formData, contact_type: e.target.value })}
                    label="Тип связи"
                    MenuProps={{ 
                      disableScrollLock: true,
                      PaperProps: { style: { maxHeight: 400 } }
                    }}
                  >
                    <MenuItem value="">Выберите тип связи</MenuItem>
                    <MenuItem value="info">Информация для связи</MenuItem>
                    <MenuItem value="request">Оставить заявку</MenuItem>
                  </Select>
                </FormControl>
                
                {/* Информация для связи */}
                {formData.contact_type === 'info' && (
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                    <FormControl fullWidth>
                      <InputLabel>Шаблон контакта (тег)</InputLabel>
                      <Select
                        value={selectedContactTag}
                        label="Шаблон контакта (тег)"
                        onChange={(e) => {
                          const tagId = e.target.value;
                          setSelectedContactTag(tagId);
                          const found = tags.find((t) => t.id?.toString() === tagId);
                          if (found?.tag_value) {
                            setFormData({ ...formData, contact_info: found.tag_value });
                          }
                        }}
                        MenuProps={{ 
                          disableScrollLock: true,
                          PaperProps: { style: { maxHeight: 400 } }
                        }}
                      >
                        <MenuItem value="">— Без шаблона —</MenuItem>
                        {tags.map((tag) => (
                          <MenuItem key={tag.id} value={tag.id?.toString() ?? ''}>
                            {tag.display_name || tag.tag_name || `Тег #${tag.id}`}
                          </MenuItem>
                        ))}
                      </Select>
                      <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5 }}>
                        Выберите ранее созданный тег или впишите вручную ниже
                      </Typography>
                    </FormControl>

                    {/* Текстовый редактор для контактной информации */}
                    <Box>
                      <Typography variant="body2" sx={{ mb: 1, fontWeight: 600 }}>
                        Контактная информация
                      </Typography>
                      <Box
                        sx={{
                          display: 'flex',
                          flexWrap: 'wrap',
                          gap: 1,
                          alignItems: 'center',
                          p: 1,
                          border: `1px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                          borderRadius: 1,
                          backgroundColor: isDarkMode ? '#1a1a1a' : '#fafafa',
                          mb: 1,
                        }}
                      >
                        <Typography variant="body2" sx={{ mr: 1, fontWeight: 600 }}>
                          Формат:
                        </Typography>
                        {(['bold', 'italic', 'link'] as const).map((t) => (
                          <Button
                            key={t}
                            size="small"
                            variant="outlined"
                            onClick={() => {
                              const textarea = contactInfoRef.current;
                              if (!textarea) return;
                              const start = textarea.selectionStart || 0;
                              const end = textarea.selectionEnd || 0;
                              const current = textarea.value || '';
                              const selected = current.slice(start, end) || '';
                              const [before, after] = getWrap(formData.parse_mode || 'HTML', t);
                              const next = current.slice(0, start) + before + selected + after + current.slice(end);
                              const pos = start + before.length + selected.length;
                              textarea.value = next;
                              setFormData({ ...formData, contact_info: next });
                              requestAnimationFrame(() => {
                                textarea.focus();
                                textarea.setSelectionRange(pos, pos);
                              });
                            }}
                          >
                            {t === 'bold' && 'Жирный'}
                            {t === 'italic' && 'Курсив'}
                            {t === 'link' && 'Ссылка'}
                          </Button>
                        ))}
                      </Box>
                      <TextField
                        label="Контактные данные"
                        value={formData.contact_info}
                        onChange={(e) => setFormData({ ...formData, contact_info: e.target.value })}
                        fullWidth
                        multiline
                        minRows={4}
                        inputRef={contactInfoRef}
                        placeholder="Введите контактную информацию:
• Телефон: +7 (999) 123-45-67
• Telegram: @your_username
• Email: your@email.com
• Сайт: https://yoursite.com"
                        sx={{
                          '& .MuiOutlinedInput-inputMultiline': {
                            resize: 'vertical',
                            minHeight: 120,
                          },
                        }}
                      />
                    </Box>
                  </Box>
                )}
                
                {/* Оставить заявку - выбор полей */}
                {formData.contact_type === 'request' && (
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600, mb: 1 }}>
                      Запрашиваемые данные:
                    </Typography>
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={formData.contact_request_name}
                          onChange={(e) => setFormData({ ...formData, contact_request_name: e.target.checked })}
                        />
                      }
                      label="Имя"
                    />
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={formData.contact_request_phone}
                          onChange={(e) => setFormData({ ...formData, contact_request_phone: e.target.checked })}
                        />
                      }
                      label="Телефон"
                    />
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={formData.contact_request_message}
                          onChange={(e) => setFormData({ ...formData, contact_request_message: e.target.checked })}
                        />
                      }
                      label="Вопрос/сообщение"
                    />
                  </Box>
                )}
              </Box>
            )}

            <Divider />

            {/* Порядок */}
            <TextField
              fullWidth
              label="Порядок"
              type="number"
              value={formData.order_index}
              onChange={(e) => setFormData({ ...formData, order_index: parseInt(e.target.value) || 1 })}
            />

            {/* Кнопка действия */}
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Кнопка действия
            </Typography>
            <TextField
              fullWidth
              label="Текст кнопки"
              value={formData.button_text}
              onChange={(e) => setFormData({ ...formData, button_text: e.target.value })}
            />
            <TextField
              fullWidth
              label="URL"
              value={formData.button_url}
              onChange={(e) => setFormData({ ...formData, button_url: e.target.value })}
            />
            <TextField
              fullWidth
              label="Callback данные"
              value={formData.button_callback}
              onChange={(e) => setFormData({ ...formData, button_callback: e.target.value })}
            />

            <Divider />

            {/* Медиа-файлы */}
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Медиа-файлы
            </Typography>
            
            <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 2 }}>
              <Tabs value={tabValue} onChange={(e, newValue) => setTabValue(newValue)}>
                <Tab label="Фото" />
                <Tab label="Видео" />
              </Tabs>
            </Box>
            
            <TabPanel value={tabValue} index={0}>
                <Box sx={{ border: '1px dashed grey', p: 2, mb: 2, textAlign: 'center' }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Загрузить фото
                  </Typography>
                  {formData.photo_file_id ? (
                    <Box>
                      <Chip
                        icon={<Image />}
                        label={`Фото загружено (${formData.photo_file_id.substring(0, 8)}...)`}
                        onDelete={() => handleRemoveFile('photo')}
                        color="primary"
                        variant="outlined"
                        sx={{ mb: 1 }}
                      />
                      <Typography variant="caption" color="text.secondary" display="block">
                        File ID: {formData.photo_file_id}
                      </Typography>
                    </Box>
                  ) : (
                    <>
                      <input
                        accept="image/*"
                        style={{ display: 'none' }}
                        id="upload-photo"
                        type="file"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) handleFileUpload('photo', file);
                        }}
                        disabled={uploadingPhoto}
                      />
                      <label htmlFor="upload-photo">
                        <Button
                          variant="outlined"
                          component="span"
                          startIcon={<UploadFile />}
                          disabled={uploadingPhoto}
                        >
                          Загрузить фото
                        </Button>
                      </label>
                      {uploadingPhoto && (
                        <Box sx={{ width: '100%', mt: 1 }}>
                          <LinearProgress variant="determinate" value={photoUploadProgress} />
                          <Typography variant="caption" color="text.secondary">{photoUploadProgress}%</Typography>
                        </Box>
                      )}
                    </>
                  )}
                </Box>
              </TabPanel>
              
              <TabPanel value={tabValue} index={1}>
                <Box sx={{ border: '1px dashed grey', p: 2, mb: 2, textAlign: 'center' }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Загрузить видео
                  </Typography>
                  {formData.video_file_id ? (
                    <Box>
                      <Chip
                        icon={<PlayArrow />}
                        label={`Видео загружено (${formData.video_file_id.substring(0, 8)}...)`}
                        onDelete={() => handleRemoveFile('video')}
                        color="secondary"
                        variant="outlined"
                        sx={{ mb: 1 }}
                      />
                      <Typography variant="caption" color="text.secondary" display="block">
                        File ID: {formData.video_file_id}
                      </Typography>
                    </Box>
                  ) : (
                    <>
                      <input
                        accept="video/*"
                        style={{ display: 'none' }}
                        id="upload-video"
                        type="file"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) handleFileUpload('video', file);
                        }}
                        disabled={uploadingVideo}
                      />
                      <label htmlFor="upload-video">
                        <Button
                          variant="outlined"
                          component="span"
                          startIcon={<UploadFile />}
                          disabled={uploadingVideo}
                        >
                          Загрузить видео
                        </Button>
                      </label>
                      {uploadingVideo && (
                        <Box sx={{ width: '100%', mt: 1 }}>
                          <LinearProgress variant="determinate" value={videoUploadProgress} />
                          <Typography variant="caption" color="text.secondary">{videoUploadProgress}%</Typography>
                        </Box>
                      )}
                    </>
                  )}
                </Box>
              </TabPanel>

              {/* Документ */}
              <Box sx={{ border: '1px dashed grey', p: 2, mb: 2, textAlign: 'center' }}>
                <Typography variant="subtitle2" gutterBottom>
                  Загрузить документ
                </Typography>
                {formData.document_file_id ? (
                  <Box>
                    <Chip
                      icon={<Description />}
                      label={`Документ загружен (${formData.document_file_id.substring(0, 8)}...)`}
                      onDelete={() => handleRemoveFile('document')}
                      color="default"
                      variant="outlined"
                      sx={{ mb: 1 }}
                    />
                    <Typography variant="caption" color="text.secondary" display="block">
                      File ID: {formData.document_file_id}
                    </Typography>
                  </Box>
                ) : (
                  <>
                    <input
                      style={{ display: 'none' }}
                      id="upload-document"
                      type="file"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload('document', file);
                      }}
                      disabled={uploadingDoc}
                    />
                    <label htmlFor="upload-document">
                      <Button
                        variant="outlined"
                        component="span"
                        startIcon={<UploadFile />}
                        disabled={uploadingDoc}
                      >
                        Загрузить документ
                      </Button>
                    </label>
                    {uploadingDoc && <LinearProgress sx={{ mt: 1 }} />}
                  </>
                )}
              </Box>

              {/* Аудио */}
              <Box sx={{ border: '1px dashed grey', p: 2, mb: 2, textAlign: 'center' }}>
                <Typography variant="subtitle2" gutterBottom>
                  Загрузить аудио
                </Typography>
                {formData.audio_file_id ? (
                  <Box>
                    <Chip
                      icon={<AudioFile />}
                      label={`Аудио загружено (${formData.audio_file_id.substring(0, 8)}...)`}
                      onDelete={() => handleRemoveFile('audio')}
                      color="primary"
                      variant="outlined"
                      sx={{ mb: 1 }}
                    />
                    <Typography variant="caption" color="text.secondary" display="block">
                      File ID: {formData.audio_file_id}
                    </Typography>
                  </Box>
                ) : (
                  <>
                    <input
                      accept="audio/*"
                      style={{ display: 'none' }}
                      id="upload-audio"
                      type="file"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload('audio', file);
                      }}
                      disabled={uploadingAudio}
                    />
                    <label htmlFor="upload-audio">
                      <Button
                        variant="outlined"
                        component="span"
                        startIcon={<UploadFile />}
                        disabled={uploadingAudio}
                      >
                        Загрузить аудио
                      </Button>
                    </label>
                    {uploadingAudio && <LinearProgress sx={{ mt: 1 }} />}
                  </>
                )}
              </Box>

              {/* Голосовое */}
              <Box sx={{ border: '1px dashed grey', p: 2, textAlign: 'center' }}>
                <Typography variant="subtitle2" gutterBottom>
                  Загрузить голосовое
                </Typography>
                {formData.voice_file_id ? (
                  <Box>
                    <Chip
                      icon={<KeyboardVoice />}
                      label={`Голосовое загружено (${formData.voice_file_id.substring(0, 8)}...)`}
                      onDelete={() => handleRemoveFile('voice')}
                      color="secondary"
                      variant="outlined"
                      sx={{ mb: 1 }}
                    />
                    <Typography variant="caption" color="text.secondary" display="block">
                      File ID: {formData.voice_file_id}
                    </Typography>
                  </Box>
                ) : (
                  <>
                    <input
                      accept="audio/*"
                      style={{ display: 'none' }}
                      id="upload-voice"
                      type="file"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload('voice', file);
                      }}
                      disabled={uploadingVoice}
                    />
                    <label htmlFor="upload-voice">
                      <Button
                        variant="outlined"
                        component="span"
                        startIcon={<UploadFile />}
                        disabled={uploadingVoice}
                      >
                        Загрузить голосовое
                      </Button>
                    </label>
                    {uploadingVoice && <LinearProgress sx={{ mt: 1 }} />}
                  </>
                )}
              </Box>

            {uploadError && (
              <Alert severity="error" sx={{ mt: 2 }} onClose={() => setUploadError(null)}>
                {uploadError}
              </Alert>
            )}
          </Box>
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => setOpenDialog(false)}
            disabled={uploadingPhoto || uploadingVideo || uploadingDoc || uploadingAudio || uploadingVoice}
          >
            Отмена
          </Button>
          <Button 
            onClick={handleSave} 
            variant="contained" 
            disabled={uploadingPhoto || uploadingVideo || uploadingDoc || uploadingAudio || uploadingVoice}
          >
            {editingMessage ? 'Сохранить' : 'Создать'}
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

export default WelcomePage;
