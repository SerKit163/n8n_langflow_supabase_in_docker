import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  CircularProgress,
  Alert,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Button,
  Chip,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Snackbar,
} from '@mui/material';
import {
  TrendingUp,
  People,
  Visibility,
  Article,
  Download,
} from '@mui/icons-material';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { AnalyticsOverview, UserAnalytics, ContentAnalytics } from '../types';

const AnalyticsPage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const [analyticsOverview, setAnalyticsOverview] = useState<AnalyticsOverview | null>(null);
  const [userAnalytics, setUserAnalytics] = useState<UserAnalytics | null>(null);
  const [contentAnalytics, setContentAnalytics] = useState<ContentAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Состояние для фильтров
  const [timeRange, setTimeRange] = useState<'7d' | '30d' | '90d' | '1y'>('30d');
  
  // Состояние для уведомлений
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success' as 'success' | 'error' | 'info' | 'warning',
  });

  const loadAnalyticsData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Загружаем все данные аналитики параллельно
      const [overview, users, content] = await Promise.all([
        apiService.getAnalyticsOverview(),
        apiService.getUserAnalytics(),
        apiService.getContentAnalytics(),
      ]);
      
      setAnalyticsOverview(overview);
      setUserAnalytics(users);
      setContentAnalytics(content);
    } catch (err) {
      console.error('Error loading analytics data:', err);
      setError('Ошибка загрузки данных аналитики');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalyticsData();
  }, [timeRange]);

  const handleExportData = () => {
    // TODO: Implement data export functionality
    showNotification('Функция экспорта данных в разработке', 'info');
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
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 3,
        }}
      >
        <Typography variant="h4" component="h1" sx={{ fontWeight: 600 }}>
          Аналитика
        </Typography>
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <InputLabel>Период</InputLabel>
            <Select
              value={timeRange}
              onChange={(e) => setTimeRange(e.target.value as '7d' | '30d' | '90d' | '1y')}
              label="Период"
              MenuProps={{ 
                disableScrollLock: true,
                PaperProps: {
                  style: {
                    maxHeight: 400,
                  },
                },
              }}
            >
              <MenuItem value="7d">7 дней</MenuItem>
              <MenuItem value="30d">30 дней</MenuItem>
              <MenuItem value="90d">90 дней</MenuItem>
              <MenuItem value="1y">1 год</MenuItem>
            </Select>
          </FormControl>
          <Button
            variant="outlined"
            startIcon={<Download />}
            onClick={handleExportData}
            size="small"
          >
            Экспорт
          </Button>
        </Box>
      </Box>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Key Metrics Cards */}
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
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <Box>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#2196f3' }}>
                    {analyticsOverview?.total_users ?? 0}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Всего пользователей
                  </Typography>
                </Box>
                <TrendingUp sx={{ color: '#4caf50', fontSize: 32 }} />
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
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <Box>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#4caf50' }}>
                    {userAnalytics?.active_users_today ?? 0}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Активных сегодня
                  </Typography>
                </Box>
                <People sx={{ color: '#4caf50', fontSize: 32 }} />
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
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <Box>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#ff9800' }}>
                    {analyticsOverview?.total_content ?? 0}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Всего контента
                  </Typography>
                </Box>
                <Article sx={{ color: '#ff9800', fontSize: 32 }} />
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
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <Box>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#607d8b' }}>
                    {analyticsOverview?.staff_total ?? 0}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Сотрудников (активных: {analyticsOverview?.staff_active ?? 0})
                  </Typography>
                </Box>
                <People sx={{ color: '#607d8b', fontSize: 32 }} />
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
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <Box>
                  <Typography variant="h4" sx={{ fontWeight: 700, color: '#9c27b0' }}>
                    {analyticsOverview?.total_views ?? 0}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Просмотров
                  </Typography>
                </Box>
                <Visibility sx={{ color: '#9c27b0', fontSize: 32 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Charts Grid */}
      <Grid container spacing={3}>
        {/* Popular Content Chart */}
        <Grid item xs={12} lg={6}>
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
                Популярный контент
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={(contentAnalytics?.popular_content || []).map((c) => ({
                  name: c.title,
                  views: c.views_count,
                  favorites: c.favorites_count,
                }))} layout="horizontal">
                  <CartesianGrid strokeDasharray="3 3" stroke={isDarkMode ? '#404040' : '#e0e0e0'} />
                  <XAxis type="number" stroke={isDarkMode ? '#ffffff' : '#666666'} />
                  <YAxis dataKey="name" type="category" stroke={isDarkMode ? '#ffffff' : '#666666'} />
                  <Tooltip 
                    contentStyle={{ 
                      backgroundColor: isDarkMode ? '#2c2c2c' : '#ffffff',
                      border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                      color: isDarkMode ? '#ffffff' : '#333333'
                    }}
                  />
                  <Legend />
                  <Bar dataKey="views" fill="#ff9800" name="Просмотры" />
                  <Bar dataKey="favorites" fill="#9c27b0" name="Избранное" />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Popular Content Table */}
        <Grid item xs={12}>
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
                Топ контента
              </Typography>
              <TableContainer component={Paper} sx={{ backgroundColor: 'transparent' }}>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Название</TableCell>
                      <TableCell align="right">Просмотры</TableCell>
                      <TableCell align="right">Избранное</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(contentAnalytics?.popular_content || []).map((content, index) => (
                      <TableRow key={content.id}>
                        <TableCell>
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <Chip 
                              label={`#${index + 1}`} 
                              size="small" 
                              color={index === 0 ? 'primary' : 'default'}
                            />
                            <Typography variant="body2" sx={{ fontWeight: 600 }}>
                              {content.title}
                            </Typography>
                          </Box>
                        </TableCell>
                        <TableCell align="right">
                          <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
                            {content.views_count ?? 0}
                          </Typography>
                        </TableCell>
                        <TableCell align="right">
                          <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
                            {content.favorites_count ?? 0}
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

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

export default AnalyticsPage;
