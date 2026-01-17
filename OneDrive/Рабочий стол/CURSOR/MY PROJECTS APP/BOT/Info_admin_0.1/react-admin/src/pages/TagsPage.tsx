import React, { useEffect, useState, useRef } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Grid,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Snackbar,
  Alert,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControlLabel,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
} from '@mui/material';
import {
  Add,
  Edit,
  Delete,
  Category,
  CheckCircle,
  Block,
  Translate,
} from '@mui/icons-material';
import { apiService } from '../services/api';
import { Tag, TagCreateRequest, TagUpdateRequest } from '../types';
import { pageSettings } from '../utils/localStorage';
import { useTheme } from '../context/ThemeContext';
import { renderTextPreview } from '../utils/markdownRenderer';

const TagsPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [tags, setTags] = useState<Tag[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  // Состояние для фильтрации с сохранением в localStorage
  const defaultSettings = {
    search: '',
    statusFilter: 'all' as 'all' | 'active' | 'inactive',
  };
  
  const savedSettings = pageSettings.load('tags', defaultSettings);
  const [search, setSearch] = useState(savedSettings.search);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>(savedSettings.statusFilter);
  const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' as 'success' | 'error' | 'info' | 'warning' });
  
  // Сохранение настроек при изменении
  useEffect(() => {
    pageSettings.save('tags', {
      search,
      statusFilter,
    });
  }, [search, statusFilter]);

  // Dialog
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingTag, setEditingTag] = useState<Tag | null>(null);
  const tagValueRef = useRef<HTMLTextAreaElement | null>(null);
  const [formData, setFormData] = useState<TagCreateRequest & { parse_mode?: string }>({
    tag_name: '',
    tag_value: '',
    display_name: '',
    description: '',
    is_active: true,
    order_index: 0,
    parse_mode: 'HTML',
  });

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await apiService.getTags(true);
      setTags(res.tags || []);
    } catch (err) {
      console.error(err);
      setError('Ошибка загрузки тегов');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const filteredTags = tags.filter((tag) => {
    const searchText = `${tag.display_name} ${tag.tag_name} ${tag.tag_value} ${tag.description || ''}`.toLowerCase();
    const matchesSearch = searchText.includes(search.toLowerCase());
    const matchesStatus =
      statusFilter === 'all' ||
      (statusFilter === 'active' && tag.is_active) ||
      (statusFilter === 'inactive' && !tag.is_active);
    return matchesSearch && matchesStatus;
  });

  const openCreate = () => {
    setEditingTag(null);
    setFormData({
      tag_name: '',
      tag_value: '',
      display_name: '',
      description: '',
      is_active: true,
      order_index: 0,
      parse_mode: 'HTML',
    });
    setDialogOpen(true);
  };

  const openEdit = (tag: Tag) => {
    setEditingTag(tag);
    setFormData({
      tag_name: tag.tag_name,
      tag_value: tag.tag_value,
      display_name: tag.display_name,
      description: tag.description || '',
      is_active: tag.is_active,
      order_index: tag.order_index,
      parse_mode: (tag as any).parse_mode || 'HTML',
    });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    try {
      if (editingTag) {
        await apiService.updateTag(editingTag.id, formData as TagUpdateRequest);
        showSnackbar('Тег обновлен', 'success');
      } else {
        await apiService.createTag(formData);
        showSnackbar('Тег создан', 'success');
      }
      setDialogOpen(false);
      loadData();
    } catch (err: any) {
      showSnackbar(err?.message || 'Ошибка сохранения тега', 'error');
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Удалить тег?')) return;
    try {
      await apiService.deleteTag(id);
      showSnackbar('Тег удалён', 'success');
      loadData();
    } catch (err: any) {
      showSnackbar(err?.message || 'Ошибка удаления', 'error');
    }
  };

  const handleToggle = async (id: number, current: boolean) => {
    try {
      await apiService.updateTag(id, { is_active: !current });
      showSnackbar('Статус изменён', 'success');
      loadData();
    } catch (err: any) {
      showSnackbar(err?.message || 'Ошибка изменения статуса', 'error');
    }
  };

  const showSnackbar = (message: string, severity: 'success' | 'error' | 'info' | 'warning') => {
    setSnackbar({ open: true, message, severity });
  };

  const closeSnackbar = () => setSnackbar((s) => ({ ...s, open: false }));

  // Функция транслитерации
  const transliterate = (text: string): string => {
    const translitMap: { [key: string]: string } = {
      'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
      'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
      'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
      'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
      'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
      ' ': '_', '-': '_', '.': '_', ',': '_', '!': '', '?': '', ':': '', ';': '',
      '"': '', "'": '', '(': '', ')': '', '[': '', ']': '', '{': '', '}': ''
    };

    return text
      .toLowerCase()
      .split('')
      .map(char => translitMap[char] || char)
      .join('')
      .replace(/[^a-z0-9_]/g, '')  // Удаляем все недопустимые символы
      .replace(/_+/g, '_')  // Заменяем множественные подчеркивания на одно
      .replace(/^_|_$/g, '');  // Убираем подчеркивания в начале и конце
  };

  // Проверка на дубликат ключа и генерация уникального ключа
  const generateUniqueTagName = async (baseName: string): Promise<string> => {
    let tagName = baseName;
    let counter = 1;
    
    // Проверяем существующие теги
    while (tags.some(tag => tag.tag_name === tagName && (!editingTag || tag.id !== editingTag.id))) {
      tagName = `${baseName}_${counter}`;
      counter++;
    }
    
    return tagName;
  };

  // Функции для форматирования текста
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
    const textarea = tagValueRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const selected = current.slice(start, end) || '';
    const [before, after] = getWrap(formData.parse_mode || 'HTML', type);
    const next = current.slice(0, start) + before + selected + after + current.slice(end);
    const pos = start + before.length + selected.length;
    textarea.value = next;
    setFormData(prev => ({ ...prev, tag_value: next }));
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

  const renderPreview = () => {
    const text = formData.tag_value || '';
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

  // Обработка транслитерации
  const handleTransliterate = async () => {
    const displayName = formData.display_name.trim();
    
    if (!displayName) {
      showSnackbar('Сначала введите отображаемое название', 'warning');
      return;
    }

    const transliterated = transliterate(displayName);
    
    if (!transliterated) {
      showSnackbar('Не удалось преобразовать название', 'error');
      return;
    }

    // Генерируем уникальный ключ
    const uniqueTagName = await generateUniqueTagName(transliterated);
    
    setFormData({ ...formData, tag_name: uniqueTagName });
    
    if (uniqueTagName !== transliterated) {
      showSnackbar(`Ключ создан с суффиксом: ${uniqueTagName}`, 'info');
    } else {
      showSnackbar(`Преобразовано: ${uniqueTagName}`, 'success');
    }
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" sx={{ fontWeight: 600 }}>
          Теги
        </Typography>
        <Button variant="contained" startIcon={<Add />} onClick={openCreate}>
          Создать тег
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="Поиск по названию, ключу или значению"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </Grid>
            <Grid item xs={12} sm={3}>
              <FormControl fullWidth>
                <InputLabel>Статус</InputLabel>
                <Select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as 'all' | 'active' | 'inactive')}
                  label="Статус"
                >
                  <MenuItem value="all">Все</MenuItem>
                  <MenuItem value="active">Активные</MenuItem>
                  <MenuItem value="inactive">Неактивные</MenuItem>
                </Select>
              </FormControl>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
            Список тегов ({filteredTags.length})
          </Typography>
          <TableContainer component={Paper}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Отображаемое название</TableCell>
                  <TableCell>Ключ</TableCell>
                  <TableCell>Значение</TableCell>
                  <TableCell>Описание</TableCell>
                  <TableCell>Порядок</TableCell>
                  <TableCell>Статус</TableCell>
                  <TableCell align="right">Действия</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {filteredTags.map((tag) => (
                  <TableRow key={tag.id} hover>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Category fontSize="small" color="primary" />
                        <Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                            {tag.display_name}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            ID: {tag.id}
                          </Typography>
                        </Box>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Chip label={`{${tag.tag_name}}`} size="small" />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">{tag.tag_value}</Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">
                        {tag.description || '—'}
                      </Typography>
                    </TableCell>
                    <TableCell>{tag.order_index}</TableCell>
                    <TableCell>
                      <Chip
                        label={tag.is_active ? 'Активен' : 'Неактивен'}
                        color={tag.is_active ? 'success' : 'default'}
                        size="small"
                      />
                    </TableCell>
                    <TableCell align="right">
                      <IconButton size="small" onClick={() => handleToggle(tag.id, tag.is_active)}>
                        {tag.is_active ? <Block color="warning" /> : <CheckCircle color="success" />}
                      </IconButton>
                      <IconButton size="small" onClick={() => openEdit(tag)} color="primary">
                        <Edit />
                      </IconButton>
                      <IconButton size="small" onClick={() => handleDelete(tag.id)} color="error">
                        <Delete />
                      </IconButton>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>

      {/* Dialog */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>{editingTag ? 'Редактировать тег' : 'Создать тег'}</DialogTitle>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1 }}>
            <TextField
              label="Отображаемое название"
              value={formData.display_name}
              onChange={(e) => setFormData({ ...formData, display_name: e.target.value })}
              fullWidth
            />
            <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-start' }}>
              <TextField
                label="Ключ тега (tag_name)"
                value={formData.tag_name}
                onChange={(e) => setFormData({ ...formData, tag_name: e.target.value })}
                helperText="Используйте строчные латинские буквы/цифры/нижнее подчеркивание"
                fullWidth
              />
              <Button
                variant="outlined"
                startIcon={<Translate />}
                onClick={handleTransliterate}
                sx={{ mt: 1, minWidth: 120, whiteSpace: 'nowrap' }}
                disabled={!formData.display_name.trim()}
              >
                Транслит
              </Button>
            </Box>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                <FormControl sx={{ minWidth: 150 }}>
                  <InputLabel>Формат текста</InputLabel>
                  <Select
                    value={formData.parse_mode || 'HTML'}
                    onChange={(e) => setFormData({ ...formData, parse_mode: e.target.value })}
                    label="Формат текста"
                    MenuProps={{ 
                      disableScrollLock: true,
                      PaperProps: {
                        style: {
                          maxHeight: 400,
                        },
                      },
                    }}
                  >
                    <MenuItem value="HTML">HTML</MenuItem>
                    <MenuItem value="Markdown">Markdown</MenuItem>
                    <MenuItem value="MarkdownV2">MarkdownV2</MenuItem>
                  </Select>
                </FormControl>
              </Box>
              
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
                }}
              >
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

              <TextField
                label="Значение тега"
                value={formData.tag_value}
                onChange={(e) => setFormData({ ...formData, tag_value: e.target.value })}
                inputRef={tagValueRef}
                fullWidth
                multiline
                rows={4}
                helperText="Значение, которое будет подставляться при использовании тега"
                sx={{ resize: 'vertical', minHeight: 120 }}
              />

              {formData.tag_value && (
                <Box sx={{ mt: 1 }}>
                  <Typography variant="body2" sx={{ mb: 1, fontWeight: 600 }}>
                    Предпросмотр:
                  </Typography>
                  <Box
                    sx={{
                      p: 2,
                      border: '1px solid',
                      borderColor: 'divider',
                      borderRadius: 1,
                      backgroundColor: 'background.paper',
                      minHeight: 60,
                    }}
                  >
                    {renderPreview()}
                  </Box>
                </Box>
              )}
            </Box>
            <TextField
              label="Описание"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              fullWidth
              multiline
              rows={2}
            />
            <TextField
              label="Порядок"
              type="number"
              value={formData.order_index}
              onChange={(e) => setFormData({ ...formData, order_index: parseInt(e.target.value) || 0 })}
              fullWidth
            />
            <FormControlLabel
              control={
                <Switch
                  checked={formData.is_active}
                  onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                />
              }
              label="Активен"
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Отмена</Button>
          <Button variant="contained" onClick={handleSave}>
            {editingTag ? 'Сохранить' : 'Создать'}
          </Button>
        </DialogActions>
      </Dialog>

      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={closeSnackbar}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert severity={snackbar.severity} onClose={closeSnackbar} sx={{ width: '100%' }}>
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default TagsPage;

