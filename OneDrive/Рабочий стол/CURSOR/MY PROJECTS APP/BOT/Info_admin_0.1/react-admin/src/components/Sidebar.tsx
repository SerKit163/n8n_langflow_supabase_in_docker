import React from 'react';
import {
  Box,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Typography,
  Divider,
  useTheme,
} from '@mui/material';
import {
  Dashboard,
  Folder,
  Article,
  People,
  Analytics,
  Settings,
  Build,
  Category,
  WavingHand,
  Favorite,
  Campaign,
  AccountTree,
} from '@mui/icons-material';
import { useNavigate, useLocation } from 'react-router-dom';
import { useTheme as useCustomTheme } from '../context/ThemeContext';

interface SidebarProps {
  collapsed?: boolean;
}

interface MenuItem {
  id: string;
  label: string;
  icon: React.ReactElement;
  path: string;
}

const menuSections = [
  {
    title: '',
    items: [
      {
        id: 'dashboard',
        label: 'Панель управления',
        icon: <Dashboard />,
        path: '/',
        roles: ['super_admin', 'admin', 'editor'], // Доступно всем
      },
    ],
  },
  {
    title: '',
    items: [
      {
        id: 'content',
        label: 'Контент',
        icon: <Article />,
        path: '/content',
        roles: ['super_admin', 'admin', 'editor'],
      },
      {
        id: 'categories',
        label: 'Категории',
        icon: <Category />,
        path: '/categories',
        roles: ['super_admin', 'admin', 'editor'],
      },
      {
        id: 'sections',
        label: 'Разделы',
        icon: <Folder />,
        path: '/sections',
        roles: ['super_admin', 'admin', 'editor'],
      },
      {
        id: 'welcome',
        label: 'Приветствие',
        icon: <WavingHand />,
        path: '/welcome',
        roles: ['super_admin', 'admin', 'editor'],
      },
      {
        id: 'tags',
        label: 'Теги',
        icon: <Category />,
        path: '/tags',
        roles: ['super_admin', 'admin', 'editor'],
      },
      {
        id: 'structure',
        label: 'Структура',
        icon: <AccountTree />,
        path: '/structure',
        roles: ['super_admin', 'admin', 'editor'],
      },
    ],
  },
  {
    title: '',
    items: [
      {
        id: 'favorites',
        label: 'Избранное',
        icon: <Favorite />,
        path: '/favorites',
        roles: ['super_admin', 'admin', 'editor'],
      },
      {
        id: 'users',
        label: 'Пользователи',
        icon: <People />,
        path: '/users',
        roles: ['super_admin', 'admin'], // Только админы
      },
      {
        id: 'analytics',
        label: 'Аналитика',
        icon: <Analytics />,
        path: '/analytics',
        roles: ['super_admin', 'admin'], // Только админы
      },
    ],
  },
  {
    title: '',
    items: [
      {
        id: 'settings',
        label: 'Настройки',
        icon: <Settings />,
        path: '/settings',
        roles: ['super_admin', 'admin'], // Только админы
      },
      {
        id: 'system',
        label: 'Система',
        icon: <Build />,
        path: '/system',
        roles: ['super_admin', 'admin'], // Только админы
      },
    ],
  },
  {
    title: '',
    items: [
      {
        id: 'campaign',
        label: 'Рассылка',
        icon: <Campaign />,
        path: '/campaign',
        roles: ['super_admin', 'admin', 'editor'],
      },
    ],
  },
];

