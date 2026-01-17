import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Card,
  CardContent,
  IconButton,
  CircularProgress,
  Alert,
  Chip,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Collapse,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  TextField,
  InputAdornment,
  Divider,
} from '@mui/material';
import {
  Folder,
  Category as CategoryIcon,
  Article,
  ExpandMore,
  ExpandLess,
  OpenInNew,
  Search,
  CheckCircle,
  Block,
  Photo,
  VideoFile,
  Description,
  AudioFile,
  KeyboardVoice,
  AccountTree,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { Section, Category, Content } from '../types';

interface StructureNode {
  id: number;
  type: 'section' | 'category' | 'content';
  title: string;
  emoji?: string;
  is_active: boolean;
  children?: StructureNode[];
  data?: Section | Category | Content;
  parent_id?: number;
  section_id?: number;
  category_id?: number;
}

const StructurePage: React.FC = () => {
  const { isDarkMode } = useTheme();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [structure, setStructure] = useState<StructureNode[]>([]);
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());
  const [searchId, setSearchId] = useState<string>('');
  const [viewDialogOpen, setViewDialogOpen] = useState(false);
  const [selectedNode, setSelectedNode] = useState<StructureNode | null>(null);

  const loadStructure = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Загружаем разделы и категории
      // Используем getCategories вместо getCategoryTree, чтобы получить все категории в плоском виде
      const [sectionsRes, categoriesRes] = await Promise.all([
        apiService.getSections(true),
        apiService.getCategories(true), // include_inactive = true
      ]);
      
      const sectionsData = sectionsRes?.sections || [];
      // getCategories возвращает { categories: [...] }
      const categoriesData = categoriesRes?.categories || [];
      
      // Загружаем весь контент по частям (API ограничивает per_page до 100)
      let allContents: any[] = [];
      let page = 1;
      let hasMore = true;
      const maxPages = 50; // Защита от бесконечного цикла
      
      while (hasMore && page <= maxPages) {
        try {
          const contentsRes = await apiService.getContents({ 
            page, 
            per_page: 100, 
            include_inactive: true 
          });
          
          const pageContents = contentsRes?.contents || [];
          if (pageContents.length === 0) {
            hasMore = false;
            break;
          }
          
          allContents = [...allContents, ...pageContents];
          
          // Проверяем, есть ли еще данные
          const total = contentsRes?.total || 0;
          hasMore = allContents.length < total && pageContents.length === 100;
          page++;
        } catch (err: any) {
          console.error(`Ошибка загрузки контента (страница ${page}):`, err);
          // Продолжаем с уже загруженными данными
          hasMore = false;
        }
      }
      
      const contentsData = allContents;
      
      // Проверяем, что данные загружены
      if (!Array.isArray(sectionsData)) {
        throw new Error(`Не удалось загрузить разделы: ${JSON.stringify(sectionsRes)}`);
      }
      if (!Array.isArray(categoriesData)) {
        throw new Error(`Не удалось загрузить категории: ${JSON.stringify(categoriesRes)}`);
      }
      if (!Array.isArray(contentsData)) {
        throw new Error(`Не удалось загрузить контент`);
      }
      
      // Вспомогательная функция для получения всех ID подкатегорий рекурсивно
      const getAllSubCategoryIds = (nodes: StructureNode[]): number[] => {
        const ids: number[] = [];
        nodes.forEach(node => {
          ids.push(node.id);
          if (node.children && node.children.length > 0) {
            const categoryChildren = node.children.filter(c => c.type === 'category') as StructureNode[];
            if (categoryChildren.length > 0) {
              ids.push(...getAllSubCategoryIds(categoryChildren));
            }
          }
        });
        return ids;
      };
      
      // Рекурсивная функция для построения дерева категорий
      const buildCategoryTree = (parentId: number | null | undefined, sectionId: number): StructureNode[] => {
        // Находим все категории с указанным parent_id и section_id
        const childCategories = categoriesData.filter(cat => {
          // Проверяем section_id
          if (cat.section_id !== sectionId) return false;
          
          // Проверяем parent_id
          if (parentId === null || parentId === undefined || parentId === 0) {
            // Ищем корневые категории (parent_id может быть null, undefined или 0)
            return !cat.parent_id || cat.parent_id === 0;
          } else {
            // Ищем подкатегории с указанным parent_id
            return cat.parent_id === parentId;
          }
        });
        
        return childCategories.map(category => {
          // Рекурсивно строим подкатегории (любой уровень вложенности)
          const subCategoryNodes = buildCategoryTree(category.id, sectionId);
          
          // Получаем все ID подкатегорий (включая вложенные)
          const subCategoryIds = getAllSubCategoryIds(subCategoryNodes);
          
          // Находим все посты этой категории (только те, которые не принадлежат подкатегориям)
          const categoryContents = contentsData.filter(content => {
            // Пост должен принадлежать этой категории
            if (content.category_id !== category.id) return false;
            
            // Проверяем, что пост не принадлежит ни одной подкатегории
            return !subCategoryIds.includes(content.category_id || 0);
          });
          
          return {
            id: category.id,
            type: 'category' as const,
            title: category.title,
            emoji: category.emoji,
            is_active: category.is_active,
            children: [
              ...subCategoryNodes,
              ...categoryContents.map(content => ({
                id: content.id,
                type: 'content' as const,
                title: content.title,
                is_active: content.is_active,
                data: content,
                section_id: content.section_id,
                category_id: content.category_id,
              })),
            ],
            data: category,
            parent_id: category.parent_id || undefined,
            section_id: category.section_id,
          };
        });
      };
      
      // Строим структуру
      const structureData: StructureNode[] = sectionsData.map(section => {
        // Категории раздела (только корневые - parent_id может быть null, undefined или 0)
        const sectionCategories = categoriesData.filter(cat => 
          cat.section_id === section.id && 
          (!cat.parent_id || cat.parent_id === 0)
        );
        
        // Посты без категории (category_id может быть null, undefined или 0)
        const sectionContents = contentsData.filter(content => 
          content.section_id === section.id && 
          (!content.category_id || content.category_id === 0)
        );
        
        // Строим дерево категорий для этого раздела
        const categoryNodes: StructureNode[] = sectionCategories.map(category => {
          // Рекурсивно строим подкатегории (любой уровень вложенности)
          const subCategoryNodes = buildCategoryTree(category.id, section.id);
          
          // Получаем все ID подкатегорий (включая вложенные)
          const subCategoryIds = getAllSubCategoryIds(subCategoryNodes);
          
          // Посты категории (только те, которые не в подкатегориях)
          const categoryContents = contentsData.filter(content => {
            if (content.category_id !== category.id) return false;
            // Проверяем, что пост не принадлежит ни одной подкатегории
            return !subCategoryIds.includes(content.category_id || 0);
          });
          
          return {
            id: category.id,
            type: 'category' as const,
            title: category.title,
            emoji: category.emoji,
            is_active: category.is_active,
            children: [
              ...subCategoryNodes,
              ...categoryContents.map(content => ({
                id: content.id,
                type: 'content' as const,
                title: content.title,
                is_active: content.is_active,
                data: content,
                section_id: content.section_id,
                category_id: content.category_id,
              })),
            ],
            data: category,
            section_id: category.section_id,
          };
        });
        
        // Группа "Посты без категории"
        const noCategoryNode: StructureNode[] = sectionContents.length > 0 ? [{
          id: -(section.id + 1000000), // Отрицательный ID для виртуальной категории
          type: 'category' as const,
          title: 'Посты без категории',
          is_active: true,
          children: sectionContents.map(content => ({
            id: content.id,
            type: 'content' as const,
            title: content.title,
            is_active: content.is_active,
            data: content,
            section_id: content.section_id,
            category_id: undefined,
          })),
        }] : [];
        
        return {
          id: section.id,
          type: 'section' as const,
          title: section.title,
          emoji: section.emoji,
          is_active: section.is_active,
          children: [
            ...categoryNodes,
            ...noCategoryNode,
          ],
          data: section,
        };
      });
      
      setStructure(structureData);
    } catch (err: any) {
      console.error('Error loading structure:', err);
      let errorMessage = 'Ошибка загрузки структуры';
      if (err) {
        if (typeof err === 'string') {
          errorMessage = err;
        } else if (err.message) {
          errorMessage = err.message;
        } else if (err.detail) {
          if (typeof err.detail === 'string') {
            errorMessage = err.detail;
          } else if (typeof err.detail === 'object') {
            try {
              errorMessage = JSON.stringify(err.detail, null, 2);
            } catch {
              errorMessage = String(err.detail);
            }
          } else {
            errorMessage = String(err.detail);
          }
        } else if (err.response?.data) {
          const responseData = err.response.data;
          if (typeof responseData === 'string') {
            errorMessage = responseData;
          } else if (responseData.detail) {
            errorMessage = typeof responseData.detail === 'string' 
              ? responseData.detail 
              : JSON.stringify(responseData.detail, null, 2);
          } else {
            errorMessage = JSON.stringify(responseData, null, 2);
          }
        } else {
          try {
            errorMessage = JSON.stringify(err, Object.getOwnPropertyNames(err), 2);
          } catch {
            errorMessage = String(err);
          }
        }
      }
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStructure();
  }, []);

  const toggleNode = (nodeId: string) => {
    setExpandedNodes(prev => {
      const newSet = new Set(prev);
      if (newSet.has(nodeId)) {
        newSet.delete(nodeId);
      } else {
        newSet.add(nodeId);
      }
      return newSet;
    });
  };

  const handleNodeClick = (node: StructureNode) => {
    setSelectedNode(node);
    setViewDialogOpen(true);
  };

  const handleGoToEdit = () => {
    if (!selectedNode) return;
    
    setViewDialogOpen(false);
    
    switch (selectedNode.type) {
      case 'section':
        navigate('/sections', { state: { scrollToId: selectedNode.id } });
        break;
      case 'category':
        navigate('/categories', { state: { scrollToId: selectedNode.id } });
        break;
      case 'content':
        navigate('/content', { state: { scrollToId: selectedNode.id } });
        break;
    }
  };

  const handleSearchById = () => {
    const id = parseInt(searchId);
    if (isNaN(id)) {
      setError('Введите корректный ID');
      return;
    }

    // Ищем узел по ID
    const findNode = (nodes: StructureNode[]): StructureNode | null => {
      for (const node of nodes) {
        if (node.id === id) {
          return node;
        }
        if (node.children) {
          const found = findNode(node.children);
          if (found) return found;
        }
      }
      return null;
    };

    const foundNode = findNode(structure);
    if (foundNode) {
      // Раскрываем путь к узлу
      const expandPath = (nodes: StructureNode[], targetId: number, path: string[] = []): string[] | null => {
        for (const node of nodes) {
          const currentPath = [...path, `${node.type}-${node.id}`];
          if (node.id === targetId) {
            return currentPath;
          }
          if (node.children) {
            const childPath = expandPath(node.children, targetId, currentPath);
            if (childPath) return childPath;
          }
        }
        return null;
      };

      const path = expandPath(structure, id);
      if (path) {
        setExpandedNodes(new Set(path));
        // Прокручиваем к элементу
        setTimeout(() => {
          const element = document.getElementById(`node-${foundNode.type}-${foundNode.id}`);
          if (element) {
            element.scrollIntoView({ behavior: 'smooth', block: 'center' });
            element.style.backgroundColor = isDarkMode ? 'rgba(144, 202, 249, 0.2)' : 'rgba(25, 118, 210, 0.1)';
            setTimeout(() => {
              element.style.backgroundColor = '';
            }, 2000);
          }
        }, 100);
      }
      handleNodeClick(foundNode);
    } else {
      setError(`Элемент с ID ${id} не найден`);
    }
  };

  const getContentIcon = (content: Content) => {
    if (content.photo_file_id) return <Photo fontSize="small" />;
    if (content.video_file_id) return <VideoFile fontSize="small" />;
    if (content.document_file_id) return <Description fontSize="small" />;
    if (content.audio_file_id) return <AudioFile fontSize="small" />;
    if (content.voice_file_id) return <KeyboardVoice fontSize="small" />;
    return <Article fontSize="small" />;
  };

  const renderNode = (node: StructureNode, level: number = 0): React.ReactNode => {
    const nodeId = `${node.type}-${node.id}`;
    const isExpanded = expandedNodes.has(nodeId);
    const hasChildren = node.children && node.children.length > 0;
    const indent = level * 24;

    let icon: React.ReactNode;
    let color: string;
    let bgColor: string;

    if (node.type === 'section') {
      icon = <Folder />;
      color = '#2196f3';
      bgColor = isDarkMode ? 'rgba(33, 150, 243, 0.1)' : 'rgba(33, 150, 243, 0.05)';
    } else if (node.type === 'category') {
      icon = <CategoryIcon />;
      color = '#4caf50';
      bgColor = isDarkMode ? 'rgba(76, 175, 80, 0.1)' : 'rgba(76, 175, 80, 0.05)';
    } else {
      icon = getContentIcon(node.data as Content);
      color = '#ff9800';
      bgColor = isDarkMode ? 'rgba(255, 152, 0, 0.1)' : 'rgba(255, 152, 0, 0.05)';
    }

    return (
      <React.Fragment key={nodeId}>
        <ListItem
          id={`node-${nodeId}`}
          disablePadding
          sx={{
            pl: `${indent}px`,
            borderLeft: `3px solid ${color}`,
            backgroundColor: bgColor,
            mb: 0.5,
            '&:hover': {
              backgroundColor: isDarkMode ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.02)',
            },
            transition: 'background-color 0.2s',
          }}
        >
          <ListItemButton onClick={() => handleNodeClick(node)}>
            <ListItemIcon sx={{ minWidth: 40, color }}>
              {icon}
            </ListItemIcon>
            <ListItemText
              primary={
                <Box display="flex" alignItems="center" gap={1}>
                  {node.emoji && <span>{node.emoji}</span>}
                  <Typography variant="body1" component="span">
                    {node.title}
                  </Typography>
                  <Chip
                    label={node.is_active ? 'Активен' : 'Неактивен'}
                    size="small"
                    color={node.is_active ? 'success' : 'default'}
                    icon={node.is_active ? <CheckCircle fontSize="small" /> : <Block fontSize="small" />}
                    sx={{ height: 20, fontSize: '0.7rem' }}
                  />
                  <Chip
                    label={`ID: ${node.id}`}
                    size="small"
                    variant="outlined"
                    sx={{ height: 20, fontSize: '0.7rem' }}
                  />
                </Box>
              }
              secondary={
                node.type === 'content' && node.data
                  ? (() => {
                      const text = (node.data as Content).text;
                      if (!text) return undefined;
                      return text.length > 100 ? text.substring(0, 100) + '...' : text;
                    })()
                  : undefined
              }
            />
          </ListItemButton>
          {hasChildren && (
            <IconButton
              size="small"
              onClick={(e) => {
                e.stopPropagation();
                toggleNode(nodeId);
              }}
              sx={{ mr: 1 }}
            >
              {isExpanded ? <ExpandLess /> : <ExpandMore />}
            </IconButton>
          )}
        </ListItem>
        
        {hasChildren && (
          <Collapse in={isExpanded} timeout="auto" unmountOnExit>
            <List component="div" disablePadding>
              {node.children?.map(child => renderNode(child, level + 1))}
            </List>
          </Collapse>
        )}
      </React.Fragment>
    );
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
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Box display="flex" alignItems="center" gap={2}>
          <AccountTree fontSize="large" />
          <Typography variant="h4" component="h1">
            Структура контента
          </Typography>
        </Box>
        <Box display="flex" gap={2} alignItems="center" sx={{ width: 400 }}>
          <TextField
            fullWidth
            size="small"
            placeholder="Поиск по ID..."
            value={searchId}
            onChange={(e) => setSearchId(e.target.value)}
            onKeyPress={(e) => {
              if (e.key === 'Enter') {
                handleSearchById();
              }
            }}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <Search />
                </InputAdornment>
              ),
            }}
          />
          <Button
            variant="contained"
            onClick={handleSearchById}
            disabled={!searchId}
          >
            Найти
          </Button>
        </Box>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Card>
        <CardContent>
          {structure.length === 0 ? (
            <Box textAlign="center" py={4}>
              <Typography variant="h6" color="text.secondary" gutterBottom>
                Нет данных
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Создайте первый раздел для начала работы
              </Typography>
            </Box>
          ) : (
            <List>
              {structure.map(node => renderNode(node))}
            </List>
          )}
        </CardContent>
      </Card>

      {/* Диалог просмотра информации об элементе */}
      <Dialog
        open={viewDialogOpen}
        onClose={() => setViewDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>
          <Box display="flex" alignItems="center" gap={1}>
            {selectedNode?.emoji && <span>{selectedNode.emoji}</span>}
            <Typography variant="h6">{selectedNode?.title}</Typography>
          </Box>
        </DialogTitle>
        <DialogContent>
          {selectedNode && (
            <Box>
              <Box mb={2}>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Тип
                </Typography>
                <Chip
                  label={
                    selectedNode.type === 'section' ? 'Раздел' :
                    selectedNode.type === 'category' ? 'Категория' : 'Контент'
                  }
                  color={selectedNode.type === 'section' ? 'primary' : selectedNode.type === 'category' ? 'success' : 'warning'}
                />
              </Box>
              
              <Box mb={2}>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  ID
                </Typography>
                <Typography variant="body1">{selectedNode.id}</Typography>
              </Box>

              <Box mb={2}>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Статус
                </Typography>
                <Chip
                  label={selectedNode.is_active ? 'Активен' : 'Неактивен'}
                  color={selectedNode.is_active ? 'success' : 'default'}
                  icon={selectedNode.is_active ? <CheckCircle fontSize="small" /> : <Block fontSize="small" />}
                />
              </Box>

              {selectedNode.type === 'content' && selectedNode.data && (
                <>
                  <Divider sx={{ my: 2 }} />
                  <Box mb={2}>
                    <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                      Текст
                    </Typography>
                    <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
                      {(selectedNode.data as Content).text || 'Нет текста'}
                    </Typography>
                  </Box>
                  {(selectedNode.data as Content).section_id && (
                    <Box mb={2}>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        Раздел ID
                      </Typography>
                      <Typography variant="body1">{(selectedNode.data as Content).section_id}</Typography>
                    </Box>
                  )}
                  {(selectedNode.data as Content).category_id && (
                    <Box mb={2}>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        Категория ID
                      </Typography>
                      <Typography variant="body1">{(selectedNode.data as Content).category_id}</Typography>
                    </Box>
                  )}
                </>
              )}

              {selectedNode.type === 'category' && selectedNode.data && (
                <>
                  <Divider sx={{ my: 2 }} />
                  {(selectedNode.data as Category).description && (
                    <Box mb={2}>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        Описание
                      </Typography>
                      <Typography variant="body2">
                        {(selectedNode.data as Category).description}
                      </Typography>
                    </Box>
                  )}
                  {(selectedNode.data as Category).section_id && (
                    <Box mb={2}>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        Раздел ID
                      </Typography>
                      <Typography variant="body1">{(selectedNode.data as Category).section_id}</Typography>
                    </Box>
                  )}
                  {(selectedNode.data as Category).parent_id && (
                    <Box mb={2}>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        Родительская категория ID
                      </Typography>
                      <Typography variant="body1">{(selectedNode.data as Category).parent_id}</Typography>
                    </Box>
                  )}
                </>
              )}

              {selectedNode.type === 'section' && selectedNode.data && (
                <>
                  <Divider sx={{ my: 2 }} />
                  {(selectedNode.data as Section).description && (
                    <Box mb={2}>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        Описание
                      </Typography>
                      <Typography variant="body2">
                        {(selectedNode.data as Section).description}
                      </Typography>
                    </Box>
                  )}
                </>
              )}
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setViewDialogOpen(false)}>Закрыть</Button>
          <Button
            variant="contained"
            onClick={handleGoToEdit}
            startIcon={<OpenInNew />}
          >
            Перейти к редактированию
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default StructurePage;
