import React, { useState, useEffect } from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  IconButton,
  CircularProgress,
  Alert,
  Paper,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Chip,
  Button,
  Avatar,
  Divider,
  LinearProgress,
  Tooltip,
  Stack,
} from '@mui/material';
import {
  People,
  Folder,
  Article,
  Visibility,
  TrendingUp,
  Add,
  Dashboard as DashboardIcon,
  Category,
  WavingHand,
  Settings,
  Analytics,
  AdminPanelSettings,
  Security,
  Speed,
  CheckCircle,
  Warning,
  Error,
  Info,
  AccessTime,
  Storage,
  Memory,
  NetworkCheck,
  Schedule,
  Notifications,
  KeyboardArrowRight,
  Timeline,
  BarChart,
  PieChart,
} from '@mui/icons-material';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
  PieChart as RechartsPieChart,
  Pie,
  Cell,
} from 'recharts';
import { useTheme } from '../context/ThemeContext';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { Section } from '../types';

// Реальный формат API stats
interface ApiStatsResponse {
  users: number;
  sections: number;
  contents: number;
  active_users: number;
  total_views: number;
  popular_section: string;
}

const Dashboard: React.FC = () => {
  const { isDarkMode } = useTheme();
  const navigate = useNavigate();
  const [stats, setStats] = useState<ApiStatsResponse | null>(null);
  const [sections, setSections] = useState<Section[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());
  
  // Моковые данные для демонстрации графиков
  const mockUserGrowthData = [
    { name: 'Пн', users: 120, views: 450 },
    { name: 'Вт', users: 135, views: 520 },
    { name: 'Ср', users: 148, views: 480 },
    { name: 'Чт', users: 162, views: 600 },
    { name: 'Пт', users: 178, views: 680 },
    { name: 'Сб', users: 195, views: 720 },
    { name: 'Вс', users: 210, views: 650 },
  ];

  const mockDeviceData = [
    { name: 'Mobile', value: 65, color: '#0088FE' },
    { name: 'Desktop', value: 25, color: '#00C49F' },
    { name: 'Tablet', value: 10, color: '#FFBB28' },
  ];

  const mockSystemStats = {
    cpu: 45,
    memory: 62,
    disk: 78,
    network: 89,
  };

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [statsData, sectionsData] = await Promise.all([
        apiService.getStats(),
        apiService.getSections(),
      ]);
      
      setStats(statsData);
      setSections(sectionsData.sections.slice(0, 5)); // Показываем только первые 5 разделов
      setLastUpdate(new Date());
    } catch (err) {
      console.error('Error loading dashboard data:', err);
      setError('Ошибка загрузки данных');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    
    // Автообновление каждые 5 минут
    const interval = setInterval(loadData, 5 * 60 * 1000);
    return () => clearInterval(interval);
  }, []);

  const handleNavigate = (path: string) => {
    navigate(path);
  };

  const statCards = [
    {
      title: 'Всего пользователей',
      value: stats?.users || 0,
      icon: <People />,
      color: '#4caf50',
      change: `${stats?.active_users || 0} активных`,
      trend: '+12%',
      trendUp: true,
    },
    {
      title: 'Разделов контента',
      value: stats?.sections || 0,
      icon: <Folder />,
      color: '#2196f3',
      change: 'Разделов создано',
      trend: '+5%',
      trendUp: true,
    },
    {
      title: 'Всего контента',
      value: stats?.contents || 0,
      icon: <Article />,
      color: '#ff9800',
      change: 'Постов и медиа',
      trend: '+8%',
      trendUp: true,
    },
    {
      title: 'Просмотры',
      value: stats?.total_views || 0,
      icon: <Visibility />,
      color: '#9c27b0',
      change: 'Общее количество',
      trend: '+15%',
      trendUp: true,
    },
  ];

  const quickActions = [
    {
      title: 'Разделы',
      description: 'Управление разделами контента',
      icon: <Folder />,
      color: '#2196f3',
      path: '/sections',
    },
    {
      title: 'Контент',
      description: 'Создание и редактирование контента',
      icon: <Article />,
      color: '#ff9800',
      path: '/content',
    },
    {
      title: 'Категории',
      description: 'Организация контента по категориям',
      icon: <Category />,
      color: '#4caf50',
      path: '/categories',
    },
    {
      title: 'Приветствие',
      description: 'Настройка приветственных сообщений',
      icon: <WavingHand />,
      color: '#9c27b0',
      path: '/welcome',
    },
    {
      title: 'Пользователи',
      description: 'Управление пользователями системы',
      icon: <People />,
      color: '#607d8b',
      path: '/users',
    },
    {
      title: 'Аналитика',
      description: 'Статистика и отчеты',
      icon: <Analytics />,
      color: '#795548',
      path: '/analytics',
    },
  ];

  if (loading) {
    return (
      <Box
        display="flex"
        justifyContent="center"
        alignItems="center"
        minHeight="400px"
      >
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
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 600 }}>
            Панель управления
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Последнее обновление: {lastUpdate.toLocaleTimeString('ru-RU')}
          </Typography>
        </Box>
               <Box sx={{ display: 'flex', gap: 1 }}>
                 <Tooltip title="Автообновление каждые 5 минут">
                   <Chip
                     icon={<Schedule />}
                     label="Автообновление"
                     color="success"
                     size="small"
                   />
                 </Tooltip>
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
        {statCards.map((card, index) => (
          <Grid item xs={12} sm={6} md={3} key={index}>
            <Card
              sx={{
                height: '100%',
                background: isDarkMode
                  ? 'linear-gradient(135deg, #2c2c2c 0%, #3c3c3c 100%)'
                  : 'linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%)',
                border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                '&:hover': {
                  boxShadow: theme => theme.shadows[4],
                  transform: 'translateY(-2px)',
                  transition: 'all 0.2s ease-in-out',
                },
              }}
            >
              <CardContent>
                <Box
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    mb: 2,
                  }}
                >
                  <Box
                    sx={{
                      p: 1.5,
                      borderRadius: 2,
                      backgroundColor: `${card.color}20`,
                      color: card.color,
                    }}
                  >
                    {card.icon}
                  </Box>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                    <TrendingUp sx={{ fontSize: 16, color: card.trendUp ? '#4caf50' : '#f44336' }} />
                    <Typography
                      variant="caption"
                      sx={{
                        color: card.trendUp ? '#4caf50' : '#f44336',
                        fontWeight: 600,
                      }}
                    >
                      {card.trend}
                    </Typography>
                  </Box>
                </Box>
                <Typography
                  variant="h4"
                  component="div"
                  sx={{
                    fontWeight: 700,
                    mb: 1,
                    color: card.color,
                  }}
                >
                  {card.value.toLocaleString()}
                </Typography>
                <Typography
                  variant="body2"
                  sx={{
                    color: 'text.secondary',
                    fontWeight: 500,
                  }}
                >
                  {card.title}
                </Typography>
                <Typography
                  variant="caption"
                  sx={{
                    color: 'text.secondary',
                    fontSize: '0.75rem',
                  }}
                >
                  {card.change}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Quick Actions and Charts */}
      <Grid container spacing={3}>
        {/* Quick Actions */}
        <Grid item xs={12} md={8}>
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
                Быстрые действия
              </Typography>
              <Grid container spacing={2}>
                {quickActions.map((action, index) => (
                  <Grid item xs={12} sm={6} md={4} key={index}>
                    <Card
                      sx={{
                        cursor: 'pointer',
                        '&:hover': {
                          boxShadow: theme => theme.shadows[4],
                          transform: 'translateY(-2px)',
                          transition: 'all 0.2s ease-in-out',
                        },
                      }}
                      onClick={() => handleNavigate(action.path)}
                    >
                      <CardContent sx={{ p: 2 }}>
                        <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                          <Box
                            sx={{
                              p: 1,
                              borderRadius: 1,
                              backgroundColor: `${action.color}20`,
                              color: action.color,
                              mr: 2,
                            }}
                          >
                            {action.icon}
                          </Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                            {action.title}
                          </Typography>
                          <KeyboardArrowRight sx={{ ml: 'auto', color: 'text.secondary' }} />
                        </Box>
                        <Typography variant="caption" color="text.secondary">
                          {action.description}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>
            </CardContent>
          </Card>
        </Grid>

        {/* System Status */}
        <Grid item xs={12} md={4}>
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
                Статус системы
              </Typography>
              
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  <Speed sx={{ fontSize: 16, color: '#4caf50', mr: 1 }} />
                  <Typography variant="body2">CPU</Typography>
                  <Typography variant="body2" sx={{ ml: 'auto', fontWeight: 600 }}>
                    {mockSystemStats.cpu}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={mockSystemStats.cpu}
                  sx={{ height: 6, borderRadius: 3 }}
                />
              </Box>

              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  <Memory sx={{ fontSize: 16, color: '#ff9800', mr: 1 }} />
                  <Typography variant="body2">Память</Typography>
                  <Typography variant="body2" sx={{ ml: 'auto', fontWeight: 600 }}>
                    {mockSystemStats.memory}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={mockSystemStats.memory}
                  color="warning"
                  sx={{ height: 6, borderRadius: 3 }}
                />
              </Box>

              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  <Storage sx={{ fontSize: 16, color: '#f44336', mr: 1 }} />
                  <Typography variant="body2">Диск</Typography>
                  <Typography variant="body2" sx={{ ml: 'auto', fontWeight: 600 }}>
                    {mockSystemStats.disk}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={mockSystemStats.disk}
                  color="error"
                  sx={{ height: 6, borderRadius: 3 }}
                />
              </Box>

              <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  <NetworkCheck sx={{ fontSize: 16, color: '#2196f3', mr: 1 }} />
                  <Typography variant="body2">Сеть</Typography>
                  <Typography variant="body2" sx={{ ml: 'auto', fontWeight: 600 }}>
                    {mockSystemStats.network}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={mockSystemStats.network}
                  color="primary"
                  sx={{ height: 6, borderRadius: 3 }}
                />
              </Box>

              <Divider sx={{ my: 2 }} />
              
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <CheckCircle sx={{ color: '#4caf50', mr: 1 }} />
                <Typography variant="body2" color="success">
                  Система работает нормально
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Charts Section */}
      <Grid container spacing={3} sx={{ mt: 2 }}>
        {/* User Growth Chart */}
        <Grid item xs={12} md={8}>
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
                Рост пользователей (7 дней)
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={mockUserGrowthData}>
                  <CartesianGrid strokeDasharray="3 3" stroke={isDarkMode ? '#404040' : '#e0e0e0'} />
                  <XAxis dataKey="name" stroke={isDarkMode ? '#ffffff' : '#666666'} />
                  <YAxis stroke={isDarkMode ? '#ffffff' : '#666666'} />
                  <RechartsTooltip 
                    contentStyle={{ 
                      backgroundColor: isDarkMode ? '#2c2c2c' : '#ffffff',
                      border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                      color: isDarkMode ? '#ffffff' : '#333333'
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="users"
                    stackId="1"
                    stroke="#4caf50"
                    fill="#4caf50"
                    fillOpacity={0.6}
                  />
                  <Area
                    type="monotone"
                    dataKey="views"
                    stackId="2"
                    stroke="#2196f3"
                    fill="#2196f3"
                    fillOpacity={0.6}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Device Usage */}
        <Grid item xs={12} md={4}>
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
                Устройства пользователей
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <RechartsPieChart>
                  <Pie
                    data={mockDeviceData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, percent }: any) => `${name} ${((percent as number) * 100).toFixed(0)}%`}
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {mockDeviceData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip 
                    contentStyle={{ 
                      backgroundColor: isDarkMode ? '#2c2c2c' : '#ffffff',
                      border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                      color: isDarkMode ? '#ffffff' : '#333333'
                    }}
                  />
                </RechartsPieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;