const Sidebar: React.FC<SidebarProps> = ({ collapsed = false }) => {
  const theme = useTheme();
  const { isDarkMode } = useCustomTheme();
  const navigate = useNavigate();
  const location = useLocation();

  // Получаем роль пользователя из localStorage
  const userRole = localStorage.getItem('userRole') || 'editor'; // По умолчанию editor

  const handleItemClick = (path: string) => {
    navigate(path);
  };

  const isActive = (path: string) => {
    return location.pathname === path;
  };

  // Фильтруем пункты меню по роли пользователя
  const filterMenuByRole = (sections: typeof menuSections) => {
    return sections.map(section => ({
      ...section,
      items: section.items.filter(item => 
        !item.roles || item.roles.includes(userRole as 'super_admin' | 'admin' | 'editor')
      ),
    })).filter(section => section.items.length > 0);
  };

  const filteredMenuSections = filterMenuByRole(menuSections);

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Logo/Header */}
      <Box
        sx={{
          p: collapsed ? 2 : 3,
          pb: collapsed ? 2 : 2, // Уменьшаем нижний отступ
          borderBottom: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
          display: 'flex',
          flexDirection: 'column',
          alignItems: collapsed ? 'center' : 'flex-start',
          minHeight: collapsed ? 80 : 100, // Увеличиваем минимальную высоту
        }}
      >
        {!collapsed ? (
          <>
            <Typography
              variant="h6"
              sx={{
                fontWeight: 700,
                color: theme.palette.primary.main,
                fontSize: '1.25rem',
                mb: 1, // Добавляем отступ снизу
              }}
            >
              Info Bot
            </Typography>
            <Typography
              variant="caption"
              sx={{
                color: theme.palette.text.secondary,
                fontSize: '0.75rem',
                mt: 0.5, // Добавляем отступ сверху
              }}
            >
              Admin Panel v4.17.0
            </Typography>
          </>
        ) : (
          <Typography
            variant="h6"
            sx={{
              fontWeight: 700,
              color: theme.palette.primary.main,
              fontSize: '1.5rem',
            }}
          >
            IB
          </Typography>
        )}
      </Box>

      {/* Menu Sections */}
      <Box sx={{ flexGrow: 1, overflow: 'auto' }}>
        {filteredMenuSections.map((section, sectionIndex) => (
          <Box key={section.title}>
            {!collapsed && section.title && (
              <Box sx={{ px: 2, py: 1 }}>
                <Typography
                  variant="caption"
                  sx={{
                    color: theme.palette.text.secondary,
                    fontWeight: 600,
                    fontSize: '0.75rem',
                    letterSpacing: '0.5px',
                    textTransform: 'uppercase',
                  }}
                >
                  {section.title}
                </Typography>
              </Box>
            )}
            
            <List dense>
              {section.items.map((item) => (
                <ListItem key={item.id} disablePadding>
                  <ListItemButton
                    onClick={() => handleItemClick(item.path)}
                    selected={isActive(item.path)}
                    sx={{
                      borderRadius: 1,
                      mx: collapsed ? 0.5 : 1,
                      my: 0.5,
                      px: collapsed ? 1 : 2,
                      justifyContent: collapsed ? 'center' : 'flex-start',
                      '&.Mui-selected': {
                        backgroundColor: `${theme.palette.primary.main}20`,
                        '&:hover': {
                          backgroundColor: `${theme.palette.primary.main}30`,
                        },
                        '& .MuiListItemIcon-root': {
                          color: theme.palette.primary.main,
                        },
                        '& .MuiListItemText-primary': {
                          color: theme.palette.primary.main,
                          fontWeight: 600,
                        },
                      },
                      '&:hover': {
                        backgroundColor: isDarkMode ? '#333333' : '#f5f5f5',
                      },
                    }}
                  >
                    <ListItemIcon
                      sx={{
                        color: isActive(item.path) 
                          ? theme.palette.primary.main 
                          : theme.palette.text.secondary,
                        minWidth: collapsed ? 0 : 40,
                        justifyContent: 'center',
                      }}
                    >
                      {item.icon}
                    </ListItemIcon>
                    {!collapsed && (
                      <ListItemText
                        primary={item.label}
                        primaryTypographyProps={{
                          fontSize: '0.875rem',
                          fontWeight: isActive(item.path) ? 600 : 400,
                        }}
                      />
                    )}
                  </ListItemButton>
                </ListItem>
              ))}
            </List>
            
            {!collapsed && sectionIndex < filteredMenuSections.length - 1 && (
              <Divider sx={{ mx: 2, my: 2 }} />
            )}
          </Box>
        ))}
      </Box>

      {/* Footer */}
      {!collapsed && (
        <Box
          sx={{
            p: 2,
            borderTop: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
          }}
        >
          <Typography
            variant="caption"
            sx={{
              color: theme.palette.text.secondary,
              fontSize: '0.75rem',
            }}
          >
            © 2024 Info Bot
          </Typography>
        </Box>
      )}
    </Box>
  );
};

export default Sidebar;
