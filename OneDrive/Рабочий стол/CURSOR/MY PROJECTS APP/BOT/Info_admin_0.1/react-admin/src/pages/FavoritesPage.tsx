import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  CircularProgress,
  Alert,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Avatar,
  Chip,
  Button,
  IconButton,
  Tooltip,
  Collapse,
  FormControlLabel,
  Checkbox,
} from '@mui/material';
import {
  Favorite,
  Person,
  Article,
  ExpandMore,
  ExpandLess,
  Refresh,
  Telegram,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { User } from '../types';

interface FavoriteItem {
  id: number;
  user_id: number; // Это telegram_id!
  content_id: number;
  created_at: string;
  content: {
    id: number;
    title?: string;
    text?: string;
    is_active: boolean;
    [key: string]: any;
  };
}

interface UserFavoritesData {
  user: {
    id: number;
    telegram_id: number;
    username?: string;
    first_name?: string;
    last_name?: string;
    [key: string]: any;
  };
  favorites: FavoriteItem[];
}

const FavoritesPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [usersWithFavorites, setUsersWithFavorites] = useState<UserFavoritesData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedUsers, setExpandedUsers] = useState<Set<number>>(new Set());
  const [showInactive, setShowInactive] = useState(false);
  const [compactView, setCompactView] = useState(false);

  // Функция обработки данных избранного (как в JS версии)
  const processFavoritesData = (
    favoritesData: any[],
    usersData: any[],
    contentsData: any[],
    showInactiveFlag: boolean
  ): UserFavoritesData[] => {
    console.log('🔄 Processing favorites data...', {
      favorites: favoritesData.length,
      users: usersData.length,
      contents: contentsData.length,
      showInactive: showInactiveFlag,
    });

    // Создаем мапы для быстрого поиска
    // ⚠️ ВАЖНО: В favorites.user_id хранится telegram_id, а не id пользователя!
    const usersMap = new Map(usersData.map((user) => [user.telegram_id, user]));
    const contentsMap = new Map(contentsData.map((content) => [content.id, content]));

    console.log('🗺️ Maps created:', {
      usersMap: usersMap.size,
      contentsMap: contentsMap.size,
    });

    // Группируем избранное по пользователям
    const userFavorites = new Map<number, UserFavoritesData>();

    favoritesData.forEach((favorite) => {
      const userId = favorite.user_id; // Это telegram_id!
      const contentId = favorite.content_id;

      console.log(`🔍 Processing favorite: user_id=${userId}, content_id=${contentId}`);

      if (!userFavorites.has(userId)) {
        const user = usersMap.get(userId);
        console.log(`👤 User found:`, user ? `${user.first_name} ${user.last_name || ''}` : 'NOT FOUND');
        if (user) {
          userFavorites.set(userId, {
            user: user,
            favorites: [],
          });
        }
      }

      const content = contentsMap.get(contentId);
      console.log(`📄 Content found:`, content ? content.title : 'NOT FOUND');

      if (content && (showInactiveFlag || content.is_active)) {
        const userData = userFavorites.get(userId);
        if (userData) {
          userData.favorites.push({
            ...favorite,
            content: content,
          });
          console.log(`✅ Added to favorites for user ${userId}`);
        }
      } else {
        console.log(`❌ Skipped content ${contentId} (inactive or not found)`);
      }
    });

    // Фильтруем только пользователей с избранным
    const usersWithFavs = Array.from(userFavorites.values()).filter(
      (userData) => userData.user && userData.favorites.length > 0
    );

    console.log('📊 Final result:', {
      usersWithFavorites: usersWithFavs.length,
      totalFavorites: favoritesData.length,
    });

    return usersWithFavs;
  };

  const loadFavorites = async () => {
    try {
      setLoading(true);
      setError(null);

      console.log('🔄 loadFavorites called');
      console.log('📊 Settings:', { showInactive, compactView });

      // Загружаем данные из таблиц (как в JS версии)
      console.log('📡 Fetching data from API...');
      const [favoritesResponse, usersResponse, contentsResponse] = await Promise.all([
        apiService.getTableData('favorites', 1000, 0),
        apiService.getTableData('users', 1000, 0),
        apiService.getTableData('contents', 1000, 0),
      ]);

      console.log('📡 API Responses:', {
        favorites: favoritesResponse.success,
        users: usersResponse.success,
        contents: contentsResponse.success,
      });

      if (!favoritesResponse.success || !usersResponse.success || !contentsResponse.success) {
        throw new Error('Ошибка загрузки данных');
      }

      const favoritesData = favoritesResponse.rows || [];
      const usersData = usersResponse.rows || [];
      const contentsData = contentsResponse.rows || [];

      console.log('📊 Raw data:', {
        favorites: favoritesData.length,
        users: usersData.length,
        contents: contentsData.length,
      });

      // Обрабатываем данные
      const processedData = processFavoritesData(favoritesData, usersData, contentsData, showInactive);

      console.log('📊 Processed data:', {
        usersWithFavorites: processedData.length,
      });

      if (processedData.length === 0) {
        console.log('⚠️ No users with favorites found');
        setUsersWithFavorites([]);
        return;
      }

      // Сортируем по количеству избранного (сначала с большим количеством)
      processedData.sort((a, b) => b.favorites.length - a.favorites.length);

      setUsersWithFavorites(processedData);
      console.log('✅ Favorites loaded successfully');
    } catch (err: any) {
      console.error('❌ Ошибка загрузки избранного:', err);
      setError(`Ошибка загрузки избранного: ${err?.message || 'Неизвестная ошибка'}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFavorites();
  }, [showInactive]);

  const toggleUserFavorites = (userId: number) => {
    const isExpanded = expandedUsers.has(userId);
    
    if (isExpanded) {
      // Сворачиваем
      setExpandedUsers(prev => {
        const newSet = new Set(prev);
        newSet.delete(userId);
        return newSet;
      });
    } else {
      // Разворачиваем
      setExpandedUsers(prev => new Set(prev).add(userId));
    }
  };

  const handleOpenTelegramChat = (user: { telegram_id: number; username?: string }) => {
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
      alert('Ошибка открытия чата в Telegram');
    }
  };

  // Подсчет статистики
  const allFavorites = usersWithFavorites.flatMap((userData) => userData.favorites);
  const totalFavorites = allFavorites.length;
  const uniqueUsers = usersWithFavorites.length;
  const uniqueContent = new Set(allFavorites.map((fav) => fav.content_id)).size;
  
  const today = new Date().toDateString();
  const todayFavorites = allFavorites.filter(
    (fav) => fav.created_at && new Date(fav.created_at).toDateString() === today
  ).length;

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3, flexWrap: 'wrap', gap: 2 }}>
        <Typography variant="h4" sx={{ fontWeight: 600 }}>
          Избранное пользователей
        </Typography>
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center', flexWrap: 'wrap' }}>
          <FormControlLabel
            control={
              <Checkbox
                checked={showInactive}
                onChange={(e) => setShowInactive(e.target.checked)}
                color="primary"
              />
            }
            label="Показать неактивные посты"
          />
          <FormControlLabel
            control={
              <Checkbox
                checked={compactView}
                onChange={(e) => setCompactView(e.target.checked)}
                color="primary"
              />
            }
            label="Сжатый просмотр"
          />
          <Button
            variant="outlined"
            startIcon={<Refresh />}
            onClick={loadFavorites}
            disabled={loading}
            sx={{ minWidth: 150 }}
          >
            Обновить
          </Button>
        </Box>
      </Box>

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
                    Всего избранного
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#f44336' }}>
                    {totalFavorites}
                  </Typography>
                </Box>
                <Favorite color="error" sx={{ fontSize: 40 }} />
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
                    Уникальных пользователей
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#2196f3' }}>
                    {uniqueUsers}
                  </Typography>
                </Box>
                <Person color="primary" sx={{ fontSize: 40 }} />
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
                    Уникального контента
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#4caf50' }}>
                    {uniqueContent}
                  </Typography>
                </Box>
                <Article color="success" sx={{ fontSize: 40 }} />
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
                    За сегодня
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#ff9800' }}>
                    {todayFavorites}
                  </Typography>
                </Box>
                <Favorite color="warning" sx={{ fontSize: 40 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Favorites List */}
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
            Пользователи с избранным ({usersWithFavorites.length})
          </Typography>
          
          {usersWithFavorites.length === 0 ? (
            <Box textAlign="center" py={4}>
              <Favorite sx={{ fontSize: 64, color: 'text.secondary', mb: 2, opacity: 0.3 }} />
              <Typography variant="h6" color="textSecondary" sx={{ mb: 1 }}>
                Пользователи с избранным не найдены
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Пока ни один пользователь не добавил контент в избранное
              </Typography>
            </Box>
          ) : (
            <List>
              {usersWithFavorites.map((userData) => {
                const user = userData.user;
                const favorites = userData.favorites;
                const isExpanded = expandedUsers.has(user.id);
                const userDisplayName = user.first_name
                  ? `${user.first_name} ${user.last_name || ''}`.trim() + (user.username ? ` (${user.username})` : '')
                  : user.username || `User ${user.telegram_id}`;
                
                return (
                  <React.Fragment key={user.id}>
                    <ListItem
                      sx={{
                        border: `2px solid ${isExpanded 
                          ? (isDarkMode ? '#2196f3' : '#1976d2')
                          : (isDarkMode ? '#404040' : '#e0e0e0')}`,
                        borderRadius: 2,
                        mb: 2,
                        backgroundColor: isExpanded 
                          ? (isDarkMode ? 'rgba(33, 150, 243, 0.1)' : 'rgba(33, 150, 243, 0.05)')
                          : (isDarkMode ? '#1a1a1a' : '#ffffff'),
                        cursor: 'pointer',
                        transition: 'all 0.3s ease',
                        boxShadow: isExpanded 
                          ? (isDarkMode ? '0 4px 12px rgba(33, 150, 243, 0.3)' : '0 4px 12px rgba(33, 150, 243, 0.2)')
                          : 'none',
                        '&:hover': {
                          backgroundColor: isExpanded 
                            ? (isDarkMode ? 'rgba(33, 150, 243, 0.15)' : 'rgba(33, 150, 243, 0.08)')
                            : (isDarkMode ? '#2a2a2a' : '#f5f5f5'),
                          borderColor: isDarkMode ? '#2196f3' : '#1976d2',
                          transform: 'translateY(-2px)',
                          boxShadow: isDarkMode 
                            ? '0 4px 12px rgba(33, 150, 243, 0.3)' 
                            : '0 4px 12px rgba(0, 0, 0, 0.1)',
                        },
                      }}
                      onClick={() => toggleUserFavorites(user.id)}
                    >
                      <ListItemAvatar>
                        <Avatar sx={{ bgcolor: '#2196f3', width: 48, height: 48 }}>
                          {user.first_name ? user.first_name.charAt(0).toUpperCase() : <Person />}
                        </Avatar>
                      </ListItemAvatar>
                      <ListItemText
                        primary={
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                              {userDisplayName}
                            </Typography>
                            <Chip
                              label={`${favorites.length} ${favorites.length === 1 ? 'избранное' : favorites.length < 5 ? 'избранных' : 'избранных'}`}
                              color="error"
                              size="small"
                              icon={<Favorite sx={{ fontSize: 16 }} />}
                              sx={{ ml: 'auto' }}
                            />
                          </Box>
                        }
                        secondary={
                          <Box sx={{ mt: 0.5 }}>
                            <Typography variant="body2" color="text.secondary">
                              ID: <strong>{user.id}</strong> • Telegram ID: <strong>{user.telegram_id}</strong>
                            </Typography>
                          </Box>
                        }
                      />
                      <Tooltip title={user.username ? `Открыть чат с @${user.username}` : 'Открыть чат в Telegram (требуется desktop-приложение)'}>
                        <IconButton
                          size="small"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleOpenTelegramChat(user);
                          }}
                          color="info"
                          sx={{ 
                            ml: 1,
                            '&:hover': {
                              backgroundColor: isDarkMode ? 'rgba(33, 150, 243, 0.3)' : 'rgba(33, 150, 243, 0.2)',
                            },
                            transition: 'all 0.2s',
                          }}
                        >
                          <Telegram />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title={isExpanded ? 'Свернуть избранное' : 'Развернуть избранное'}>
                        <IconButton
                          size="small"
                          onClick={(e) => {
                            e.stopPropagation();
                            toggleUserFavorites(user.id);
                          }}
                          color="primary"
                          sx={{ 
                            ml: 1,
                            backgroundColor: isExpanded 
                              ? (isDarkMode ? 'rgba(33, 150, 243, 0.2)' : 'rgba(33, 150, 243, 0.1)')
                              : 'transparent',
                            '&:hover': {
                              backgroundColor: isDarkMode ? 'rgba(33, 150, 243, 0.3)' : 'rgba(33, 150, 243, 0.2)',
                            },
                            transition: 'all 0.2s',
                          }}
                        >
                          {isExpanded ? <ExpandLess /> : <ExpandMore />}
                        </IconButton>
                      </Tooltip>
                    </ListItem>
                    
                    {/* Раскрывающийся список избранного */}
                    <Collapse in={isExpanded} timeout="auto" unmountOnExit>
                      <Box sx={{ 
                        pl: { xs: 2, sm: 4 }, 
                        pr: 2, 
                        pb: 2, 
                        pt: 2,
                        mt: 1,
                        borderLeft: `3px solid ${isDarkMode ? '#2196f3' : '#1976d2'}`,
                        backgroundColor: isDarkMode ? 'rgba(33, 150, 243, 0.05)' : 'rgba(33, 150, 243, 0.02)',
                        borderRadius: '0 0 8px 8px',
                      }}>
                        {favorites.length > 0 ? (
                          <Box>
                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
                              <Favorite sx={{ color: '#f44336', fontSize: 20 }} />
                              <Typography variant="h6" sx={{ fontWeight: 600, flex: 1 }}>
                                Все избранные посты пользователя
                              </Typography>
                              <Chip
                                label={`${favorites.length} ${favorites.length === 1 ? 'пост' : favorites.length < 5 ? 'поста' : 'постов'}`}
                                color="error"
                                size="small"
                                sx={{ fontWeight: 600 }}
                              />
                            </Box>
                            <List sx={{ pl: 0 }}>
                              {favorites.map((favorite, index) => (
                                <ListItem
                                  key={favorite.id || index}
                                  sx={{
                                    border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                                    borderRadius: 2,
                                    mb: 2,
                                    backgroundColor: isDarkMode ? '#2a2a2a' : '#f8f9fa',
                                    boxShadow: isDarkMode ? '0 2px 4px rgba(0, 0, 0, 0.3)' : '0 2px 4px rgba(0, 0, 0, 0.1)',
                                    '&:hover': {
                                      backgroundColor: isDarkMode ? '#333333' : '#e9ecef',
                                      transform: 'translateX(4px)',
                                      boxShadow: isDarkMode ? '0 4px 8px rgba(0, 0, 0, 0.4)' : '0 4px 8px rgba(0, 0, 0, 0.15)',
                                    },
                                    transition: 'all 0.2s ease',
                                  }}
                                >
                                  <ListItemAvatar>
                                    <Avatar sx={{ bgcolor: '#f44336', width: 40, height: 40 }}>
                                      <Article sx={{ fontSize: 20 }} />
                                    </Avatar>
                                  </ListItemAvatar>
                                  <ListItemText
                                    primary={
                                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                                        <Typography variant="subtitle2" sx={{ fontWeight: 600, flex: 1 }}>
                                          {favorite.content?.title || 'Без названия'}
                                        </Typography>
                                        <Chip
                                          label={`ID: ${favorite.content_id}`}
                                          size="small"
                                          variant="outlined"
                                          sx={{ fontSize: '0.7rem' }}
                                        />
                                        <Chip
                                          label={favorite.content?.is_active ? 'Активный' : 'Неактивный'}
                                          size="small"
                                          color={favorite.content?.is_active ? 'success' : 'default'}
                                          sx={{ fontSize: '0.7rem' }}
                                        />
                                      </Box>
                                    }
                                    secondary={
                                      <Box sx={{ mt: 1 }}>
                                        {favorite.content?.text && (
                                          <Typography 
                                            variant="body2" 
                                            color="text.secondary" 
                                            sx={{ 
                                              overflow: 'hidden',
                                              textOverflow: 'ellipsis',
                                              display: '-webkit-box',
                                              WebkitLineClamp: 3,
                                              WebkitBoxOrient: 'vertical',
                                              mb: 0.5,
                                              lineHeight: 1.5,
                                            }}
                                          >
                                            {favorite.content.text.length > 150 
                                              ? favorite.content.text.substring(0, 150) + '...'
                                              : favorite.content.text}
                                          </Typography>
                                        )}
                                        <Typography variant="caption" color="text.secondary">
                                          Добавлено в избранное: {favorite.created_at 
                                            ? new Date(favorite.created_at).toLocaleString('ru-RU', {
                                                year: 'numeric',
                                                month: 'long',
                                                day: 'numeric',
                                                hour: '2-digit',
                                                minute: '2-digit'
                                              })
                                            : '—'}
                                        </Typography>
                                      </Box>
                                    }
                                  />
                                </ListItem>
                              ))}
                            </List>
                          </Box>
                        ) : (
                          <Box sx={{ textAlign: 'center', py: 3 }}>
                            <Favorite sx={{ fontSize: 48, color: 'text.secondary', mb: 1, opacity: 0.5 }} />
                            <Typography variant="body2" color="text.secondary">
                              У пользователя нет избранных постов
                            </Typography>
                          </Box>
                        )}
                      </Box>
                    </Collapse>
                  </React.Fragment>
                );
              })}
            </List>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default FavoritesPage;

