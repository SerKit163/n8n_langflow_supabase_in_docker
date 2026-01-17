import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  Card,
  CardContent,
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
  Select,
  MenuItem,
  Pagination,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogContentText,
  DialogActions,
  RadioGroup,
  FormControlLabel,
  Radio,
} from '@mui/material';
import {
  Add,
  Edit,
  Delete,
  Folder,
  DragIndicator,
  Visibility,
  VisibilityOff,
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
import { Section, CreateSectionRequest, UpdateSectionRequest } from '../types';
import SectionModal from '../components/SectionModal';
import { pageSettings } from '../utils/localStorage';

// Sortable Section Item Component
interface SortableSectionItemProps {
  section: Section;
  onEdit: (section: Section) => void;
  onDelete: (id: number) => void;
  onToggleActive: (id: number, currentStatus: boolean) => void;
  isDarkMode: boolean;
}

const SortableSectionItem: React.FC<SortableSectionItemProps> = ({
  section,
  onEdit,
  onDelete,
  onToggleActive,
  isDarkMode,
}) => {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: section.id });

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
        border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        borderRadius: 1,
        mb: 1,
        backgroundColor: isDarkMode ? '#2c2c2c' : '#ffffff',
        opacity: isDragging ? 0.5 : 1,
      }}
    >
      <ListItemIcon>
        <DragIndicator
          {...attributes}
          {...listeners}
          sx={{
            cursor: 'grab',
            '&:active': { cursor: 'grabbing' },
            color: 'text.secondary',
          }}
        />
      </ListItemIcon>
      <ListItemIcon>
        <Folder color="primary" />
      </ListItemIcon>
      <ListItemText
        primary={
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
              {section.emoji} {section.title}
            </Typography>
            <Chip
              label={section.is_active ? 'Активен' : 'Неактивен'}
              color={section.is_active ? 'success' : 'default'}
              size="small"
            />
          </Box>
        }
        secondary={
          <Box>
            <Typography variant="body2" color="text.secondary">
              {section.description || 'Без описания'}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Порядок: {section.order_index} • Создан: {new Date(section.created_at).toLocaleDateString()}
            </Typography>
          </Box>
        }
      />
      <ListItemSecondaryAction>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <IconButton
            size="small"
            onClick={() => onToggleActive(section.id, section.is_active)}
            color={section.is_active ? 'success' : 'default'}
          >
            {section.is_active ? <Visibility /> : <VisibilityOff />}
          </IconButton>
          <IconButton
            size="small"
            onClick={() => onEdit(section)}
            color="primary"
          >
            <Edit />
          </IconButton>
          <IconButton
            size="small"
            onClick={() => onDelete(section.id)}
            color="error"
          >
            <Delete />
          </IconButton>
        </Box>
      </ListItemSecondaryAction>
    </ListItem>
  );
};

const SectionsPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [sections, setSections] = useState<Section[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmDeleteDialogOpen, setConfirmDeleteDialogOpen] = useState(false);
  const [deleteRelatedDialogOpen, setDeleteRelatedDialogOpen] = useState(false);
  const [sectionToDelete, setSectionToDelete] = useState<number | null>(null);
  const [deleteRelated, setDeleteRelated] = useState(true);
  
  // Состояние для фильтрации с сохранением в localStorage
  const defaultSettings = {
    statusFilter: 'all' as 'all' | 'active' | 'inactive',
  };
  
  const savedSettings = pageSettings.load('sections', defaultSettings);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>(savedSettings.statusFilter);
  
  // Состояние для пагинации с сохранением в localStorage
  const defaultPaginationSettings = {
    page: 1,
    perPage: 30,
  };
  
  const savedPaginationSettings = pageSettings.load('sections_pagination', defaultPaginationSettings);
  const [page, setPage] = useState(savedPaginationSettings.page);
  const [perPage, setPerPage] = useState(savedPaginationSettings.perPage);
  
  // Сброс страницы при изменении фильтров
  useEffect(() => {
    setPage(1);
  }, [statusFilter]);
  
  // Сохранение настроек при изменении
  useEffect(() => {
    pageSettings.save('sections', {
      statusFilter,
    });
  }, [statusFilter]);
  
  // Сохранение настроек пагинации
  useEffect(() => {
    pageSettings.save('sections_pagination', {
      page,
      perPage,
    });
  }, [page, perPage]);
  
  // Состояние для модального окна
  const [modalOpen, setModalOpen] = useState(false);
  const [editingSection, setEditingSection] = useState<Section | null>(null);
  const [modalLoading, setModalLoading] = useState(false);
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  // Sensors для drag and drop
  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  const loadSections = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getSections(true);
      setSections(response.sections);
    } catch (err) {
      console.error('Error loading sections:', err);
      setError('Ошибка загрузки разделов');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSections();
  }, []);

  const filteredSections = sections.filter((section) => {
    if (statusFilter === 'active') return section.is_active;
    if (statusFilter === 'inactive') return !section.is_active;
    return true;
  });
  
  // Пагинация отфильтрованных разделов
  const totalPages = Math.ceil(filteredSections.length / perPage);
  const startIndex = (page - 1) * perPage;
  const endIndex = startIndex + perPage;
  const paginatedSections = filteredSections.slice(startIndex, endIndex);

  const handleToggleActive = async (sectionId: number, currentStatus: boolean) => {
    try {
      await apiService.updateSection(sectionId, { is_active: !currentStatus });
      await loadSections();
    } catch (err) {
      console.error('Error toggling section status:', err);
      setError('Ошибка изменения статуса раздела');
    }
  };

  const handleDelete = (sectionId: number) => {
    setSectionToDelete(sectionId);
    setConfirmDeleteDialogOpen(true);
  };

  const handleConfirmDelete = () => {
    setConfirmDeleteDialogOpen(false);
    setDeleteRelatedDialogOpen(true);
  };

  const handleCancelConfirmDelete = () => {
    setConfirmDeleteDialogOpen(false);
    setSectionToDelete(null);
  };

  const handleFinalConfirmDelete = async () => {
    if (!sectionToDelete) return;
    
    try {
      await apiService.deleteSection(sectionToDelete, deleteRelated);
      await loadSections();
      showNotification(
        deleteRelated 
          ? 'Раздел и все связанное содержимое удалены' 
          : 'Раздел удален, связанное содержимое помечено как неактивное',
        'success'
      );
      setDeleteRelatedDialogOpen(false);
      setSectionToDelete(null);
      setDeleteRelated(true);
    } catch (err) {
      console.error('Error deleting section:', err);
      showNotification('Ошибка удаления раздела', 'error');
      setDeleteRelatedDialogOpen(false);
    }
  };

  const handleCancelDeleteRelated = () => {
    setDeleteRelatedDialogOpen(false);
    setSectionToDelete(null);
    setDeleteRelated(true);
  };

  // Функции для модального окна
  const handleCreateSection = () => {
    setEditingSection(null);
    setModalOpen(true);
  };

  const handleEditSection = (section: Section) => {
    setEditingSection(section);
    setModalOpen(true);
  };

  const handleCloseModal = () => {
    setModalOpen(false);
    setEditingSection(null);
  };

  const handleSaveSection = async (data: CreateSectionRequest | UpdateSectionRequest) => {
    try {
      setModalLoading(true);
      
      if (editingSection) {
        // Редактирование существующего раздела
        await apiService.updateSection(editingSection.id, data as UpdateSectionRequest);
        showNotification('Раздел успешно обновлен', 'success');
      } else {
        // Создание нового раздела
        await apiService.createSection(data as CreateSectionRequest);
        showNotification('Раздел успешно создан', 'success');
      }
      
      await loadSections();
      handleCloseModal();
    } catch (err) {
      console.error('Error saving section:', err);
      showNotification(
        editingSection ? 'Ошибка обновления раздела' : 'Ошибка создания раздела',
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

  const handleCloseSnackbar = () => {
    setSnackbar(prev => ({ ...prev, open: false }));
  };

  const handleDragEnd = async (event: DragEndEvent) => {
    const { active, over } = event;

    if (active.id !== over?.id) {
      const oldIndex = filteredSections.findIndex((item) => item.id === active.id);
      const newIndex = filteredSections.findIndex((item) => item.id === over?.id);

      const newSections = arrayMove(filteredSections, oldIndex, newIndex);
      
      // Update local state immediately for better UX
      setSections(newSections);

      try {
        // Update order_index for all moved sections
        const sectionIds = newSections.map(sec => sec.id);
        await apiService.reorderSections(sectionIds);
        showNotification('Порядок разделов обновлен', 'success');
      } catch (err) {
        console.error('Error reordering sections:', err);
        showNotification('Ошибка изменения порядка разделов', 'error');
        // Reload data to revert changes
        loadSections();
      }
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
          Управление разделами
        </Typography>
        <Button
          variant="contained"
          startIcon={<Add />}
          onClick={handleCreateSection}
        >
          Добавить раздел
        </Button>
      </Box>

      {/* Filters */}
      <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
        <Select
          size="small"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as any)}
          sx={{ minWidth: 200 }}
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
                {sections.length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Всего разделов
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
                {sections.filter(s => s.is_active).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Активных разделов
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Sections List */}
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
            Список разделов
          </Typography>
          
          {filteredSections.length > 0 ? (
            <DndContext
              sensors={sensors}
              collisionDetection={closestCenter}
              onDragEnd={handleDragEnd}
            >
              <SortableContext
                items={paginatedSections.map(sec => sec.id)}
                strategy={verticalListSortingStrategy}
              >
                <List>
                  {paginatedSections.map((section) => (
                    <SortableSectionItem
                      key={section.id}
                      section={section}
                      onEdit={handleEditSection}
                      onDelete={handleDelete}
                      onToggleActive={handleToggleActive}
                      isDarkMode={isDarkMode}
                    />
                  ))}
                </List>
              </SortableContext>
            </DndContext>
          ) : (
            <Box
              sx={{
                textAlign: 'center',
                py: 4,
              }}
            >
              <Typography variant="body1" color="text.secondary">
                Разделы не найдены
              </Typography>
              <Button
                variant="contained"
                startIcon={<Add />}
                sx={{ mt: 2 }}
                onClick={handleCreateSection}
              >
                Создать первый раздел
              </Button>
            </Box>
          )}
          
          {/* Пагинация */}
          {filteredSections.length > perPage && (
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

      {/* Модальное окно для создания/редактирования */}
      <SectionModal
        open={modalOpen}
        onClose={handleCloseModal}
        onSave={handleSaveSection}
        section={editingSection}
        loading={modalLoading}
      />

      {/* Диалог подтверждения удаления */}
      <Dialog
        open={confirmDeleteDialogOpen}
        onClose={handleCancelConfirmDelete}
      >
        <DialogTitle>Подтверждение удаления</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Вы уверены, что хотите удалить раздел "{sections.find(s => s.id === sectionToDelete)?.title}"?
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
            Удалить также связанные категории и контент?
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

export default SectionsPage;
