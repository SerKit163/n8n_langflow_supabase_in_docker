import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  CircularProgress,
  Alert,
  Button,
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Avatar,
  IconButton,
  Tooltip,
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
  Snackbar,
} from '@mui/material';
import {
  Campaign,
  Send,
  Add,
  Edit,
  Delete,
  Schedule,
  People,
  Email,
  CheckCircle,
  Error,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import apiService from '../services/api';
import { renderTextPreview } from '../utils/markdownRenderer';
import { Tag } from '../types';

const CampaignPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [campaigns, setCampaigns] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [openDialog, setOpenDialog] = useState(false);
  const [editingCampaign, setEditingCampaign] = useState<any | null>(null);
  const [formData, setFormData] = useState({
    title: '',
    message: '',
    target_type: 'favorites', // По умолчанию пользователи с избранным
    parse_mode: 'HTML',
    scheduled_at: '',
    is_active: true,
  });
  const [tags, setTags] = useState<Tag[]>([]);
  const messageRef = useRef<HTMLTextAreaElement>(null);
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  const loadCampaigns = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await apiService.getCampaigns();
      if (response.success) {
        setCampaigns(response.campaigns);
      } else {
        setError('Ошибка загрузки рассылок');
      }
    } catch (err) {
      console.error('Error loading campaigns:', err);
      setError('Ошибка загрузки рассылок');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCampaigns();
  }, []);

  // Загружаем пользовательские теги при открытии диалога
  useEffect(() => {
    if (openDialog) {
      apiService.getTags(true).then((res) => setTags(res.tags || [])).catch(() => {});
    }
  }, [openDialog]);

  const handleCreate = () => {
    setEditingCampaign(null);
    setFormData({
      title: '',
      message: '',
      target_type: 'favorites',
      parse_mode: 'HTML',
      scheduled_at: '',
      is_active: true,
    });
    setOpenDialog(true);
  };

  const handleEdit = (campaign: any) => {
    setEditingCampaign(campaign);
    setFormData({
      title: campaign.title,
      message: campaign.message,
      target_type: campaign.target_type || 'favorites',
      parse_mode: campaign.parse_mode || 'HTML',
      scheduled_at: campaign.scheduled_at ? campaign.scheduled_at.split('T')[0] : '',
      is_active: campaign.is_active !== undefined ? campaign.is_active : true,
    });
    setOpenDialog(true);
  };

  const insertAtCursor = (textToInsert: string) => {
    const textarea = messageRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const next = current.slice(0, start) + textToInsert + current.slice(end);
    textarea.value = next;
    setFormData(prev => ({ ...prev, message: next }));
    const pos = start + textToInsert.length;
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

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
    const textarea = messageRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const selected = current.slice(start, end) || '';
    const [before, after] = getWrap(formData.parse_mode || 'HTML', type);
    const next = current.slice(0, start) + before + selected + after + current.slice(end);
    const pos = start + before.length + selected.length;
    textarea.value = next;
    setFormData(prev => ({ ...prev, message: next }));
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

  const renderPreview = () => {
    const text = formData.message || '';
    const parseMode = formData.parse_mode || 'HTML';
    const renderedHtml = renderTextPreview(text, parseMode);
    
    return (
      <Box 
        sx={{ 
          whiteSpace: 'pre-wrap',
          p: 2,
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
          borderRadius: 1,
          backgroundColor: isDarkMode ? '#1a1a1a' : '#fafafa',
          minHeight: 100,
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
                onClick={() => insertAtCursor(`{${t.tag_name}}`)}
                clickable
                color="primary"
                variant="outlined"
              />
            ))}
        </Box>
      )}
    </Box>
  );

  const handleSave = async () => {
    try {
      if (editingCampaign) {
        // Update existing campaign
        const result = await apiService.updateCampaign(editingCampaign.id, {
          title: formData.title,
          message: formData.message,
          target_type: formData.target_type,
          parse_mode: formData.parse_mode,
          scheduled_at: formData.scheduled_at || undefined,
          is_active: formData.is_active,
        });
        
        if (result.success) {
          showNotification('Рассылка успешно обновлена', 'success');
        } else {
          showNotification('Ошибка обновления рассылки', 'error');
          return;
        }
      } else {
        // Create new campaign
        const result = await apiService.createCampaign({
          title: formData.title,
          message: formData.message,
          target_type: formData.target_type,
          parse_mode: formData.parse_mode,
          scheduled_at: formData.scheduled_at || undefined,
        });
        
        if (result.success) {
          showNotification('Рассылка успешно создана', 'success');
        } else {
          showNotification('Ошибка создания рассылки', 'error');
          return;
        }
      }
      
      setOpenDialog(false);
      loadCampaigns();
    } catch (err) {
      console.error('Error saving campaign:', err);
      showNotification('Ошибка сохранения рассылки', 'error');
    }
  };

  const handleDelete = async (id: number) => {
    if (window.confirm('Вы уверены, что хотите удалить эту рассылку?')) {
      try {
        const result = await apiService.deleteCampaign(id);
        if (result.success) {
          showNotification('Рассылка успешно удалена', 'success');
          loadCampaigns();
        } else {
          showNotification('Ошибка удаления рассылки', 'error');
        }
      } catch (err) {
        console.error('Error deleting campaign:', err);
        showNotification('Ошибка удаления рассылки', 'error');
      }
    }
  };

  const handleSend = async (id: number) => {
    try {
      const campaign = campaigns.find(c => c.id === id);
      if (!campaign) {
        showNotification('Рассылка не найдена', 'error');
        return;
      }

      // Определяем название целевой аудитории
      const targetType = campaign.target_type || formData.target_type || 'favorites';
      const targetNames: Record<string, string> = {
        'all': 'всем пользователям',
        'active': 'активным пользователям',
        'new': 'новым пользователям',
        'favorites': 'пользователям с избранным'
      };
      const targetName = targetNames[targetType] || 'пользователям';
      
      // Подтверждение отправки
      const confirmed = window.confirm(
        `Отправить рассылку "${campaign.title}" ${targetName}?\n\n` +
        `Текст сообщения:\n${campaign.message.substring(0, 100)}${campaign.message.length > 100 ? '...' : ''}`
      );

      if (!confirmed) {
        return;
      }

      // Отправка рассылки через API с учетом выбранной целевой аудитории
      const parseMode = campaign.parse_mode || 'HTML';
      const result = await apiService.sendMailing(campaign.message, targetType, parseMode);
      
      if (result.success) {
        // Обновляем статистику рассылки в базе данных
        await apiService.updateCampaign(id, {
          status: 'sent',
          sent_count: result.sent,
          failed_count: result.failed,
          total_users: result.total,
          sent_at: new Date().toISOString(),
        });
        
        showNotification(
          `Рассылка отправлена успешно! Отправлено: ${result.sent}, Ошибок: ${result.failed}`,
          result.failed > 0 ? 'warning' : 'success'
        );
        loadCampaigns();
      } else {
        showNotification(result.error || 'Ошибка отправки рассылки', 'error');
      }
    } catch (err: any) {
      console.error('Error sending campaign:', err);
      const errorMessage = err?.detail || err?.message || 'Ошибка отправки рассылки';
      showNotification(errorMessage, 'error');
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

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'sent': return 'success';
      case 'scheduled': return 'warning';
      case 'draft': return 'default';
      default: return 'default';
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'sent': return 'Отправлено';
      case 'scheduled': return 'Запланировано';
      case 'draft': return 'Черновик';
      default: return 'Неизвестно';
    }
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
      <Typography variant="h4" sx={{ mb: 3, fontWeight: 600 }}>
        Управление рассылками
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
                    Всего рассылок
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#2196f3' }}>
                    {campaigns.length}
                  </Typography>
                </Box>
                <Campaign color="primary" sx={{ fontSize: 40 }} />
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
                    Отправлено
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#4caf50' }}>
                    {campaigns.filter(c => c.status === 'sent').length}
                  </Typography>
                </Box>
                <Send color="success" sx={{ fontSize: 40 }} />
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
                    Запланировано
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#ff9800' }}>
                    {campaigns.filter(c => c.status === 'scheduled').length}
                  </Typography>
                </Box>
                <Schedule color="warning" sx={{ fontSize: 40 }} />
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
                    Черновики
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#9e9e9e' }}>
                    {campaigns.filter(c => c.status === 'draft').length}
                  </Typography>
                </Box>
                <Edit color="action" sx={{ fontSize: 40 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Actions */}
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
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="h6" sx={{ fontWeight: 600 }}>
              Рассылки ({campaigns.length})
            </Typography>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={handleCreate}
            >
              Создать рассылку
            </Button>
          </Box>
        </CardContent>
      </Card>

      {/* Campaigns List */}
      <Card
        sx={{
          background: isDarkMode
            ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
            : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        }}
      >
        <CardContent>
          {campaigns.length === 0 ? (
            <Box textAlign="center" py={4}>
              <Typography color="textSecondary">
                Рассылки не найдены
              </Typography>
            </Box>
          ) : (
            <List>
              {campaigns.map((campaign) => (
                <ListItem
                  key={campaign.id}
                  sx={{
                    border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                    borderRadius: 1,
                    mb: 1,
                    backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                  }}
                >
                  <ListItemAvatar>
                    <Avatar sx={{ bgcolor: '#2196f3' }}>
                      <Campaign />
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                          {campaign.title}
                        </Typography>
                        <Chip
                          label={getStatusLabel(campaign.status)}
                          color={getStatusColor(campaign.status) as any}
                          size="small"
                        />
                      </Box>
                    }
                    secondary={
                      <Box>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                          {campaign.message}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          Получателей: {campaign.sent_count}/{campaign.total_users} • 
                          {campaign.scheduled_at && ` Запланировано: ${new Date(campaign.scheduled_at).toLocaleDateString('ru-RU')}`}
                          {campaign.sent_at && ` Отправлено: ${new Date(campaign.sent_at).toLocaleDateString('ru-RU')}`}
                        </Typography>
                      </Box>
                    }
                  />
                  <Box sx={{ display: 'flex', gap: 1 }}>
                    <Tooltip title="Отправить всем пользователям с избранным">
                      <IconButton
                        size="small"
                        onClick={() => handleSend(campaign.id)}
                        color="primary"
                      >
                        <Send />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Редактировать">
                      <IconButton
                        size="small"
                        onClick={() => handleEdit(campaign)}
                        color="primary"
                      >
                        <Edit />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Удалить">
                      <IconButton
                        size="small"
                        onClick={() => handleDelete(campaign.id)}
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
          {editingCampaign ? 'Редактировать рассылку' : 'Создать рассылку'}
        </DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 1 }}>
            <TextField
              fullWidth
              label="Название рассылки"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              sx={{ mb: 2 }}
            />
            
            {renderFormattingHelper()}
            
            <TextField
              fullWidth
              label="Сообщение"
              multiline
              rows={6}
              value={formData.message}
              onChange={(e) => setFormData({ ...formData, message: e.target.value })}
              inputRef={messageRef}
              sx={{ mb: 2 }}
              helperText="Используйте кнопки форматирования выше или переменные пользователя"
            />
            
            {/* Предпросмотр */}
            {formData.message && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" sx={{ mb: 1, fontWeight: 600 }}>
                  Предпросмотр:
                </Typography>
                {renderPreview()}
              </Box>
            )}
            
            {/* Формат текста */}
            <FormControl fullWidth sx={{ mb: 2 }}>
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
            
            <FormControl fullWidth sx={{ mb: 2 }}>
              <InputLabel>Целевая аудитория</InputLabel>
              <Select
                value={formData.target_type}
                onChange={(e) => setFormData({ ...formData, target_type: e.target.value })}
                label="Целевая аудитория"
                MenuProps={{ 
                  disableScrollLock: true,
                  PaperProps: {
                    style: {
                      maxHeight: 400,
                    },
                  },
                }}
              >
                <MenuItem value="all">Все пользователи</MenuItem>
                <MenuItem value="active">Активные пользователи</MenuItem>
                <MenuItem value="new">Новые пользователи</MenuItem>
                <MenuItem value="favorites">Пользователи с избранным</MenuItem>
              </Select>
            </FormControl>
            
            <TextField
              fullWidth
              label="Дата и время отправки"
              type="datetime-local"
              value={formData.scheduled_at}
              onChange={(e) => setFormData({ ...formData, scheduled_at: e.target.value })}
              sx={{ mb: 2 }}
              InputLabelProps={{
                shrink: true,
              }}
            />
            
            <FormControlLabel
              control={
                <Switch
                  checked={formData.is_active}
                  onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                />
              }
              label="Активна"
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenDialog(false)}>
            Отмена
          </Button>
          <Button onClick={handleSave} variant="contained">
            {editingCampaign ? 'Сохранить' : 'Создать'}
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

export default CampaignPage;

