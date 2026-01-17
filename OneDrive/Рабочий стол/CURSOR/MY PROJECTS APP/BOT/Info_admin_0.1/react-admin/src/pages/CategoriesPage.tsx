import React, { useState, useEffect } from 'react';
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
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogContentText,
  DialogActions,
  RadioGroup,
  Radio,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Switch,
  FormControlLabel,
  CircularProgress,
  Alert,
  Snackbar,
  InputAdornment,
  Tooltip,
  Collapse,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  ListItemSecondaryAction,
  Checkbox,
  Popover,
  Pagination,
} from '@mui/material';
import {
  Add,
  Edit,
  Delete,
  Folder,
  Search,
  FilterList,
  ExpandMore,
  ExpandLess,
  Visibility,
  VisibilityOff,
  DragIndicator,
  CheckCircle,
  Error,
  EmojiEmotions,
} from '@mui/icons-material';
import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  DragEndEvent,
} from '@dnd-kit/core';
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import {
  useSortable,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { Category, Section } from '../types';
import { pageSettings } from '../utils/localStorage';
import { buildCategoryTreeList, getCategoryPrefix } from '../utils/categoryTree';

// Sortable Category Item Component
interface SortableCategoryItemProps {
  category: Category;
  level: number;
  hasChildren: boolean;
  isExpanded: boolean;
  onToggleExpand: (categoryId: number) => void;
  onEdit: (category: Category) => void;
  onDelete: (id: number) => void;
  onToggleActive: (id: number, currentStatus: boolean) => void;
  isDarkMode: boolean;
  bulkActionMode: boolean;
  isSelected: boolean;
  onSelect: (categoryId: number) => void;
}

const SortableCategoryItem: React.FC<SortableCategoryItemProps> = ({
  category,
  level,
  hasChildren,
  isExpanded,
  onToggleExpand,
  onEdit,
  onDelete,
  onToggleActive,
  isDarkMode,
  bulkActionMode,
  isSelected,
  onSelect,
}) => {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: category.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  };

  return (
    <ListItem
      ref={setNodeRef}
      style={style}
      sx={{
        pl: level * 4,
        border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        borderRadius: 1,
        mb: 1,
        backgroundColor: isDarkMode ? '#2c2c2c' : '#ffffff',
        opacity: isDragging ? 0.5 : 1,
      }}
    >
      <ListItemIcon>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          {bulkActionMode ? (
            <Checkbox
              checked={isSelected}
              onChange={() => onSelect(category.id)}
              color="primary"
            />
          ) : (
            <DragIndicator
              {...attributes}
              {...listeners}
              sx={{
                cursor: 'grab',
                '&:active': { cursor: 'grabbing' },
                color: 'text.secondary',
              }}
            />
          )}
          {hasChildren ? (
            <IconButton
              size="small"
              onClick={() => onToggleExpand(category.id)}
            >
              {isExpanded ? <ExpandLess /> : <ExpandMore />}
            </IconButton>
          ) : (
            <Folder sx={{ ml: 2 }} />
          )}
        </Box>
      </ListItemIcon>
      
      <ListItemText
        primary={
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              {category.title}
            </Typography>
            <Chip
              label={category.is_active ? 'Активна' : 'Неактивна'}
              color={category.is_active ? 'success' : 'default'}
              size="small"
            />
            {category.is_orphaned && (
              <Chip
                label="Без структуры"
                color="warning"
                size="small"
                sx={{ ml: 0.5 }}
              />
            )}
          </Box>
        }
        secondary={
          <Box>
            {category.description && (
              <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                {category.description}
              </Typography>
            )}
            <Typography variant="caption" color="text.secondary">
              Порядок: {category.order_index} • Создан: {new Date(category.created_at).toLocaleDateString('ru-RU')}
            </Typography>
          </Box>
        }
      />
      
      <ListItemSecondaryAction>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Tooltip title={category.is_active ? 'Деактивировать' : 'Активировать'}>
            <IconButton
              size="small"
              onClick={() => onToggleActive(category.id, category.is_active)}
              color={category.is_active ? 'success' : 'default'}
            >
              {category.is_active ? <Visibility /> : <VisibilityOff />}
            </IconButton>
          </Tooltip>
          <Tooltip title="Редактировать">
            <IconButton
              size="small"
              onClick={() => onEdit(category)}
              color="primary"
            >
              <Edit />
            </IconButton>
          </Tooltip>
          <Tooltip title="Удалить">
            <IconButton
              size="small"
              onClick={() => onDelete(category.id)}
              color="error"
            >
              <Delete />
            </IconButton>
          </Tooltip>
        </Box>
      </ListItemSecondaryAction>
    </ListItem>
  );
};

const CategoriesPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [categories, setCategories] = useState<Category[]>([]);
  const [sections, setSections] = useState<Section[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [openDialog, setOpenDialog] = useState(false);
  const [editingCategory, setEditingCategory] = useState<Category | null>(null);
  const [formData, setFormData] = useState({
    section_id: '',
    title: '',
    emoji: '',
    description: '',
    parent_id: '',
    is_active: true,
    order_index: 0,
  });
  
  // Состояние для поиска и фильтрации с сохранением в localStorage
  const defaultSettings = {
    searchTerm: '',
    statusFilter: 'all' as 'all' | 'active' | 'inactive',
    viewMode: 'tree' as 'grid' | 'tree',
    sectionFilter: '' as number | '',
  };
  
  const savedSettings = pageSettings.load('categories', defaultSettings);
  
  // Состояние для пагинации с сохранением в localStorage
  const defaultPaginationSettings = {
    page: 1,
    perPage: 30,
  };
  
  const savedPaginationSettings = pageSettings.load('categories_pagination', defaultPaginationSettings);
  
  const [searchTerm, setSearchTerm] = useState(savedSettings.searchTerm);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>(savedSettings.statusFilter);
  const [viewMode, setViewMode] = useState<'grid' | 'tree'>(savedSettings.viewMode);
  const [sectionFilter, setSectionFilter] = useState<number | ''>(savedSettings.sectionFilter);
  const [page, setPage] = useState(savedPaginationSettings.page);
  const [perPage, setPerPage] = useState(savedPaginationSettings.perPage);
  const [expandedCategories, setExpandedCategories] = useState<Set<number>>(new Set());
  
  // Сброс страницы при изменении фильтров
  useEffect(() => {
    setPage(1);
  }, [searchTerm, statusFilter, sectionFilter]);
  
  // Сохранение настроек при изменении
  useEffect(() => {
    pageSettings.save('categories', {
      searchTerm,
      statusFilter,
      viewMode,
      sectionFilter,
    });
  }, [searchTerm, statusFilter, viewMode, sectionFilter]);
  
  // Сохранение настроек пагинации
  useEffect(() => {
    pageSettings.save('categories_pagination', {
      page,
      perPage,
    });
  }, [page, perPage]);
  
  // Состояние для массовых операций
  const [selectedCategories, setSelectedCategories] = useState<Set<number>>(new Set());
  const [emojiAnchorEl, setEmojiAnchorEl] = useState<HTMLElement | null>(null);
  const [emojiSearch, setEmojiSearch] = useState('');
  const emojiList = [
    '😀','😁','😂','🤣','😃','😄','😅','😆','😉','😊','🙂','🙃','😋','😎','😍','😘','🥰','🤩',
    '🤔','🤨','😐','😑','😶','🙄','😏','😣','😥','😮','🤐','😯','😴','😪','😵','🤯','🤕','🤒',
    '😷','🤢','🤮','🤧','🥵','🥶','🥴','😵‍💫','🤠','😺','😸','😻','😼','😽','🙀','😿','😾',
    '🙈','🙉','🙊','🐶','🐱','🐭','🐹','🐰','🦊','🐻','🐼','🐨','🐯','🦁','🐮','🐷','🐸','🐵',
    '🌍','🌎','🌏','🌐','🪐','⭐','✨','⚡','🔥','🌈','❄️','☀️','🌤️','⛅','🌧️','⛈️','🌩️','🌪️',
    '🌊','🏔️','🏖️','🏜️','🏕️','🏟️','🏛️','🏗️','🛖','🏠','🏡','🏢','🏬','🏭','🏥','🏦','🏪',
    '✈️','🚗','🚕','🚙','🚌','🚎','🏎️','🚓','🚑','🚒','🚚','🚜','🚲','🛴','🏍️','🛵','🚂','🚅',
    '⌚','📱','💻','🖥️','🖨️','🖱️','🎧','📷','🎥','📺','📻','☎️','🧭','⌛','⏰','⏱️','🔋','🔌',
    '💡','🔦','🛢️','🧯','🛠️','🔧','🔨','🪛','🪚','🧱','⚙️','🧰','🪜','⚖️','🔗','⛓️','🧲','🧪',
    '📦','📫','📬','📦','🗂️','📅','📈','📉','📊','📑','📎','🖇️','📌','📍','✂️','🖊️','🖋️','✒️',
    '❤️','🧡','💛','💚','💙','💜','🖤','🤍','🤎','💔','❣️','💕','💞','💓','💗','💖','💘','💝',
    '💰','💸','💳','💎','⚽','🏀','🏈','⚾','🎾','🏐','🏉','🥏','🎱','🏓','🏸','🥅','🏒','🏑','🥍',
    '🎮','🎲','🧩','♟️','🎯','🎳','🎰','🎵','🎶','🎼','🎤','🎧','🎹','🥁','🎷','🎺','🎸','🪗',
  ];
  const [bulkActionMode, setBulkActionMode] = useState(false);
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  // Drag & Drop sensors
  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [categoriesData, sectionsData] = await Promise.all([
        apiService.getCategories(true),
        apiService.getSections(true),
      ]);
      
      console.log('Categories loaded:', categoriesData.categories?.length || 0, 'categories');
      console.log('Sections loaded:', sectionsData.sections?.length || 0, 'sections');
      console.log('Sample category:', categoriesData.categories?.[0]);
      
      setCategories(categoriesData.categories || []);
      setSections(sectionsData.sections || []);
    } catch (err) {
      console.error('Error loading categories data:', err);
      setError('Ошибка загрузки данных');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = () => {
    setEditingCategory(null);
    setFormData({
      section_id: sections.length ? sections[0].id.toString() : '',
      title: '',
      emoji: '',
      description: '',
      parent_id: '',
      is_active: true,
      order_index: 0,
    });
    setOpenDialog(true);
  };

  const handleEdit = (category: Category) => {
    setEditingCategory(category);
    setFormData({
      section_id: (category as any).section_id?.toString() || (sections[0]?.id?.toString() ?? ''),
      title: category.title,
      emoji: category.emoji || '',
      description: category.description || '',
      parent_id: category.parent_id?.toString() || '',
      is_active: category.is_active,
      order_index: category.order_index,
    });
    setOpenDialog(true);
  };

  const handleSave = async () => {
    try {
      const dataToSave = {
        ...formData,
        section_id: formData.section_id ? parseInt(formData.section_id) : 0,
        parent_id: formData.parent_id ? parseInt(formData.parent_id) : undefined,
      };
      if (!dataToSave.section_id) {
        showNotification('Выберите раздел для категории', 'error');
        return;
      }
      
      if (editingCategory) {
        // Update existing category
        await apiService.updateCategory(editingCategory.id, dataToSave);
        showNotification('Категория успешно обновлена', 'success');
      } else {
        // Create new category
        await apiService.createCategory(dataToSave);
        showNotification('Категория успешно создана', 'success');
      }
      
      setOpenDialog(false);
      loadData();
    } catch (err) {
      console.error('Error saving category:', err);
      showNotification('Ошибка сохранения категории', 'error');
    }
  };

  // Состояние для диалога удаления
  const [confirmDeleteDialogOpen, setConfirmDeleteDialogOpen] = useState(false);
  const [deleteRelatedDialogOpen, setDeleteRelatedDialogOpen] = useState(false);
  const [categoryToDelete, setCategoryToDelete] = useState<number | null>(null);
  const [deleteRelated, setDeleteRelated] = useState<boolean>(true);

  const handleDelete = (id: number) => {
    setCategoryToDelete(id);
    setConfirmDeleteDialogOpen(true);
  };

  const handleConfirmDelete = () => {
    setConfirmDeleteDialogOpen(false);
    setDeleteRelatedDialogOpen(true);
  };

  const handleCancelConfirmDelete = () => {
    setConfirmDeleteDialogOpen(false);
    setCategoryToDelete(null);
  };

  const handleFinalConfirmDelete = async () => {
    if (!categoryToDelete) return;
    
    try {
      await apiService.deleteCategory(categoryToDelete, deleteRelated);
      showNotification(
        deleteRelated 
          ? 'Категория и все связанное содержимое удалены' 
          : 'Категория удалена, связанное содержимое помечено как неактивное',
        'success'
      );
      loadData();
      setDeleteRelatedDialogOpen(false);
      setCategoryToDelete(null);
      setDeleteRelated(true);
    } catch (err) {
      console.error('Error deleting category:', err);
      showNotification('Ошибка удаления категории', 'error');
      setDeleteRelatedDialogOpen(false);
    }
  };

  const handleCancelDeleteRelated = () => {
    setDeleteRelatedDialogOpen(false);
    setCategoryToDelete(null);
    setDeleteRelated(true);
  };

  const handleToggleActive = async (id: number, currentStatus: boolean) => {
    try {
      await apiService.updateCategory(id, { is_active: !currentStatus });
      showNotification(`Категория ${!currentStatus ? 'активирована' : 'деактивирована'}`, 'success');
      loadData();
    } catch (err) {
      console.error('Error toggling category status:', err);
      showNotification('Ошибка изменения статуса категории', 'error');
    }
  };

  const handleToggleExpand = (categoryId: number) => {
    const newExpanded = new Set(expandedCategories);
    if (newExpanded.has(categoryId)) {
      newExpanded.delete(categoryId);
    } else {
      newExpanded.add(categoryId);
    }
    setExpandedCategories(newExpanded);
  };

  const handleDragEnd = async (event: DragEndEvent) => {
    const { active, over } = event;

    if (active.id !== over?.id) {
      const oldIndex = filteredCategories.findIndex((item) => item.id === active.id);
      const newIndex = filteredCategories.findIndex((item) => item.id === over?.id);

      const newCategories = arrayMove(filteredCategories, oldIndex, newIndex);
      
      // Обновляем страницу если нужно
      const newPage = Math.ceil((newIndex + 1) / perPage);
      if (newPage !== page) {
        setPage(newPage);
      }
      
      // Update local state immediately for better UX
      setCategories(newCategories);

      try {
        // Update order_index for all moved categories
        const categoryIds = newCategories.map(cat => cat.id);
        await apiService.reorderCategories(categoryIds);
        showNotification('Порядок категорий обновлен', 'success');
      } catch (err) {
        console.error('Error reordering categories:', err);
        showNotification('Ошибка изменения порядка категорий', 'error');
        // Reload data to revert changes
        loadData();
      }
    }
  };

  // Массовые операции
  const handleSelectAll = () => {
    if (selectedCategories.size === filteredCategories.length) {
      setSelectedCategories(new Set());
    } else {
      setSelectedCategories(new Set(filteredCategories.map(cat => cat.id)));
    }
  };

  const handleSelectCategory = (categoryId: number) => {
    const newSelected = new Set(selectedCategories);
    if (newSelected.has(categoryId)) {
      newSelected.delete(categoryId);
    } else {
      newSelected.add(categoryId);
    }
    setSelectedCategories(newSelected);
  };

  const handleBulkActivate = async () => {
    try {
      const promises = Array.from(selectedCategories).map(id =>
        apiService.updateCategory(id, { is_active: true })
      );
      await Promise.all(promises);
      showNotification(`Активировано ${selectedCategories.size} категорий`, 'success');
      setSelectedCategories(new Set());
      loadData();
    } catch (err) {
      console.error('Error bulk activating categories:', err);
      showNotification('Ошибка массовой активации категорий', 'error');
    }
  };

  const handleBulkDeactivate = async () => {
    try {
      const promises = Array.from(selectedCategories).map(id =>
        apiService.updateCategory(id, { is_active: false })
      );
      await Promise.all(promises);
      showNotification(`Деактивировано ${selectedCategories.size} категорий`, 'success');
      setSelectedCategories(new Set());
      loadData();
    } catch (err) {
      console.error('Error bulk deactivating categories:', err);
      showNotification('Ошибка массовой деактивации категорий', 'error');
    }
  };

  const handleBulkDelete = async () => {
    if (window.confirm(`Вы уверены, что хотите удалить ${selectedCategories.size} категорий?`)) {
      try {
        const promises = Array.from(selectedCategories).map(id =>
          apiService.deleteCategory(id)
        );
        await Promise.all(promises);
        showNotification(`Удалено ${selectedCategories.size} категорий`, 'success');
        setSelectedCategories(new Set());
        loadData();
      } catch (err) {
        console.error('Error bulk deleting categories:', err);
        showNotification('Ошибка массового удаления категорий', 'error');
      }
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

  // Фильтрация категорий
  const filteredCategories = categories.filter(category => {
    const matchesSearch = category.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         (category.description && category.description.toLowerCase().includes(searchTerm.toLowerCase()));
    
    const matchesStatus = statusFilter === 'all' || 
                         (statusFilter === 'active' && category.is_active) ||
                         (statusFilter === 'inactive' && !category.is_active);
    
    // Фильтр по разделу: если фильтр не установлен, показываем все категории
    const matchesSection = !sectionFilter || (category as any).section_id === sectionFilter;
    
    return matchesSearch && matchesStatus && matchesSection;
  });
  
  // Пагинация отфильтрованных категорий
  const totalPages = Math.ceil(filteredCategories.length / perPage);
  const startIndex = (page - 1) * perPage;
  const endIndex = startIndex + perPage;
  const paginatedCategories = filteredCategories.slice(startIndex, endIndex);

  // Построение иерархического дерева
  const buildCategoryTree = (categories: Category[], parentId?: number | null): Category[] => {
    return categories
      .filter(cat => {
        // Правильно обрабатываем null, undefined и отсутствие parent_id
        if (parentId === null || parentId === undefined) {
          return !cat.parent_id || cat.parent_id === 0;
        } else {
          return cat.parent_id === parentId;
        }
      })
      .sort((a, b) => a.order_index - b.order_index)
      .map(cat => ({
        ...cat,
        children: buildCategoryTree(categories, cat.id)
      }));
  };

  // Строим дерево из всех категорий для правильного отображения связей
  const allCategoryTree = buildCategoryTree(categories);
  // Строим дерево из отфильтрованных категорий для отображения
  const categoryTree = buildCategoryTree(filteredCategories);
  
  // Для дерева применяем пагинацию к корневым элементам
  const paginatedCategoryTree = categoryTree.slice(startIndex, endIndex);

  // Рендер иерархического дерева с drag & drop
  const renderCategoryTree = (categories: Category[], level = 0) => {
    if (!categories || categories.length === 0) {
      return null;
    }
    
    return categories.map(category => {
      // Проверяем наличие детей во всех категориях, а не только в текущем массиве
      const hasChildren = categories.some(cat => cat.parent_id === category.id) || 
                         filteredCategories.some(cat => cat.parent_id === category.id);
      const isExpanded = expandedCategories.has(category.id);
      
      // Получаем детей из построенного дерева
      const children = category.children || [];
      
      return (
        <React.Fragment key={category.id}>
          <SortableCategoryItem
            category={category}
            level={level}
            hasChildren={hasChildren}
            isExpanded={isExpanded}
            onToggleExpand={handleToggleExpand}
            onEdit={handleEdit}
            onDelete={handleDelete}
            onToggleActive={handleToggleActive}
            isDarkMode={isDarkMode}
            bulkActionMode={bulkActionMode}
            isSelected={selectedCategories.has(category.id)}
            onSelect={handleSelectCategory}
          />
          
          {hasChildren && isExpanded && children.length > 0 && (
            <Collapse in={isExpanded} timeout="auto" unmountOnExit>
              <Box sx={{ pl: level * 2 + 2 }}>
                {renderCategoryTree(children, level + 1)}
              </Box>
            </Collapse>
          )}
        </React.Fragment>
      );
    });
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
        Управление категориями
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
                    Всего категорий
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#2196f3' }}>
                    {categories.length}
                  </Typography>
                </Box>
                <Folder color="primary" sx={{ fontSize: 40 }} />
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
                    {categories.filter(c => c.is_active).length}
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
                    Неактивных
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#ff9800' }}>
                    {categories.filter(c => !c.is_active).length}
                  </Typography>
                </Box>
                <Error color="warning" sx={{ fontSize: 40 }} />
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
                    Корневых
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#9c27b0' }}>
                    {categories.filter(c => !c.parent_id).length}
                  </Typography>
                </Box>
                <Folder color="secondary" sx={{ fontSize: 40 }} />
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
                placeholder="Поиск категорий..."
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
                <InputLabel>Раздел</InputLabel>
                <Select
                  value={sectionFilter}
                  onChange={(e) => setSectionFilter(e.target.value as number | '')}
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
                      {section.emoji} {section.title}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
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
                <InputLabel>Вид</InputLabel>
                <Select
                  value={viewMode}
                  onChange={(e) => setViewMode(e.target.value as 'grid' | 'tree')}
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
                  <MenuItem value="tree">Дерево</MenuItem>
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} md={2}>
              <Box sx={{ display: 'flex', gap: 1, flexDirection: 'column' }}>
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
                <Button
                  variant={bulkActionMode ? "contained" : "outlined"}
                  color={bulkActionMode ? "secondary" : "primary"}
                  onClick={() => {
                    setBulkActionMode(!bulkActionMode);
                    setSelectedCategories(new Set());
                  }}
                  size="small"
                  fullWidth
                >
                  {bulkActionMode ? 'Отменить выбор' : 'Массовые операции'}
                </Button>
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Categories List */}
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
            Список категорий ({filteredCategories.length})
          </Typography>
          
          {filteredCategories.length === 0 ? (
            <Box textAlign="center" py={4}>
              <Typography color="textSecondary">
                {searchTerm || statusFilter !== 'all' 
                  ? 'Категории не найдены по заданным критериям' 
                  : 'Категории не найдены'}
              </Typography>
            </Box>
          ) : viewMode === 'grid' ? (
            <Grid container spacing={2}>
              {paginatedCategories.map((category) => {
                // Находим родительскую категорию
                const parentCategory = category.parent_id 
                  ? filteredCategories.find(cat => cat.id === category.parent_id)
                  : null;
                
                // Находим подкатегории
                const subCategories = filteredCategories.filter(cat => cat.parent_id === category.id);
                
                return (
                <Grid item xs={12} sm={6} md={4} key={category.id}>
                  <Card
                    sx={{
                      background: isDarkMode ? '#1a1a1a' : '#ffffff',
                        border: `2px solid ${category.parent_id ? (isDarkMode ? '#4a5568' : '#cbd5e0') : (isDarkMode ? '#2d3748' : '#e2e8f0')}`,
                        borderLeft: category.parent_id ? `4px solid ${isDarkMode ? '#4299e1' : '#3182ce'}` : 'none',
                        position: 'relative',
                      '&:hover': {
                        boxShadow: theme => theme.shadows[4],
                        transform: 'translateY(-2px)',
                        transition: 'all 0.2s ease-in-out',
                      },
                    }}
                  >
                      {/* Визуальная связь с родителем */}
                      {category.parent_id && parentCategory && (
                        <Box
                          sx={{
                            position: 'absolute',
                            top: -8,
                            left: -8,
                            width: 16,
                            height: 16,
                            borderRadius: '50%',
                            background: isDarkMode ? '#4299e1' : '#3182ce',
                            border: `2px solid ${isDarkMode ? '#1a1a1a' : '#ffffff'}`,
                            zIndex: 1,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                          }}
                        >
                          <Box
                            sx={{
                              width: 8,
                              height: 8,
                              borderRadius: '50%',
                              background: isDarkMode ? '#1a1a1a' : '#ffffff',
                            }}
                          />
                        </Box>
                      )}
                      
                    <CardContent>
                      <Box display="flex" alignItems="center" justifyContent="space-between" mb={1}>
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flex: 1 }}>
                            {category.parent_id && (
                              <Box
                                sx={{
                                  width: 3,
                                  height: 20,
                                  background: isDarkMode ? '#4299e1' : '#3182ce',
                                  borderRadius: 1,
                                  mr: 0.5,
                                }}
                              />
                            )}
                        <Typography variant="h6" component="div" sx={{ fontWeight: 600 }}>
                          {category.title}
                        </Typography>
                      </Box>
                      <Box sx={{ display: 'flex', gap: 0.5, alignItems: 'center' }}>
                        <Chip
                          label={category.is_active ? 'Активна' : 'Неактивна'}
                          color={category.is_active ? 'success' : 'default'}
                          size="small"
                        />
                        {category.is_orphaned && (
                          <Chip
                            label="Без структуры"
                            color="warning"
                            size="small"
                          />
                        )}
                      </Box>
                      </Box>
                      
                      {category.description && (
                        <Typography color="textSecondary" sx={{ mb: 1 }}>
                          {category.description}
                        </Typography>
                      )}
                      
                        <Box sx={{ mb: 1 }}>
                          <Typography variant="body2" color="text.secondary">
                            {parentCategory ? (
                              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                                <Folder fontSize="small" color="primary" />
                                <span>Родитель: <strong>{parentCategory.title}</strong> (ID {category.parent_id})</span>
                              </Box>
                            ) : (
                              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                                <Folder fontSize="small" />
                                <span>Корневая категория</span>
                              </Box>
                            )}
                      </Typography>
                        </Box>
                        
                        {subCategories.length > 0 && (
                          <Box
                            sx={{
                              mt: 1,
                              p: 1,
                              background: isDarkMode ? '#2a2a2a' : '#f5f5f5',
                              borderRadius: 1,
                              border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                            }}
                          >
                            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                              Подкатегории ({subCategories.length}):
                            </Typography>
                            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                              {subCategories.map(subCat => (
                                <Chip
                                  key={subCat.id}
                                  label={subCat.title}
                                  size="small"
                                  variant="outlined"
                                  sx={{ fontSize: '0.7rem' }}
                                />
                              ))}
                            </Box>
                          </Box>
                        )}
                      
                        <Typography variant="body2" color="text.secondary">
                        Порядок: {category.order_index} • Создан: {new Date(category.created_at).toLocaleDateString('ru-RU')}
                      </Typography>
                    </CardContent>
                    
                    <CardActions>
                      <Tooltip title={category.is_active ? 'Деактивировать' : 'Активировать'}>
                        <IconButton
                          size="small"
                          onClick={() => handleToggleActive(category.id, category.is_active)}
                          color={category.is_active ? 'success' : 'default'}
                        >
                          {category.is_active ? <Visibility /> : <VisibilityOff />}
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Редактировать">
                        <IconButton
                          size="small"
                          onClick={() => handleEdit(category)}
                          color="primary"
                        >
                          <Edit />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Удалить">
                        <IconButton
                          size="small"
                          onClick={() => handleDelete(category.id)}
                          color="error"
                        >
                          <Delete />
                        </IconButton>
                      </Tooltip>
                    </CardActions>
                  </Card>
                </Grid>
                );
              })}
            </Grid>
          ) : (
            <DndContext
              sensors={sensors}
              collisionDetection={closestCenter}
              onDragEnd={handleDragEnd}
            >
              <SortableContext
                items={paginatedCategoryTree.flatMap(cat => {
                  const getAllIds = (cat: Category & { children?: Category[] }): number[] => {
                    const ids = [cat.id];
                    if (cat.children) {
                      cat.children.forEach(child => ids.push(...getAllIds(child)));
                    }
                    return ids;
                  };
                  return getAllIds(cat);
                })}
                strategy={verticalListSortingStrategy}
              >
                <List>
                  {renderCategoryTree(paginatedCategoryTree)}
                </List>
              </SortableContext>
            </DndContext>
          )}
          
          {/* Пагинация */}
          {filteredCategories.length > perPage && (
            <Box sx={{ display: 'flex', justifyContent: 'center', mt: 3, mb: 2 }}>
              <Pagination
                count={totalPages}
                page={page}
                onChange={(_, value) => setPage(value)}
                color="primary"
                shape="rounded"
                size="large"
              />
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Bulk Actions Panel */}
      {bulkActionMode && (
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
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Typography variant="h6" sx={{ fontWeight: 600 }}>
                  Массовые операции
                </Typography>
                <Chip
                  label={`Выбрано: ${selectedCategories.size}`}
                  color="primary"
                  variant="outlined"
                />
                <Button
                  variant="outlined"
                  size="small"
                  onClick={handleSelectAll}
                >
                  {selectedCategories.size === filteredCategories.length ? 'Снять все' : 'Выбрать все'}
                </Button>
              </Box>
              
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Button
                  variant="contained"
                  color="success"
                  size="small"
                  onClick={handleBulkActivate}
                  disabled={selectedCategories.size === 0}
                  startIcon={<Visibility />}
                >
                  Активировать
                </Button>
                <Button
                  variant="contained"
                  color="warning"
                  size="small"
                  onClick={handleBulkDeactivate}
                  disabled={selectedCategories.size === 0}
                  startIcon={<VisibilityOff />}
                >
                  Деактивировать
                </Button>
                <Button
                  variant="contained"
                  color="error"
                  size="small"
                  onClick={handleBulkDelete}
                  disabled={selectedCategories.size === 0}
                  startIcon={<Delete />}
                >
                  Удалить
                </Button>
              </Box>
            </Box>
          </CardContent>
        </Card>
      )}

      {/* Create/Edit Dialog */}
      <Dialog open={openDialog} onClose={() => setOpenDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>
          {editingCategory ? 'Редактировать категорию' : 'Создать категорию'}
        </DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 1 }}>
            <TextField
              fullWidth
              label="Название"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              sx={{ mb: 2 }}
            />

            <TextField
              fullWidth
              label="Эмодзи"
              value={formData.emoji}
              onChange={(e) => setFormData({ ...formData, emoji: e.target.value })}
              InputProps={{
                endAdornment: (
                  <IconButton
                    aria-label="Выбрать эмодзи"
                    onClick={(e) => setEmojiAnchorEl(e.currentTarget)}
                    edge="end"
                    size="small"
                  >
                    <EmojiEmotions />
                  </IconButton>
                ),
              }}
              sx={{ mb: 2 }}
            />
            
            <FormControl fullWidth sx={{ mb: 2 }}>
              <InputLabel>Раздел</InputLabel>
              <Select
                value={formData.section_id}
                onChange={(e) => setFormData({ ...formData, section_id: e.target.value, parent_id: '' })}
                label="Раздел"
                disabled={!sections.length}
                MenuProps={{ disableScrollLock: true }}
              >
                {sections.map((section) => (
                  <MenuItem key={section.id} value={section.id}>
                    {section.title}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            
            <TextField
              fullWidth
              label="Описание"
              multiline
              rows={3}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              sx={{ mb: 2 }}
            />
            
            <FormControl fullWidth sx={{ mb: 2 }}>
              <InputLabel>Родительская категория</InputLabel>
              <Select
                value={formData.parent_id}
                onChange={(e) => setFormData({ ...formData, parent_id: e.target.value })}
                label="Родительская категория"
                MenuProps={{ disableScrollLock: true }}
              >
                <MenuItem value="">
                  <em>Корневая категория</em>
                </MenuItem>
                {categories
                  .filter((c) => {
                    const matchesSection = !formData.section_id || (c as any).section_id == Number(formData.section_id);
                    const notSelf = !editingCategory || c.id !== editingCategory.id;
                    return matchesSection && notSelf;
                  })
                  .map((category) => (
                  <MenuItem key={category.id} value={category.id}>
                      {category.title}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            
            <TextField
              fullWidth
              label="Порядок"
              type="number"
              value={formData.order_index}
              onChange={(e) => setFormData({ ...formData, order_index: parseInt(e.target.value) || 0 })}
              sx={{ mb: 2 }}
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
      <Popover
        open={Boolean(emojiAnchorEl)}
        anchorEl={emojiAnchorEl}
        onClose={() => setEmojiAnchorEl(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        PaperProps={{
          sx: { maxWidth: 340, p: 2, maxHeight: 360, overflowY: 'auto' },
        }}
      >
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          <TextField
            size="small"
            placeholder="Поиск эмодзи..."
            value={emojiSearch}
            onChange={(e) => setEmojiSearch(e.target.value)}
          />
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: 'repeat(8, 1fr)',
              gap: 1,
            }}
          >
            {emojiList
              .filter((e) => e.includes(emojiSearch))
              .map((emoji) => (
                <Button
                  key={emoji}
                  variant="text"
                  onClick={() => {
                    setFormData({ ...formData, emoji });
                    setEmojiAnchorEl(null);
                  }}
                  sx={{
                    minWidth: 0,
                    p: 1,
                    fontSize: 20,
                  }}
                >
                  {emoji}
                </Button>
              ))}
          </Box>
        </Box>
      </Popover>
        <DialogActions>
          <Button onClick={() => setOpenDialog(false)}>
            Отмена
          </Button>
          <Button onClick={handleSave} variant="contained">
            {editingCategory ? 'Сохранить' : 'Создать'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Диалог подтверждения удаления */}
      <Dialog
        open={confirmDeleteDialogOpen}
        onClose={handleCancelConfirmDelete}
      >
        <DialogTitle>Подтверждение удаления</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Вы уверены, что хотите удалить категорию "{categories.find(c => c.id === categoryToDelete)?.title}"?
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCancelConfirmDelete}>Отмена</Button>
          <Button onClick={handleConfirmDelete} color="error" variant="contained">
            Удалить
          </Button>
        </DialogActions>
      </Dialog>

      {/* Диалог выбора удаления связанных данных */}
      <Dialog
        open={deleteRelatedDialogOpen}
        onClose={handleCancelDeleteRelated}
      >
        <DialogTitle>Удаление связанных данных</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Удалить также связанные подкатегории и контент?
          </DialogContentText>
          <RadioGroup
            value={deleteRelated ? 'yes' : 'no'}
            onChange={(e) => setDeleteRelated(e.target.value === 'yes')}
            sx={{ mt: 2 }}
          >
            <FormControlLabel value="yes" control={<Radio />} label="Да, удалить всё" />
            <FormControlLabel value="no" control={<Radio />} label="Нет, оставить связанные данные (пометить как неактивные)" />
          </RadioGroup>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCancelDeleteRelated}>Отмена</Button>
          <Button onClick={handleFinalConfirmDelete} color="error" variant="contained">
            Подтвердить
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

export default CategoriesPage;
