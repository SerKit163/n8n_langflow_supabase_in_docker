import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Grid,
  IconButton,
  CircularProgress,
  Alert,
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  ListItemSecondaryAction,
  Snackbar,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Pagination,
} from '@mui/material';
import {
  Add,
  Edit,
  Delete,
  Article,
  PhotoLibrary,
  Visibility,
  VisibilityOff,
  Photo,
  VideoFile,
  Search,
  FilterList,
  Favorite,
  Save,
  SmartToy,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { Content, Section, Category, CreateContentRequest, UpdateContentRequest } from '../types';
import ContentModal from '../components/ContentModal';
import MediaOnlyModal from '../components/MediaOnlyModal';
import { buildCategoryTreeList, getCategoryPrefix } from '../utils/categoryTree';
import { pageSettings } from '../utils/localStorage';

const ContentPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [contents, setContents] = useState<Content[]>([]);
  const [sections, setSections] = useState<Section[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  // Состояние для пагинации с сохранением в localStorage
  const defaultPaginationSettings = {
    page: 1,
    perPage: 30,
  };
  
  const savedPaginationSettings = pageSettings.load('content_pagination', defaultPaginationSettings);
  
  const [page, setPage] = useState(savedPaginationSettings.page);
  const [perPage, setPerPage] = useState(savedPaginationSettings.perPage);
  const [totalCount, setTotalCount] = useState(0);
  
  // Сохранение настроек пагинации
  useEffect(() => {
    pageSettings.save('content_pagination', {
      page,
      perPage,
    });
  }, [page, perPage]);
  
  // Состояние для модального окна
  const [modalOpen, setModalOpen] = useState(false);
  const [editingContent, setEditingContent] = useState<Content | null>(null);
  const [editingMediaOnlyContent, setEditingMediaOnlyContent] = useState<Content | null>(null);
  const [modalLoading, setModalLoading] = useState(false);
  
  // Состояние для модального окна только медиа
  const [mediaOnlyModalOpen, setMediaOnlyModalOpen] = useState(false);
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  // Состояние для фильтрации и поиска с сохранением в localStorage
  const defaultSettings = {
    searchTerm: '',
    selectedSection: '' as number | '',
    selectedCategory: '' as number | '',
    statusFilter: 'all' as 'all' | 'active' | 'inactive',
    sortBy: 'order' as 'order' | 'created_desc' | 'created_asc' | 'updated_desc' | 'updated_asc',
  };
  
  const savedSettings = pageSettings.load('content', defaultSettings);
  
  const [searchTerm, setSearchTerm] = useState(savedSettings.searchTerm);
  const [selectedSection, setSelectedSection] = useState<number | ''>(savedSettings.selectedSection);
  const [selectedCategory, setSelectedCategory] = useState<number | ''>(savedSettings.selectedCategory);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>(savedSettings.statusFilter);
  const [sortBy, setSortBy] = useState<'order' | 'created_desc' | 'created_asc' | 'updated_desc' | 'updated_asc'>(savedSettings.sortBy);
  
  // Сброс страницы при изменении фильтров
  useEffect(() => {
    setPage(1);
  }, [searchTerm, selectedSection, selectedCategory, statusFilter, sortBy]);
  
  // Сохранение настроек при изменении
  useEffect(() => {
    pageSettings.save('content', {
      searchTerm,
      selectedSection,
      selectedCategory,
      statusFilter,
      sortBy,
    });
  }, [searchTerm, selectedSection, selectedCategory, statusFilter, sortBy]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Загружаем ВСЕ контент и разделы (для клиентской фильтрации и пагинации)
      const [contentsResponse, sectionsResponse, categoriesResponse] = await Promise.all([
        apiService.getContents({ page: 1, per_page: 10000, include_inactive: true }), // Загружаем все
        apiService.getSections(),
        apiService.getCategories(),
      ]);
      
      setContents(contentsResponse.contents || []);
      setTotalCount(contentsResponse.total || (contentsResponse.contents || []).length);
      setSections(sectionsResponse.sections || []);
      setCategories(categoriesResponse.categories || []);
    } catch (err) {
      console.error('Error loading data:', err);
      setError('Ошибка загрузки данных');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []); // Загружаем данные только один раз при монтировании

  // Фильтрация контента
  const allFilteredContents = contents
    .filter(content => {
      const matchesSearch = content.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                           content.text?.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesSection = selectedSection === '' || content.section_id === selectedSection;
      const matchesCategory = selectedCategory === '' || (content as any).category_id === selectedCategory;
      const matchesStatus = statusFilter === 'all' || 
                           (statusFilter === 'active' && content.is_active) ||
                           (statusFilter === 'inactive' && !content.is_active);
      
      return matchesSearch && matchesSection && matchesCategory && matchesStatus;
    })
    .sort((a, b) => {
      switch (sortBy) {
        case 'order':
          // С начала (по order_index, возрастание)
          return a.order_index - b.order_index;
        case 'created_desc':
          // С конца по дате создания (новые сначала)
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
        case 'created_asc':
          // С начала по дате создания (старые сначала)
          return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
        case 'updated_desc':
          // С конца по дате обновления (недавно обновленные сначала)
          const aUpdated = (a as any).updated_at ? new Date((a as any).updated_at).getTime() : new Date(a.created_at).getTime();
          const bUpdated = (b as any).updated_at ? new Date((b as any).updated_at).getTime() : new Date(b.created_at).getTime();
          return bUpdated - aUpdated;
        case 'updated_asc':
          // С начала по дате обновления (давно обновленные сначала)
          const aUpdatedAsc = (a as any).updated_at ? new Date((a as any).updated_at).getTime() : new Date(a.created_at).getTime();
          const bUpdatedAsc = (b as any).updated_at ? new Date((b as any).updated_at).getTime() : new Date(b.created_at).getTime();
          return aUpdatedAsc - bUpdatedAsc;
        default:
          return a.order_index - b.order_index;
      }
    });

  // Клиентская пагинация отфильтрованных данных
  const filteredTotalCount = allFilteredContents.length;
  const startIndex = (page - 1) * perPage;
  const endIndex = startIndex + perPage;
  const filteredContents = allFilteredContents.slice(startIndex, endIndex);

  const handleToggleActive = async (contentId: number, currentStatus: boolean) => {
    try {
      await apiService.updateContent(contentId, { is_active: !currentStatus });
      await loadData();
      showNotification('Статус контента обновлен', 'success');
    } catch (err) {
      console.error('Error toggling content status:', err);
      showNotification('Ошибка изменения статуса контента', 'error');
    }
  };

  const handleDelete = async (contentId: number) => {
    if (window.confirm('Вы уверены, что хотите удалить этот контент?')) {
      try {
        await apiService.deleteContent(contentId);
        await loadData(); // Перезагружаем данные
        showNotification('Контент успешно удален', 'success');
      } catch (err) {
        console.error('Error deleting content:', err);
        showNotification('Ошибка удаления контента', 'error');
      }
    }
  };

  // Функции для модального окна
  const handleCreateContent = () => {
    setEditingContent(null);
    setModalOpen(true);
  };

  const handleEditContent = (content: Content) => {
    // Если это медиа-только контент, открываем MediaOnlyModal
    if (content.is_media_only) {
      setEditingMediaOnlyContent(content);
      setMediaOnlyModalOpen(true);
    } else {
      // Иначе открываем стандартный ContentModal
      setEditingContent(content);
      setModalOpen(true);
    }
  };

  const handleCloseModal = () => {
    setModalOpen(false);
    setEditingContent(null);
  };

  const handleSaveContent = async (data: CreateContentRequest | UpdateContentRequest) => {
    try {
      setModalLoading(true);
      
      if (editingContent) {
        // Редактирование существующего контента
        await apiService.updateContent(editingContent.id, data as UpdateContentRequest);
        showNotification('Контент успешно обновлен', 'success');
      } else {
        // Создание нового контента
        await apiService.createContent(data as CreateContentRequest);
        showNotification('Контент успешно создан', 'success');
      }
      
      setPage(1);
      await loadData();
      handleCloseModal();
    } catch (err) {
      console.error('Error saving content:', err);
      showNotification(
        editingContent ? 'Ошибка обновления контента' : 'Ошибка создания контента',
        'error'
      );
    } finally {
      setModalLoading(false);
    }
  };

  const handleSaveMediaOnly = async (data: {
    section_id: number;
    category_id?: number;
    media_files: Array<{ type: string; file_id: string; description?: string }>; // Каждый файл со своим описанием
    order_index: number;
    is_active: boolean;
    show_favorites_button: boolean;
    show_order_button?: boolean;
    order_button_text?: string;
    order_confirmation_message?: string;
    show_contact_button: boolean;
    contact_button_text?: string;
    contact_type?: string;
    contact_info?: string;
    contact_request_name?: boolean;
    contact_request_phone?: boolean;
    contact_request_message?: boolean;
  }) => {
    try {
      setModalLoading(true);
      
      if (editingMediaOnlyContent) {
        // Редактирование существующего медиа-только контента
        // Обновляем только первый файл (для редактирования одного контента)
        const firstMedia = data.media_files[0];
        
        const updateData: any = {
          title: '', // Пустой title для медиа без заголовка
          text: firstMedia.description || '', // Описание для этого файла
          section_id: data.section_id,
          category_id: data.category_id,
          order_index: data.order_index,
          is_active: data.is_active,
          show_favorites_button: data.show_favorites_button,
          show_order_button: data.show_order_button,
          order_button_text: data.order_button_text,
          order_confirmation_message: data.order_confirmation_message,
          show_contact_button: data.show_contact_button,
          contact_button_text: data.contact_button_text,
          contact_type: data.contact_type,
          contact_info: data.contact_info,
          contact_request_name: data.contact_request_name,
          contact_request_phone: data.contact_request_phone,
          contact_request_message: data.contact_request_message,
          // Сбрасываем все file_id, затем устанавливаем нужный
          photo_file_id: null,
          video_file_id: null,
          document_file_id: null,
          audio_file_id: null,
          voice_file_id: null,
        };
        
        // Устанавливаем правильный file_id
        updateData[firstMedia.type === 'photo' ? 'photo_file_id' : 
                   firstMedia.type === 'video' ? 'video_file_id' :
                   firstMedia.type === 'audio' ? 'audio_file_id' :
                   firstMedia.type === 'voice' ? 'voice_file_id' :
                   'document_file_id'] = firstMedia.file_id;
        
        await apiService.updateContent(editingMediaOnlyContent.id, updateData);
        showNotification('Медиа-файл успешно обновлен', 'success');
      } else {
        // Создание нового медиа-только контента
        // Создаем отдельный контент для каждого файла (без группировки)
        const promises = data.media_files.map((media, index) => {
          const contentData: CreateContentRequest = {
            title: '', // Пустой title для медиа без заголовка
            text: media.description || '', // Описание для этого файла
            section_id: data.section_id,
            category_id: data.category_id,
            order_index: data.order_index + index,
            is_active: data.is_active,
            show_favorites_button: data.show_favorites_button,
            show_order_button: data.show_order_button,
            order_button_text: data.order_button_text,
            show_contact_button: data.show_contact_button,
            is_media_only: true, // Помечаем как медиа-только контент
            contact_button_text: data.contact_button_text,
            contact_type: data.contact_type,
            contact_info: data.contact_info,
            contact_request_name: data.contact_request_name,
            contact_request_phone: data.contact_request_phone,
            contact_request_message: data.contact_request_message,
            [media.type === 'photo' ? 'photo_file_id' : 
             media.type === 'video' ? 'video_file_id' :
             media.type === 'audio' ? 'audio_file_id' :
             media.type === 'voice' ? 'voice_file_id' :
             'document_file_id']: media.file_id,
          };
          return apiService.createContent(contentData);
        });

        await Promise.all(promises);
        showNotification(`Успешно создано ${data.media_files.length} медиа-файлов`, 'success');
      }
      
      setPage(1);
      await loadData();
      setEditingMediaOnlyContent(null);
      setMediaOnlyModalOpen(false);
    } catch (err) {
      console.error('Error saving media only:', err);
      showNotification(
        editingMediaOnlyContent ? 'Ошибка обновления медиа-файлов' : 'Ошибка создания медиа-файлов',
        'error'
      );
    } finally {
      setModalLoading(false);
    }
  };

  // Функции для уведомлений
  const showNotification = (message: string, severity: 'success' | 'error' | 'info' | 'warning') => {
    setSnackbar({
      open: true,
      message,
      severity,
    });
  };

  // Состояние для применения сортировки к боту
  const [applyingSort, setApplyingSort] = useState(false);

  // Функция для применения сортировки к боту
  const handleApplySortToBot = async () => {
    try {
      setApplyingSort(true);
      
      // Получаем текущие системные настройки
      const currentSettings = await apiService.getSystemSettings();
      
      // Обновляем только сортировку контента
      const updatedSettings = {
        ...currentSettings,
        content_sort_order: sortBy,
      };
      
      // Сохраняем настройки
      await apiService.updateSystemSettings(updatedSettings);
      
      // Формируем сообщение с информацией о примененной сортировке
      const sortOrderText = sortBy === 'order' ? 'По порядку (order_index)' : 
        sortBy === 'created_desc' ? 'С конца по дате создания' :
        sortBy === 'created_asc' ? 'С начала по дате создания' :
        sortBy === 'updated_desc' ? 'С конца по дате обновления' :
        sortBy === 'updated_asc' ? 'С начала по дате обновления' : 'По порядку';
      
      showNotification(
        `✅ Сортировка "${sortOrderText}" успешно применена к боту! Теперь весь контент в боте будет отображаться в этом порядке.`,
        'success'
      );
    } catch (err) {
      console.error('Error applying sort to bot:', err);
      showNotification('Ошибка применения сортировки к боту', 'error');
    } finally {
      setApplyingSort(false);
    }
  };

  const handleCloseSnackbar = () => {
    setSnackbar(prev => ({ ...prev, open: false }));
  };

  // Получение названия раздела по ID
  const getSectionName = (sectionId: number) => {
    const section = sections.find(s => s.id === sectionId);
    return section ? section.title : 'Неизвестный раздел';
  };

  const getCategoryName = (categoryId?: number) => {
    if (!categoryId) return 'Без категории';
    const category = categories.find(c => c.id === categoryId);
    return category ? category.title : 'Неизвестная категория';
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
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 3,
        }}
      >
        <Typography variant="h4" component="h1" sx={{ fontWeight: 600 }}>
          Управление контентом
        </Typography>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Button
            variant="contained"
            startIcon={<Add />}
            onClick={handleCreateContent}
          >
            Добавить контент
          </Button>
          <Button
            variant="outlined"
            onClick={() => setMediaOnlyModalOpen(true)}
          >
            + Добавить только медиа
          </Button>
        </Box>
      </Box>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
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
              <Typography variant="h4" sx={{ fontWeight: 700, color: '#2196f3' }}>
                {contents.length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Всего контента
              </Typography>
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
              <Typography variant="h4" sx={{ fontWeight: 700, color: '#4caf50' }}>
                {contents.filter(c => c.is_active).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Активного контента
              </Typography>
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
              <Typography variant="h4" sx={{ fontWeight: 700, color: '#ff9800' }}>
                {contents.filter(c => c.photo_file_id).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                С фото
              </Typography>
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
              <Typography variant="h4" sx={{ fontWeight: 700, color: '#9c27b0' }}>
                {contents.filter(c => c.video_file_id).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                С видео
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Filters */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} sm={6} md={3}>
              <TextField
                fullWidth
                label="Поиск по названию или тексту"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                InputProps={{
                  startAdornment: <Search sx={{ mr: 1, color: 'text.secondary' }} />,
                }}
                size="small"
              />
            </Grid>
            <Grid item xs={12} sm={6} md={2}>
              <FormControl fullWidth size="small">
                <InputLabel>Раздел</InputLabel>
                <Select
                  value={selectedSection}
                  onChange={(e) => {
                    setSelectedSection(e.target.value as number | '');
                    // Сбрасываем категорию при изменении раздела
                    setSelectedCategory('');
                  }}
                  label="Раздел"
                  MenuProps={{ 
                    disableScrollLock: true,
                    PaperProps: {
                      style: {
                        maxHeight: 400,
                      },
                    },
                  }}
                >
                  <MenuItem value="">Все разделы</MenuItem>
                  {sections.map(section => (
                    <MenuItem key={section.id} value={section.id}>
                      {section.title}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6} md={2}>
              <FormControl fullWidth size="small">
                <InputLabel>Категория</InputLabel>
                <Select
                  value={selectedCategory}
                  onChange={(e) => setSelectedCategory(e.target.value as number | '')}
                  label="Категория"
                  MenuProps={{ 
                    disableScrollLock: true,
                    PaperProps: {
                      style: {
                        maxHeight: 400,
                      },
                    },
                  }}
                >
                  <MenuItem value="">Все категории</MenuItem>
                  {buildCategoryTreeList(
                    categories,
                    selectedSection ? Number(selectedSection) : null
                  ).map(({ category, level }) => (
                    <MenuItem key={category.id} value={category.id}>
                      <Box sx={{ pl: level * 2 }}>
                        {getCategoryPrefix(level)}
                        {category.emoji && <span style={{ marginRight: 4 }}>{category.emoji}</span>}
                        {category.title}
                      </Box>
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6} md={1.5}>
              <FormControl fullWidth size="small">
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
            <Grid item xs={12} sm={6} md={1.5}>
              <FormControl fullWidth size="small">
                <InputLabel>Сортировка</InputLabel>
                <Select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value as any)}
                  label="Сортировка"
                  MenuProps={{ 
                    disableScrollLock: true,
                    PaperProps: {
                      style: {
                        maxHeight: 400,
                      },
                    },
                  }}
                >
                  <MenuItem value="order">С начала (по порядку)</MenuItem>
                  <MenuItem value="created_desc">С конца (новые сначала)</MenuItem>
                  <MenuItem value="created_asc">С начала (старые сначала)</MenuItem>
                  <MenuItem value="updated_desc">По обновлению (новые сначала)</MenuItem>
                  <MenuItem value="updated_asc">По обновлению (старые сначала)</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6} md={1}>
              <Button
                variant="contained"
                color="primary"
                startIcon={applyingSort ? <CircularProgress size={16} color="inherit" /> : <SmartToy />}
                onClick={handleApplySortToBot}
                disabled={applyingSort}
                fullWidth
                size="small"
                sx={{
                  fontWeight: 600,
                  boxShadow: 2,
                  '&:hover': {
                    boxShadow: 4,
                  }
                }}
              >
                {applyingSort ? '...' : 'К боту'}
              </Button>
            </Grid>
            <Grid item xs={12} sm={6} md={1}>
              <Button
                variant="outlined"
                startIcon={<FilterList />}
                onClick={() => {
                  setSearchTerm('');
                  setSelectedSection('');
                  setSelectedCategory('');
                  setStatusFilter('all');
                  setSortBy('order');
                }}
                fullWidth
                size="small"
              >
                Сбросить
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Content List */}
      <Card
        sx={{
          background: isDarkMode
            ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
            : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        }}
      >
        <CardContent>
          <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
            Список контента ({filteredTotalCount})
          </Typography>
          
          {filteredContents.length > 0 ? (
            <List>
              {filteredContents.map((content, index) => (
                <ListItem
                  key={content.id}
                  sx={{
                    borderBottom: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                    '&:last-child': { borderBottom: 'none' },
                    // Визуальное выделение для медиа-только контента
                    ...(content.is_media_only && {
                      backgroundColor: isDarkMode ? 'rgba(33, 150, 243, 0.1)' : 'rgba(33, 150, 243, 0.05)',
                      borderLeft: `4px solid #2196f3`,
                      pl: 2,
                      mb: 1,
                      borderRadius: 1,
                    }),
                  }}
                >
                  <ListItemIcon>
                    {content.is_media_only ? (
                      <PhotoLibrary color="primary" />
                    ) : (
                      <Article color="primary" />
                    )}
                  </ListItemIcon>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                        {content.is_media_only && (
                          <Chip
                            icon={<PhotoLibrary />}
                            label="Только медиа"
                            size="small"
                            color="primary"
                            sx={{ fontWeight: 600 }}
                          />
                        )}
                        <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                          {content.title || '(Без заголовка)'}
                        </Typography>
                        <Chip
                          label={content.is_active ? 'Активен' : 'Неактивен'}
                          color={content.is_active ? 'success' : 'default'}
                          size="small"
                        />
                    {content.parse_mode && (
                      <Chip
                        label={content.parse_mode}
                        size="small"
                        color="primary"
                        variant="outlined"
                      />
                    )}
                    {(content as any).show_favorites_button && (
                      <Chip
                        icon={<Favorite />}
                        label="Избранное"
                        size="small"
                        color="warning"
                        variant="outlined"
                      />
                    )}
                    {(content as any).button_text && (
                      <Chip label="Кнопка" size="small" color="secondary" variant="outlined" />
                    )}
                    {(content as any).show_contact_button && (
                      <Chip label="Контакт" size="small" color="info" variant="outlined" />
                    )}
                    {content.is_orphaned && (
                      <Chip
                        label="Без структуры"
                        color="warning"
                        size="small"
                        variant="outlined"
                      />
                    )}
                        {content.photo_file_id && (
                          <Chip
                            icon={<Photo />}
                            label="Фото"
                            color="info"
                            size="small"
                          />
                        )}
                        {content.video_file_id && (
                          <Chip
                            icon={<VideoFile />}
                            label="Видео"
                            color="secondary"
                            size="small"
                          />
                        )}
                    {(content as any).document_file_id && (
                      <Chip icon={<Article />} label="Документ" color="default" size="small" />
                    )}
                    {(content as any).audio_file_id && (
                      <Chip icon={<Article />} label="Аудио" color="primary" size="small" />
                    )}
                    {(content as any).voice_file_id && (
                      <Chip icon={<Article />} label="Голосовое" color="primary" size="small" />
                    )}
                      </Box>
                    }
                    secondary={
                      <Box>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                          {content.text ? `${content.text.substring(0, 100)}${content.text.length > 100 ? '...' : ''}` : 'Без текста'}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                      Раздел: {getSectionName(content.section_id)} • Категория: {getCategoryName((content as any).category_id)} • 
                      Порядок: {content.order_index} • 
                          Создан: {new Date(content.created_at).toLocaleDateString()}
                        </Typography>
                      </Box>
                    }
                  />
                  <ListItemSecondaryAction>
                    <Box sx={{ display: 'flex', gap: 1 }}>
                      <IconButton
                        size="small"
                        onClick={() => handleToggleActive(content.id, content.is_active)}
                        color={content.is_active ? 'success' : 'default'}
                      >
                        {content.is_active ? <Visibility /> : <VisibilityOff />}
                      </IconButton>
                      <IconButton
                        size="small"
                        onClick={() => handleEditContent(content)}
                        color="primary"
                      >
                        <Edit />
                      </IconButton>
                      <IconButton
                        size="small"
                        onClick={() => handleDelete(content.id)}
                        color="error"
                      >
                        <Delete />
                      </IconButton>
                    </Box>
                  </ListItemSecondaryAction>
                </ListItem>
              ))}
            </List>
          ) : (
            <Box
              sx={{
                textAlign: 'center',
                py: 4,
              }}
            >
              <Typography variant="body1" color="text.secondary">
                {searchTerm || selectedSection !== '' || statusFilter !== 'all' 
                  ? 'Контент не найден по заданным фильтрам'
                  : 'Контент не найден'
                }
              </Typography>
              <Button
                variant="contained"
                startIcon={<Add />}
                sx={{ mt: 2 }}
                onClick={handleCreateContent}
              >
                Создать первый контент
              </Button>
            </Box>
          )}

          {filteredTotalCount > 0 && (
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 3, mb: 2, flexWrap: 'wrap', gap: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
                <Typography variant="body2" color="text.secondary">
                  Показано {startIndex + 1}-{Math.min(endIndex, filteredTotalCount)} из {filteredTotalCount}
                </Typography>
                <FormControl size="small" sx={{ minWidth: 120 }}>
                  <InputLabel>На странице</InputLabel>
                  <Select
                    value={perPage}
                    label="На странице"
                    onChange={(e) => {
                      const newPerPage = Number(e.target.value);
                      setPerPage(newPerPage);
                      setPage(1); // Сбрасываем на первую страницу при изменении размера
                    }}
                    MenuProps={{ 
                      disableScrollLock: true,
                      anchorOrigin: {
                        vertical: 'top',
                        horizontal: 'left',
                      },
                      transformOrigin: {
                        vertical: 'bottom',
                        horizontal: 'left',
                      },
                      PaperProps: {
                        style: {
                          maxHeight: 400,
                        },
                      },
                    }}
                  >
                    <MenuItem value={10}>10</MenuItem>
                    <MenuItem value={30}>30</MenuItem>
                    <MenuItem value={50}>50</MenuItem>
                    <MenuItem value={100}>100</MenuItem>
                  </Select>
                </FormControl>
              </Box>
              <Pagination
                count={Math.max(1, Math.ceil(filteredTotalCount / perPage))}
                page={page}
                onChange={(_, value) => {
                  setPage(value);
                  // Прокручиваем вверх при переключении страницы
                  window.scrollTo({ top: 0, behavior: 'smooth' });
                }}
                color="primary"
                shape="rounded"
                size="large"
                showFirstButton
                showLastButton
                siblingCount={2}
                boundaryCount={1}
                sx={{
                  '& .MuiPaginationItem-root': {
                    color: isDarkMode ? '#fff' : 'inherit',
                    '&.Mui-selected': {
                      backgroundColor: isDarkMode ? '#2196f3' : '#1976d2',
                      color: '#fff',
                      '&:hover': {
                        backgroundColor: isDarkMode ? '#42a5f5' : '#1565c0',
                      },
                    },
                    '&:hover': {
                      backgroundColor: isDarkMode ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.04)',
                    },
                  },
                  '& .MuiPaginationItem-icon': {
                    color: isDarkMode ? '#fff' : 'inherit',
                  },
                }}
              />
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Модальное окно для создания/редактирования */}
      <ContentModal
        open={modalOpen}
        onClose={handleCloseModal}
        onSave={handleSaveContent}
        content={editingContent}
        sections={sections}
        categories={categories}
        loading={modalLoading}
        onSectionsUpdate={loadData}
        onCategoriesUpdate={loadData}
      />

      {/* Модальное окно для загрузки только медиа */}
      <MediaOnlyModal
        open={mediaOnlyModalOpen}
        onClose={() => {
          setMediaOnlyModalOpen(false);
          setEditingMediaOnlyContent(null);
        }}
        onSave={handleSaveMediaOnly}
        sections={sections}
        categories={categories}
        content={editingMediaOnlyContent}
        onSectionsUpdate={loadData}
        onCategoriesUpdate={loadData}
      />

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

export default ContentPage;
