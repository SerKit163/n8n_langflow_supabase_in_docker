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
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Avatar,
  Tooltip,
  Snackbar,
  Paper,
  TableSortLabel,
} from '@mui/material';
import {
  Search,
  FilterList,
  Block,
  CheckCircle,
  AdminPanelSettings,
  Person,
  MoreVert,
  ExpandMore,
  ExpandLess,
  Favorite,
  Article,
  Delete,
  Edit,
  Telegram,
  Chat,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { User, Admin } from '../types';
import { pageSettings } from '../utils/localStorage';

interface UserTableData {
  id: number;
  username?: string;
  first_name: string;
  last_name?: string;
  telegram_id: number;
  is_premium: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_activity?: string;
  is_admin?: boolean; // Добавляем как опциональное поле
  is_editor?: boolean; // Добавляем как опциональное поле
  admin_role?: string; // Роль в таблице admins (admin, editor, super_admin)
}

const UsersPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [users, setUsers] = useState<UserTableData[]>([]);
  const [admins, setAdmins] = useState<Admin[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  // Состояние для поиска и фильтрации с сохранением в localStorage
  const defaultSettings = {
    searchTerm: '',
    statusFilter: 'all' as 'all' | 'active' | 'inactive',
    roleFilter: 'all' as 'all' | 'admin' | 'user',
    page: 0,
    rowsPerPage: 10,
    orderBy: 'created_at' as keyof UserTableData,
    order: 'desc' as 'asc' | 'desc',
  };
  
  const savedSettings = pageSettings.load('users', defaultSettings);
  
  const [searchTerm, setSearchTerm] = useState(savedSettings.searchTerm);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>(savedSettings.statusFilter);
  const [roleFilter, setRoleFilter] = useState<'all' | 'admin' | 'user'>(savedSettings.roleFilter);

  // Состояние для таблицы
  const [page, setPage] = useState(savedSettings.page);
  const [rowsPerPage, setRowsPerPage] = useState(savedSettings.rowsPerPage);
  const [orderBy, setOrderBy] = useState<keyof UserTableData>(savedSettings.orderBy);
  const [order, setOrder] = useState<'asc' | 'desc'>(savedSettings.order);
  
  // Сохранение настроек при изменении
  useEffect(() => {
    pageSettings.save('users', {
      searchTerm,
      statusFilter,
      roleFilter,
      page,
      rowsPerPage,
      orderBy,
      order,
    });
  }, [searchTerm, statusFilter, roleFilter, page, rowsPerPage, orderBy, order]);
  
  // Состояние для избранного
  const [expandedUsers, setExpandedUsers] = useState<Set<number>>(new Set());
  const [userFavorites, setUserFavorites] = useState<Record<number, any[]>>({});
  const [loadingFavorites, setLoadingFavorites] = useState<Set<number>>(new Set());

  const loadUsers = async () => {
    try {
      setLoading(true);
      setError(null);
      const [usersResponse, adminsResponse] = await Promise.all([
        apiService.getUsers(),
        apiService.getAdmins(),
      ]);

      const adminByTelegram = new Map<number, Admin>();
      (adminsResponse.admins || []).forEach((a) => adminByTelegram.set(a.telegram_id, a));
      setAdmins(adminsResponse.admins || []);

      // Преобразуем User[] в UserTableData[] и помечаем is_admin и is_editor
      const usersWithAdmin = (usersResponse.users || []).map(user => {
        const admin = adminByTelegram.get(user.telegram_id);
        const isEditor = admin && admin.role === 'editor';
        const isAdmin = admin && admin.role !== 'editor';
        return {
        ...user,
          is_admin: isAdmin,
          is_editor: isEditor,
          admin_role: admin?.role,
          username: user.username || user.first_name,
          admin_id: admin?.id,
        } as UserTableData & { admin_id?: number };
      });
      setUsers(usersWithAdmin);
    } catch (err) {
      console.error('Error loading users:', err);
      setError('Ошибка загрузки пользователей');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  // Фильтрация и сортировка пользователей
  const filteredUsers = users.filter(user => {
    const searchName = (user.username || user.first_name || '').toLowerCase();
    const matchesSearch = searchName.includes(searchTerm.toLowerCase()) ||
                         user.telegram_id.toString().includes(searchTerm);
    const matchesStatus = statusFilter === 'all' || 
                         (statusFilter === 'active' && user.is_active) ||
                         (statusFilter === 'inactive' && !user.is_active);
    const matchesRole = roleFilter === 'all' || 
                       (roleFilter === 'admin' && user.is_admin) ||
                       (roleFilter === 'user' && !user.is_admin && !user.is_editor);
    
    return matchesSearch && matchesStatus && matchesRole;
  });

  const sortedUsers = [...filteredUsers].sort((a, b) => {
    const aValue = a[orderBy];
    const bValue = b[orderBy];
    
    if (typeof aValue === 'string' && typeof bValue === 'string') {
      return order === 'asc' 
        ? aValue.localeCompare(bValue)
        : bValue.localeCompare(aValue);
    }
    
    if (typeof aValue === 'number' && typeof bValue === 'number') {
      return order === 'asc' ? aValue - bValue : bValue - aValue;
    }
    
    if (typeof aValue === 'boolean' && typeof bValue === 'boolean') {
      return order === 'asc' ? (aValue === bValue ? 0 : aValue ? 1 : -1) : (aValue === bValue ? 0 : aValue ? -1 : 1);
    }
    
    return 0;
  });

  const paginatedUsers = sortedUsers.slice(
    page * rowsPerPage,
    page * rowsPerPage + rowsPerPage
  );

  const handleDeleteUser = async (userId: number, userName: string) => {
    const confirmMessage = `Вы уверены, что хотите удалить пользователя "${userName}"?\n\nЭто действие нельзя отменить. Все данные пользователя (избранное, аналитика) будут удалены.`;
    
    if (!window.confirm(confirmMessage)) {
      return;
    }
    
    try {
      const response = await apiService.deleteUser(userId);
      if (response.success) {
        showNotification(`Пользователь "${userName}" успешно удален`, 'success');
        // Удаляем пользователя из списка
        setUsers(prev => prev.filter(u => u.id !== userId));
        // Обновляем статистику
        await loadUsers();
      } else {
        showNotification(response.message || 'Ошибка при удалении пользователя', 'error');
      }
    } catch (err: any) {
      console.error('Error deleting user:', err);
      const errorMessage = err.response?.data?.detail || err.message || 'Ошибка при удалении пользователя';
      showNotification(errorMessage, 'error');
    }
  };

  const handleToggleActive = async (userId: number, currentStatus: boolean) => {
    try {
      const newStatus = !currentStatus;
      await apiService.updateUserStatus(userId, newStatus);
      showNotification(
        newStatus ? 'Пользователь активирован' : 'Пользователь заблокирован',
        'success'
      );
      await loadUsers(); // Перезагружаем список пользователей
    } catch (err) {
      console.error('Error toggling user status:', err);
      showNotification('Ошибка изменения статуса пользователя', 'error');
    }
  };

  const handleToggleAdmin = async (user: UserTableData & { admin_id?: number }) => {
    try {
      if (user.is_admin && user.admin_id) {
        // Удаляем из админов
        await apiService.deleteAdmin(user.admin_id);
        showNotification('Права администратора сняты', 'success');
      } else {
        // Добавляем в админы
        await apiService.createAdmin(user.telegram_id, 'admin');
        showNotification('Права администратора выданы', 'success');
      }
      await loadUsers();
    } catch (err) {
      console.error('Error toggling admin role:', err);
      showNotification('Ошибка изменения роли пользователя', 'error');
    }
  };

  const handleToggleEditor = async (user: UserTableData & { admin_id?: number }) => {
    try {
      if (user.is_editor && user.admin_id) {
        // Удаляем из редакторов (удаляем из таблицы admins)
        await apiService.deleteAdmin(user.admin_id);
        showNotification('Права редактора сняты', 'success');
      } else {
        // Добавляем как редактора
        await apiService.createAdmin(user.telegram_id, 'editor');
        showNotification('Права редактора выданы', 'success');
      }
      await loadUsers();
    } catch (err) {
      console.error('Error toggling editor role:', err);
      showNotification('Ошибка изменения роли редактора', 'error');
    }
  };

  const handleOpenTelegramChat = (user: UserTableData) => {
    try {
      let telegramUrl = '';
      
      // Если есть username, используем его
      if (user.username) {
        // Убираем @ если есть
        const username = user.username.replace('@', '');
        telegramUrl = `https://t.me/${username}`;
      } else {
        // Если нет username, используем tg:// протокол для десктопного приложения
        telegramUrl = `tg://user?id=${user.telegram_id}`;
      }
      
      // Открываем ссылку в новой вкладке
      window.open(telegramUrl, '_blank');
    } catch (err) {
      console.error('Error opening Telegram chat:', err);
      showNotification('Ошибка открытия чата в Telegram', 'error');
    }
  };

  const handleRequestSort = (property: keyof UserTableData) => {
    const isAsc = orderBy === property && order === 'asc';
    setOrder(isAsc ? 'desc' : 'asc');
    setOrderBy(property);
  };

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  // Функции для работы с избранным
  const toggleUserFavorites = async (userId: number) => {
    const isExpanded = expandedUsers.has(userId);
    
    if (isExpanded) {
      // Сворачиваем
      setExpandedUsers(prev => {
        const newSet = new Set(prev);
        newSet.delete(userId);
        return newSet;
      });
    } else {
      // Разворачиваем и загружаем избранное
      setExpandedUsers(prev => new Set(prev).add(userId));
      
      // Если избранное еще не загружено, загружаем
      if (!userFavorites[userId]) {
        setLoadingFavorites(prev => new Set(prev).add(userId));
        try {
          const response = await apiService.getUserFavorites(userId);
          setUserFavorites(prev => ({
            ...prev,
            [userId]: response.favorites || []
          }));
        } catch (err) {
          console.error('Error loading user favorites:', err);
          showNotification('Ошибка загрузки избранного', 'error');
        } finally {
          setLoadingFavorites(prev => {
            const newSet = new Set(prev);
            newSet.delete(userId);
            return newSet;
          });
        }
      }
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

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('ru-RU', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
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
          Управление пользователями
        </Typography>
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
                {users.length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Всего пользователей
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
                {users.filter(u => u.is_active).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Активных пользователей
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
                {users.filter(u => u.is_admin).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Администраторов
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
                {users.filter(u => !u.is_active).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Заблокированных
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Filters */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="Поиск по имени или Telegram ID"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                InputProps={{
                  startAdornment: <Search sx={{ mr: 1, color: 'text.secondary' }} />,
                }}
                size="small"
              />
            </Grid>
            <Grid item xs={12} sm={3}>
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
                  <MenuItem value="inactive">Заблокированные</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={3}>
              <FormControl fullWidth size="small">
                <InputLabel>Роль</InputLabel>
                <Select
                  value={roleFilter}
                  onChange={(e) => setRoleFilter(e.target.value as 'all' | 'admin' | 'user')}
                  label="Роль"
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
                  <MenuItem value="admin">Администраторы</MenuItem>
                  <MenuItem value="user">Пользователи</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={2}>
              <Button
                variant="outlined"
                startIcon={<FilterList />}
                onClick={() => {
                  setSearchTerm('');
                  setStatusFilter('all');
                  setRoleFilter('all');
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

      {/* Users Table */}
      <Card
        sx={{
          background: isDarkMode
            ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
            : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        }}
      >
        <TableContainer component={Paper} sx={{ backgroundColor: 'transparent' }}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>
                  <TableSortLabel
                    active={orderBy === 'username'}
                    direction={orderBy === 'username' ? order : 'asc'}
                    onClick={() => handleRequestSort('username')}
                  >
                    Пользователь
                  </TableSortLabel>
                </TableCell>
                <TableCell>
                  <TableSortLabel
                    active={orderBy === 'telegram_id'}
                    direction={orderBy === 'telegram_id' ? order : 'asc'}
                    onClick={() => handleRequestSort('telegram_id')}
                  >
                    Telegram ID
                  </TableSortLabel>
                </TableCell>
                <TableCell>Роль</TableCell>
                <TableCell>Статус</TableCell>
                <TableCell>
                  <TableSortLabel
                    active={orderBy === 'created_at'}
                    direction={orderBy === 'created_at' ? order : 'asc'}
                    onClick={() => handleRequestSort('created_at')}
                  >
                    Дата регистрации
                  </TableSortLabel>
                </TableCell>
                <TableCell align="center">Действия</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {paginatedUsers.map((user) => {
                const isExpanded = expandedUsers.has(user.id);
                const favorites = userFavorites[user.id] || [];
                const isLoadingFavorites = loadingFavorites.has(user.id);
                
                return (
                  <React.Fragment key={user.id}>
                    <TableRow hover>
                  <TableCell>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                      <Avatar sx={{ width: 32, height: 32 }}>
                        <Person />
                      </Avatar>
                      <Box>
                        <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                          {user.username || user.first_name || 'Без имени'}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          ID: {user.id} • {user.is_premium ? 'Premium' : 'Обычный'}
                        </Typography>
                      </Box>
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
                      {user.telegram_id}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    {user.is_admin ? (
                      <Chip
                        icon={<AdminPanelSettings />}
                        label="Администратор"
                        color="warning"
                        size="small"
                      />
                    ) : user.is_editor ? (
                      <Chip
                        icon={<Edit />}
                        label="Редактор"
                        color="secondary"
                        size="small"
                      />
                    ) : (
                      <Chip
                        icon={<Person />}
                        label="Пользователь"
                        color="default"
                        size="small"
                      />
                    )}
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={user.is_active ? 'Активен' : 'Заблокирован'}
                      color={user.is_active ? 'success' : 'error'}
                      size="small"
                    />
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">
                      {formatDate(user.created_at)}
                    </Typography>
                  </TableCell>
                  <TableCell align="center">
                    <Box sx={{ display: 'flex', gap: 1, justifyContent: 'center' }}>
                          <Tooltip title={isExpanded ? 'Свернуть избранное' : 'Развернуть избранное'}>
                            <IconButton
                              size="small"
                              onClick={() => toggleUserFavorites(user.id)}
                              color="primary"
                            >
                              {isExpanded ? <ExpandLess /> : <ExpandMore />}
                            </IconButton>
                          </Tooltip>
                      <Tooltip title={user.username ? `Открыть чат с @${user.username}` : 'Открыть чат в Telegram (требуется desktop-приложение)'}>
                        <IconButton
                          size="small"
                          onClick={() => handleOpenTelegramChat(user)}
                          color="info"
                          sx={{ 
                            '&:hover': { 
                              backgroundColor: 'rgba(33, 150, 243, 0.1)',
                            } 
                          }}
                        >
                          <Telegram />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title={user.is_active ? 'Заблокировать' : 'Разблокировать'}>
                        <IconButton
                          size="small"
                          onClick={() => handleToggleActive(user.id, user.is_active)}
                          color={user.is_active ? 'error' : 'success'}
                        >
                          {user.is_active ? <Block /> : <CheckCircle />}
                        </IconButton>
                      </Tooltip>
                      {!user.is_editor && (
                        <Tooltip title={user.is_admin ? 'Убрать права админа' : 'Сделать администратором'}>
                          <IconButton
                            size="small"
                            onClick={() => handleToggleAdmin(user as any)}
                            color={user.is_admin ? 'warning' : 'primary'}
                          >
                            <AdminPanelSettings />
                          </IconButton>
                        </Tooltip>
                      )}
                      {!user.is_admin && (
                        <Tooltip title={user.is_editor ? 'Убрать права редактора' : 'Сделать редактором'}>
                          <IconButton
                            size="small"
                            onClick={() => handleToggleEditor(user as any)}
                            color={user.is_editor ? 'secondary' : 'primary'}
                          >
                            <Edit />
                          </IconButton>
                        </Tooltip>
                      )}
                      {!user.is_admin && !user.is_editor && (
                        <Tooltip title="Удалить пользователя">
                          <IconButton
                            size="small"
                            onClick={() => handleDeleteUser(user.id, user.username || user.first_name || `Пользователь ${user.id}`)}
                            color="error"
                          >
                            <Delete />
                          </IconButton>
                        </Tooltip>
                      )}
                    </Box>
                  </TableCell>
                </TableRow>
                    
                    {/* Строка с избранным */}
                    {isExpanded && (
                      <TableRow>
                        <TableCell colSpan={6} sx={{ py: 2, backgroundColor: isDarkMode ? '#2a2a2a' : '#f5f5f5' }}>
                          {isLoadingFavorites ? (
                            <Box sx={{ display: 'flex', justifyContent: 'center', py: 2 }}>
                              <CircularProgress size={24} />
                            </Box>
                          ) : favorites.length > 0 ? (
                            <Box>
                              <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 600, display: 'flex', alignItems: 'center', gap: 1 }}>
                                <Favorite color="error" fontSize="small" />
                                Избранных постов: {favorites.length}
                              </Typography>
                              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                                {favorites.map((favorite) => (
                                  <Card
                                    key={favorite.id}
                                    sx={{
                                      p: 1.5,
                                      backgroundColor: isDarkMode ? '#1e1e1e' : '#ffffff',
                                      border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                                    }}
                                  >
                                    <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 2 }}>
                                      <Article color="primary" sx={{ mt: 0.5 }} />
                                      <Box sx={{ flex: 1 }}>
                                        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 0.5 }}>
                                          {favorite.content_title || 'Без названия'}
                                        </Typography>
                                        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                                          Раздел: {favorite.section_title || '—'} • {favorite.category_title ? `Категория: ${favorite.category_title}` : 'Без категории'}
                                        </Typography>
                                        {favorite.content_text && (
                                          <Typography variant="body2" color="text.secondary" sx={{ 
                                            overflow: 'hidden',
                                            textOverflow: 'ellipsis',
                                            display: '-webkit-box',
                                            WebkitLineClamp: 2,
                                            WebkitBoxOrient: 'vertical',
                                          }}>
                                            {favorite.content_text.substring(0, 100)}...
                                          </Typography>
                                        )}
                                        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                                          Добавлено: {favorite.created_at ? new Date(favorite.created_at).toLocaleDateString('ru-RU') : '—'}
                                        </Typography>
                                      </Box>
                                    </Box>
                                  </Card>
                                ))}
                              </Box>
                            </Box>
                          ) : (
                            <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 2 }}>
                              У пользователя нет избранных постов
                            </Typography>
                          )}
                        </TableCell>
                      </TableRow>
                    )}
                  </React.Fragment>
                );
              })}
            </TableBody>
          </Table>
        </TableContainer>
        
        <TablePagination
          rowsPerPageOptions={[5, 10, 25, 50]}
          component="div"
          count={filteredUsers.length}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={handleChangePage}
          onRowsPerPageChange={handleChangeRowsPerPage}
          labelRowsPerPage="Строк на странице:"
          labelDisplayedRows={({ from, to, count }) => 
            `${from}-${to} из ${count !== -1 ? count : `более ${to}`}`
          }
          SelectProps={{
            MenuProps: {
              anchorOrigin: {
                vertical: 'top',
                horizontal: 'left',
              },
              transformOrigin: {
                vertical: 'bottom',
                horizontal: 'left',
              },
            },
          }}
        />
      </Card>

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

export default UsersPage;
