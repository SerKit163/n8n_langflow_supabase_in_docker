import React, { useState, useEffect, useRef, useMemo } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Box,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Typography,
  Chip,
  LinearProgress,
  IconButton,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  Alert,
  FormControlLabel,
  Switch,
  Checkbox,
} from '@mui/material';
import {
  Photo,
  VideoFile,
  AudioFile,
  Description,
  Delete,
  CloudUpload,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { useTheme as useMuiTheme, useMediaQuery } from '@mui/material';
import { apiService } from '../services/api';
import { Section, Category, Content, Tag as TagType, CreateSectionRequest, UpdateSectionRequest, CreateCategoryRequest, UpdateCategoryRequest } from '../types';
import { buildCategoryTreeList, getCategoryPrefix } from '../utils/categoryTree';
import SectionModal from './SectionModal';
import CategoryModal from './CategoryModal';

interface MediaFile {
  id: string;
  file: File;
  type: 'photo' | 'video' | 'document' | 'audio' | 'voice';
  fileId?: string;
  uploading: boolean;
  error?: string;
  description?: string; // Описание для конкретного файла (не обязательное)
  previewUrl?: string; // URL превью медиа-файла
}

interface MediaOnlyModalProps {
  open: boolean;
  onClose: () => void;
  onSave: (data: {
    section_id: number;
    category_id?: number;
    media_files: Array<{ type: string; file_id: string; description?: string }>; // Каждый файл со своим описанием
    order_index: number;
    is_active: boolean;
    show_favorites_button: boolean;
    show_order_button?: boolean;
    order_button_text?: string;
    order_type?: string;
    order_confirmation_message?: string;
    order_thank_you_message?: string;
    show_contact_button: boolean;
    contact_button_text?: string;
    contact_type?: string;
    contact_info?: string;
    contact_request_name?: boolean;
    contact_request_phone?: boolean;
    contact_request_message?: boolean;
  }) => Promise<void>;
  sections: Section[];
  categories: Category[];
  content?: Content | null; // Для редактирования существующего контента
  onSectionsUpdate?: () => Promise<void>;
  onCategoriesUpdate?: () => Promise<void>;
}

const MediaOnlyModal: React.FC<MediaOnlyModalProps> = ({
  open,
  onClose,
  onSave,
  sections,
  categories,
  content = null, // Контент для редактирования
  onSectionsUpdate,
  onCategoriesUpdate,
}) => {
  const { isDarkMode } = useTheme();
  const muiTheme = useMuiTheme();
  const isLargeScreen = useMediaQuery(muiTheme.breakpoints.up('md'));
  const isXLargeScreen = useMediaQuery(muiTheme.breakpoints.up('lg'));
  const [sectionId, setSectionId] = useState<number>(sections.length > 0 ? sections[0].id : 0);
  const [categoryId, setCategoryId] = useState<number | ''>('');
  const [orderIndex, setOrderIndex] = useState(1);
  const [isActive, setIsActive] = useState(true);
  const [showFavorites, setShowFavorites] = useState(true); // Показать кнопку избранного
  const [showOrder, setShowOrder] = useState(false); // Показать кнопку заказать
  const [orderButtonText, setOrderButtonText] = useState(''); // Текст кнопки заказать
  const [orderType, setOrderType] = useState('contact'); // Тип связи: 'request' или 'contact'
  const [orderConfirmationMessage, setOrderConfirmationMessage] = useState(''); // Сообщение подтверждения заказа
  const [orderThankYouMessage, setOrderThankYouMessage] = useState(''); // Сообщение после подтверждения
  const [showContact, setShowContact] = useState(false); // Показать кнопку контактов
  const [contactButtonText, setContactButtonText] = useState('');
  const [contactInfo, setContactInfo] = useState('');
  const [contactRequestName, setContactRequestName] = useState(true);
  const [contactRequestPhone, setContactRequestPhone] = useState(true);
  const [contactRequestMessage, setContactRequestMessage] = useState(true);
  const [tags, setTags] = useState<TagType[]>([]);
  const [selectedContactTag, setSelectedContactTag] = useState<string>('');
  const [selectedOrderTag, setSelectedOrderTag] = useState<string>('');
  const [selectedOrderThankYouTag, setSelectedOrderThankYouTag] = useState<string>('');
  const [mediaFiles, setMediaFiles] = useState<MediaFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  // Локальные списки и модальные окна для разделов/категорий
  const [localSections, setLocalSections] = useState<Section[]>(sections);
  const [localCategories, setLocalCategories] = useState<Category[]>(categories);
  const [sectionModalOpen, setSectionModalOpen] = useState(false);
  const [editingSection, setEditingSection] = useState<Section | null>(null);
  const [categoryModalOpen, setCategoryModalOpen] = useState(false);
  const [editingCategory, setEditingCategory] = useState<Category | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const contactInfoRef = useRef<HTMLTextAreaElement | null>(null);
  const orderConfirmationMessageRef = useRef<HTMLTextAreaElement | null>(null);
  const orderThankYouMessageRef = useRef<HTMLTextAreaElement | null>(null);

  // Загрузка тегов
  useEffect(() => {
    if (open) {
      apiService.getTags(true).then((res) => setTags(res.tags || [])).catch(() => {});
    }
  }, [open]);

  // Синхронизация локальных списков при изменении пропсов
  useEffect(() => {
    setLocalSections(sections);
    setLocalCategories(categories);
  }, [sections, categories]);

  const categoryTreeList = useMemo(() => {
    return buildCategoryTreeList(localCategories, sectionId ? Number(sectionId) : null);
  }, [localCategories, sectionId]);

  const handleSaveSection = async (data: CreateSectionRequest | UpdateSectionRequest) => {
    try {
      if (editingSection) {
        await apiService.updateSection(editingSection.id, data as UpdateSectionRequest);
      } else {
        await apiService.createSection(data as CreateSectionRequest);
      }
      if (onSectionsUpdate) {
        await onSectionsUpdate();
      }
      const updatedSections = await apiService.getSections(true);
      setLocalSections(updatedSections.sections || []);
      setSectionModalOpen(false);
      setEditingSection(null);
    } catch (error: any) {
      const errorMessage = error?.detail || error?.message || 'Ошибка сохранения раздела';
      alert(errorMessage);
      throw error;
    }
  };

  const handleSaveCategory = async (data: CreateCategoryRequest | UpdateCategoryRequest) => {
    try {
      if (editingCategory) {
        await apiService.updateCategory(editingCategory.id, data as UpdateCategoryRequest);
      } else {
        await apiService.createCategory(data as CreateCategoryRequest);
      }
      if (onCategoriesUpdate) {
        await onCategoriesUpdate();
      }
      const updatedCategories = await apiService.getCategories();
      setLocalCategories(updatedCategories.categories || []);
      setCategoryModalOpen(false);
      setEditingCategory(null);
    } catch (error: any) {
      const errorMessage = error?.detail || error?.message || 'Ошибка сохранения категории';
      alert(errorMessage);
      throw error;
    }
  };

  // Функция для получения обертки для форматирования
  const getWrap = (mode: string, type: 'bold' | 'italic' | 'link') => {
    if (mode === 'HTML') {
      const map: Record<string, [string, string]> = {
        bold: ['<b>', '</b>'],
        italic: ['<i>', '</i>'],
        link: ['<a href="https://example.com">', '</a>'],
      };
      return map[type] || ['', ''];
    }
    if (mode === 'Markdown') {
      const map: Record<string, [string, string]> = {
        bold: ['**', '**'],
        italic: ['*', '*'],
        link: ['[', '](https://example.com)'],
      };
      return map[type] || ['', ''];
    }
    if (mode === 'MarkdownV2') {
      const map: Record<string, [string, string]> = {
        bold: ['*', '*'],
        italic: ['_', '_'],
        link: ['[', '](https://example.com)'],
      };
      return map[type] || ['', ''];
    }
    return ['', ''];
  };

  useEffect(() => {
    if (open) {
      if (content) {
        // Редактирование существующего контента
        setSectionId(content.section_id);
        setCategoryId(content.category_id || '');
        setOrderIndex(content.order_index);
        setIsActive(content.is_active);
        setShowFavorites(content.show_favorites_button ?? true);
        setShowOrder((content as any).show_order_button ?? false);
        setOrderButtonText((content as any).order_button_text || '');
        setOrderType((content as any).order_type || 'contact');
        setOrderConfirmationMessage((content as any).order_confirmation_message || '');
        setOrderThankYouMessage((content as any).order_thank_you_message || '');
        setShowContact(content.show_contact_button ?? false);
        setContactButtonText((content as any).contact_button_text || '');
        setContactInfo((content as any).contact_info || '');
        setContactRequestName((content as any).contact_request_name ?? true);
        setContactRequestPhone((content as any).contact_request_phone ?? true);
        setContactRequestMessage((content as any).contact_request_message ?? true);
        
        // Загружаем существующие медиа-файлы
        const existingMedia: MediaFile[] = [];
        
        // Основной файл
        if (content.photo_file_id) {
          existingMedia.push({
            id: `existing-photo-${content.id}`,
            file: new File([], 'existing-photo.jpg'),
            type: 'photo',
            fileId: content.photo_file_id,
            uploading: false,
          });
        } else if (content.video_file_id) {
          existingMedia.push({
            id: `existing-video-${content.id}`,
            file: new File([], 'existing-video.mp4'),
            type: 'video',
            fileId: content.video_file_id,
            uploading: false,
          });
        } else if (content.audio_file_id) {
          existingMedia.push({
            id: `existing-audio-${content.id}`,
            file: new File([], 'existing-audio.mp3'),
            type: 'audio',
            fileId: content.audio_file_id,
            uploading: false,
          });
        } else if ((content as any).voice_file_id) {
          existingMedia.push({
            id: `existing-voice-${content.id}`,
            file: new File([], 'existing-voice.ogg'),
            type: 'voice',
            fileId: (content as any).voice_file_id,
            uploading: false,
          });
        } else if ((content as any).document_file_id) {
          existingMedia.push({
            id: `existing-document-${content.id}`,
            file: new File([], 'existing-document.pdf'),
            type: 'document',
            fileId: (content as any).document_file_id,
            uploading: false,
          });
        }
        
        // Если есть описание в text, добавляем его к основному файлу
        if (content.text && !content.text.trim().startsWith('{')) {
          // Если text не JSON, значит это описание для основного файла
          if (existingMedia.length > 0) {
            existingMedia[0].description = content.text;
          }
        }
        
        // Загружаем превью для всех файлов
        const loadPreviews = async () => {
          const mediaWithPreviews = await Promise.all(
            existingMedia.map(async (media) => {
              if (media.fileId && (media.type === 'photo' || media.type === 'video')) {
                try {
                  const previewResponse = await apiService.getMediaPreview(media.fileId, media.type);
                  if (previewResponse.success && previewResponse.url) {
                    return { ...media, previewUrl: previewResponse.url };
                  }
                } catch (error) {
                  console.warn('Failed to load preview for', media.fileId, error);
                }
              }
              return media;
            })
          );
          setMediaFiles(mediaWithPreviews);
        };
        
        loadPreviews();
      } else {
        // Создание нового контента - сброс формы
        setSectionId(sections.length > 0 ? sections[0].id : 0);
        setCategoryId('');
        setOrderIndex(1);
        setIsActive(true);
        setShowFavorites(true);
        setShowOrder(false);
        setOrderButtonText('Заказать');
        setOrderType('contact');
        setOrderConfirmationMessage('');
        setOrderThankYouMessage('');
        setShowContact(false);
        setContactButtonText('');
        setContactInfo('');
        setSelectedContactTag('');
        setSelectedOrderTag('');
        setSelectedOrderThankYouTag('');
        setMediaFiles([]);
      }
      setErrors({});
    }
  }, [open, sections, content]);

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files;
    if (!files || files.length === 0) return;

    const newFiles: MediaFile[] = Array.from(files).map((file, index) => {
      let type: 'photo' | 'video' | 'document' | 'audio' | 'voice' = 'document';
      
      if (file.type.startsWith('image/')) {
        type = 'photo';
      } else if (file.type.startsWith('video/')) {
        type = 'video';
      } else if (file.type.startsWith('audio/')) {
        type = 'audio';
      }

      return {
        id: `${Date.now()}-${index}`,
        file,
        type,
        uploading: false,
      };
    });

    setMediaFiles(prev => [...prev, ...newFiles]);
    
    // Очищаем input для возможности повторной загрузки
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleRemoveFile = (id: string) => {
    setMediaFiles(prev => prev.filter(f => f.id !== id));
  };

  const handleUploadFile = async (mediaFile: MediaFile) => {
    try {
      setMediaFiles(prev =>
        prev.map(f =>
          f.id === mediaFile.id ? { ...f, uploading: true, error: undefined } : f
        )
      );

      const adminId = parseInt(localStorage.getItem('admin_id') || '0', 10);
      const response = await apiService.uploadFile(mediaFile.file, mediaFile.type, adminId);

      if (response.success && response.file_id) {
        // Загружаем превью для фото и видео
        let previewUrl: string | undefined = undefined;
        if (mediaFile.type === 'photo' || mediaFile.type === 'video') {
          try {
            const previewResponse = await apiService.getMediaPreview(response.file_id, mediaFile.type);
            if (previewResponse.success && previewResponse.url) {
              previewUrl = previewResponse.url;
            }
          } catch (previewError) {
            console.warn('Failed to load preview:', previewError);
            // Продолжаем без превью
          }
        }
        
        setMediaFiles(prev =>
          prev.map(f =>
            f.id === mediaFile.id
              ? { ...f, fileId: response.file_id, uploading: false, previewUrl }
              : f
          )
        );
      } else {
        throw new Error('Ошибка загрузки файла');
      }
    } catch (error: any) {
      console.error('Error uploading file:', error);
      setMediaFiles(prev =>
        prev.map(f =>
          f.id === mediaFile.id
            ? { ...f, uploading: false, error: error.message || 'Ошибка загрузки' }
            : f
        )
      );
    }
  };

  const handleUploadAll = async () => {
    const filesToUpload = mediaFiles.filter(f => !f.fileId && !f.uploading);
    
    if (filesToUpload.length === 0) {
      handleSave();
      return;
    }

    setUploading(true);
    
    // Загружаем все файлы параллельно
    await Promise.all(filesToUpload.map(file => handleUploadFile(file)));
    
    setUploading(false);
    
    // Проверяем, все ли файлы загружены
    const allUploaded = mediaFiles.every(f => f.fileId || f.uploading);
    if (allUploaded) {
      handleSave();
    }
  };

  const handleSave = async () => {
    const newErrors: Record<string, string> = {};

    if (!sectionId) {
      newErrors.section_id = 'Раздел обязателен';
    }

    if (mediaFiles.length === 0) {
      newErrors.media = 'Добавьте хотя бы один медиа-файл';
    }

    const filesWithIds = mediaFiles.filter(f => f.fileId);
    if (filesWithIds.length === 0) {
      newErrors.media = 'Загрузите хотя бы один медиа-файл';
    }

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    try {
      const mediaData = filesWithIds.map(f => ({
        type: f.type,
        file_id: f.fileId!,
        description: f.description?.trim() || undefined, // Описание для каждого файла
      }));

      await onSave({
        section_id: sectionId,
        category_id: categoryId ? Number(categoryId) : undefined,
        media_files: mediaData,
        order_index: orderIndex,
        is_active: isActive,
        show_favorites_button: showFavorites,
        show_order_button: showOrder,
        order_button_text: showOrder ? orderButtonText : undefined,
        order_type: showOrder ? orderType : undefined,
        order_confirmation_message: showOrder ? orderConfirmationMessage : undefined,
        order_thank_you_message: showOrder ? orderThankYouMessage : undefined,
        show_contact_button: showContact,
        contact_button_text: showContact ? contactButtonText : undefined,
        contact_info: showContact ? contactInfo : undefined,
      });

      onClose();
    } catch (error: any) {
      console.error('Error saving media:', error);
      setErrors({ save: error.message || 'Ошибка сохранения' });
    }
  };

  const getFileIcon = (type: string) => {
    switch (type) {
      case 'photo':
        return <Photo />;
      case 'video':
        return <VideoFile />;
      case 'audio':
        return <AudioFile />;
      default:
        return <Description />;
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          backgroundColor: isDarkMode ? '#1b1b1b' : '#111111',
          border: `1px solid ${isDarkMode ? '#2e2e2e' : '#222222'}`,
        },
      }}
    >
      <DialogTitle sx={{ 
        borderBottom: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        pb: 2 
      }}>
        <Typography variant="body2" sx={{ color: 'text.secondary' }}>
          {content 
            ? 'Редактируйте медиа-файлы для портфолио или примеров работ.'
            : 'Загрузите медиа-файлы для портфолио или примеров работ.'}
        </Typography>
      </DialogTitle>

      <DialogContent sx={{ pt: 3 }}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          {/* Раздел */}
          <FormControl
            fullWidth
            error={!!errors.section_id}
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          >
            <InputLabel>Раздел *</InputLabel>
            <Select
              value={sectionId}
              onChange={(e) => {
                setSectionId(Number(e.target.value));
                setCategoryId(''); // Сбрасываем категорию при смене раздела
              }}
              label="Раздел *"
              MenuProps={{ 
                disableScrollLock: true,
                PaperProps: {
                  style: {
                    maxHeight: 400,
                  },
                },
              }}
            >
              {localSections.map((section) => (
                <MenuItem key={section.id} value={section.id}>
                  {section.title}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          {/* Категория (опционально) */}
          <FormControl
            fullWidth
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          >
            <InputLabel>Категория</InputLabel>
            <Select
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value as number | '')}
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
              <MenuItem value="">Без категории</MenuItem>
              {categoryTreeList.map((item) => (
                <MenuItem key={item.category.id} value={item.category.id}>
                  {getCategoryPrefix(item.level)}{item.category.title}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          {/* Загрузка файлов */}
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Медиа-файлы *
            </Typography>
            
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept="image/*,video/*,audio/*"
              onChange={handleFileSelect}
              style={{ display: 'none' }}
            />
            
            <Button
              variant="outlined"
              startIcon={<CloudUpload />}
              onClick={() => fileInputRef.current?.click()}
              fullWidth
              sx={{ mb: 2 }}
            >
              Выбрать файлы
            </Button>

            {errors.media && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {errors.media}
              </Alert>
            )}

            {mediaFiles.length > 0 && (
              <List>
                {mediaFiles.map((mediaFile) => (
                  <Box key={mediaFile.id} sx={{ mb: 2 }}>
                    <ListItem
                      sx={{
                        border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                        borderRadius: 1,
                        mb: 1,
                        backgroundColor: isDarkMode ? '#1a1a1a' : '#fafafa',
                      }}
                    >
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, flex: 1 }}>
                        {/* Превью для фото и видео */}
                        {mediaFile.fileId && (mediaFile.type === 'photo' || mediaFile.type === 'video') && mediaFile.previewUrl ? (
                          <Box
                            component="img"
                            src={mediaFile.previewUrl}
                            alt={mediaFile.file.name}
                            sx={{
                              width: isXLargeScreen ? 120 : isLargeScreen ? 90 : 60,
                              height: isXLargeScreen ? 120 : isLargeScreen ? 90 : 60,
                              objectFit: 'cover',
                              borderRadius: 1,
                              border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                              flexShrink: 0,
                            }}
                            onError={(e) => {
                              // Если превью не загрузилось, показываем иконку
                              e.currentTarget.style.display = 'none';
                            }}
                          />
                        ) : (
                          getFileIcon(mediaFile.type)
                        )}
                        <ListItemText
                          primary={mediaFile.file.name}
                          secondary={
                            mediaFile.uploading
                              ? 'Загрузка...'
                              : mediaFile.fileId
                              ? 'Загружено'
                              : mediaFile.error || 'Не загружено'
                          }
                        />
                        {mediaFile.uploading && (
                          <LinearProgress sx={{ width: 100 }} />
                        )}
                        {mediaFile.fileId && (
                          <Chip label="✓" color="success" size="small" />
                        )}
                      </Box>
                      <ListItemSecondaryAction>
                        {!mediaFile.fileId && !mediaFile.uploading && (
                          <Button
                            size="small"
                            onClick={() => handleUploadFile(mediaFile)}
                            disabled={uploading}
                          >
                            Загрузить
                          </Button>
                        )}
                        <IconButton
                          edge="end"
                          onClick={() => handleRemoveFile(mediaFile.id)}
                          disabled={mediaFile.uploading}
                        >
                          <Delete />
                        </IconButton>
                      </ListItemSecondaryAction>
                    </ListItem>
                    {/* Поле описания для каждого файла */}
                    <TextField
                      label={`Описание для ${mediaFile.file.name} (не обязательное)`}
                      value={mediaFile.description || ''}
                      onChange={(e) => {
                        setMediaFiles(prev =>
                          prev.map(f =>
                            f.id === mediaFile.id
                              ? { ...f, description: e.target.value }
                              : f
                          )
                        );
                      }}
                      fullWidth
                      multiline
                      rows={2}
                      variant="outlined"
                      placeholder="Добавьте описание к этому файлу (не обязательно)"
                      size="small"
                      sx={{
                        mt: 1,
                        '& .MuiOutlinedInput-root': {
                          backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                        },
                      }}
                    />
                  </Box>
                ))}
              </List>
            )}
          </Box>

          {/* Порядок */}
          <TextField
            label="Порядок"
            type="number"
            value={orderIndex}
            onChange={(e) => setOrderIndex(Number(e.target.value))}
            fullWidth
            variant="outlined"
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          />

          {/* Переключатели */}
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <FormControlLabel
              control={
                <Switch
                  checked={isActive}
                  onChange={(e) => setIsActive(e.target.checked)}
                  color="primary"
                />
              }
              label="Активен"
              sx={{
                color: isDarkMode ? '#ffffff' : '#000000',
              }}
            />

            <FormControlLabel
              control={
                <Switch
                  checked={showFavorites}
                  onChange={(e) => setShowFavorites(e.target.checked)}
                  color="primary"
                />
              }
              label="Показать кнопку избранного"
              sx={{
                color: isDarkMode ? '#ffffff' : '#000000',
              }}
            />

            <FormControlLabel
              control={
                <Switch
                  checked={showOrder}
                  onChange={(e) => setShowOrder(e.target.checked)}
                  color="primary"
                />
              }
              label="Кнопка связи"
              sx={{
                color: isDarkMode ? '#ffffff' : '#000000',
              }}
            />

            <FormControlLabel
              control={
                <Switch
                  checked={showContact}
                  onChange={(e) => setShowContact(e.target.checked)}
                  color="primary"
                />
              }
              label="Кнопка информации"
              sx={{
                color: isDarkMode ? '#ffffff' : '#000000',
              }}
            />
          </Box>

          {/* Настройки кнопки связи */}
          {showOrder && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                Настройки кнопки связи
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                <TextField
                  label="Текст кнопки"
                  value={orderButtonText || ''}
                  onChange={(e) => setOrderButtonText(e.target.value)}
                  placeholder="Заказать"
                  fullWidth
                  helperText="По умолчанию: Заказать"
                  sx={{
                    '& .MuiOutlinedInput-root': {
                      backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                    },
                  }}
                />
                <FormControl fullWidth>
                  <InputLabel>Тип связи</InputLabel>
                  <Select
                    value={orderType || ''}
                    onChange={(e) => setOrderType(e.target.value)}
                    label="Тип связи"
                    MenuProps={{ 
                      disableScrollLock: true,
                      PaperProps: {
                        style: {
                          maxHeight: 400,
                        },
                      },
                    }}
                    sx={{
                      '& .MuiOutlinedInput-root': {
                        backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                      },
                    }}
                  >
                    <MenuItem value="request">Оставить заявку</MenuItem>
                    <MenuItem value="contact">Связаться с нами</MenuItem>
                  </Select>
                </FormControl>
              </Box>

              {/* Настройки заявки - только для типа "request" */}
              {orderType === 'request' && (
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    Настройки заявки
                  </Typography>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={contactRequestName ?? true}
                          onChange={(e) => setContactRequestName(e.target.checked)}
                        />
                      }
                      label="Спрашивать имя"
                    />
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={contactRequestPhone ?? true}
                          onChange={(e) => setContactRequestPhone(e.target.checked)}
                        />
                      }
                      label="Спрашивать телефон"
                    />
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={contactRequestMessage ?? true}
                          onChange={(e) => setContactRequestMessage(e.target.checked)}
                        />
                      }
                      label="Спрашивать вопрос/сообщение"
                    />
                  </Box>
                  <Typography variant="caption" color="text.secondary" sx={{ mt: -1 }}>
                    Система автоматически получит ссылку на аккаунт пользователя в Telegram (tg://user?id=USER_ID)
                  </Typography>
                </Box>
              )}
              
              {/* Сообщение подтверждения - только для типа "contact" */}
              {orderType === 'contact' && (
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  Сообщение подтверждения
                </Typography>
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                  <TextField
                    select
                    label="Шаблон сообщения (тег)"
                    value={selectedOrderTag}
                    onChange={(e) => {
                      const tagId = e.target.value;
                      setSelectedOrderTag(tagId);
                      const found = tags.find((t) => t.id?.toString() === tagId);
                      if (found?.tag_value) {
                        setOrderConfirmationMessage(found.tag_value);
                      }
                    }}
                    helperText="Выберите ранее созданный тег или впишите вручную ниже"
                    fullWidth
                    sx={{
                      '& .MuiOutlinedInput-root': {
                        backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                      },
                    }}
                  >
                    <MenuItem value="">— Без шаблона —</MenuItem>
                    {tags.map((tag) => (
                      <MenuItem key={tag.id} value={tag.id?.toString() ?? ''}>
                        {tag.display_name || tag.tag_name || `Тег #${tag.id}`}
                      </MenuItem>
                    ))}
                  </TextField>
                </Box>

                {/* Текстовый редактор для сообщения подтверждения */}
                <Box>
                  <Typography variant="body2" sx={{ mb: 1, fontWeight: 600 }}>
                    Текст подтверждения
                  </Typography>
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
                      mb: 1,
                    }}
                  >
                    <Typography variant="body2" sx={{ mr: 1, fontWeight: 600 }}>
                      Формат:
                    </Typography>
                    {(['bold', 'italic', 'link'] as const).map((t) => (
                      <Button
                        key={t}
                        size="small"
                        variant="outlined"
                        onClick={() => {
                          const textarea = orderConfirmationMessageRef.current;
                          if (!textarea) return;
                          const start = textarea.selectionStart || 0;
                          const end = textarea.selectionEnd || 0;
                          const current = textarea.value || '';
                          const selected = current.slice(start, end) || '';
                          const [before, after] = getWrap('HTML', t);
                          const next = current.slice(0, start) + before + selected + after + current.slice(end);
                          const pos = start + before.length + selected.length;
                          textarea.value = next;
                          setOrderConfirmationMessage(next);
                          requestAnimationFrame(() => {
                            textarea.focus();
                            textarea.setSelectionRange(pos, pos);
                          });
                        }}
                      >
                        {t === 'bold' && 'Жирный'}
                        {t === 'italic' && 'Курсив'}
                        {t === 'link' && 'Ссылка'}
                      </Button>
                    ))}
                  </Box>
                  <TextField
                    label="Сообщение подтверждения"
                    value={orderConfirmationMessage || ''}
                    onChange={(e) => setOrderConfirmationMessage(e.target.value)}
                    fullWidth
                    multiline
                    minRows={4}
                    inputRef={orderConfirmationMessageRef}
                    placeholder="📞 <b>Связаться с нами</b>\n\nДля связи с вами администраторам потребуется доступ к вашему профилю Telegram.\n\nВы согласны поделиться ссылкой на ваш аккаунт?"
                    helperText="Сообщение, которое будет показано пользователю перед подтверждением. Используйте HTML-разметку для форматирования. Если не указано, будет использовано сообщение по умолчанию."
                    sx={{
                      '& .MuiOutlinedInput-root': {
                        backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                      },
                      '& .MuiOutlinedInput-inputMultiline': {
                        resize: 'vertical',
                        minHeight: 120,
                      },
                    }}
                  />
                </Box>
              </Box>
              )}

              {/* Сообщение после подтверждения - только для типа "contact" */}
              {orderType === 'contact' && (
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Typography variant="body2" sx={{ mb: 1, fontWeight: 600 }}>
                  Сообщение после подтверждения
                </Typography>
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                  <TextField
                    select
                    label="Шаблон сообщения (тег)"
                    value={selectedOrderThankYouTag}
                    onChange={(e) => {
                      const tagId = e.target.value;
                      setSelectedOrderThankYouTag(tagId);
                      const found = tags.find((t) => t.id?.toString() === tagId);
                      if (found?.tag_value) {
                        setOrderThankYouMessage(found.tag_value);
                      }
                    }}
                    helperText="Выберите ранее созданный тег или впишите вручную ниже"
                    fullWidth
                    sx={{
                      '& .MuiOutlinedInput-root': {
                        backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                      },
                    }}
                  >
                    <MenuItem value="">— Без шаблона —</MenuItem>
                    {tags.map((tag) => (
                      <MenuItem key={tag.id} value={tag.id?.toString() ?? ''}>
                        {tag.display_name || tag.tag_name || `Тег #${tag.id}`}
                      </MenuItem>
                    ))}
                  </TextField>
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
                    mb: 1,
                  }}
                >
                  <Typography variant="body2" sx={{ mr: 1, fontWeight: 600 }}>
                    Формат:
                  </Typography>
                  {(['bold', 'italic', 'link'] as const).map((t) => (
                    <Button
                      key={t}
                      size="small"
                      variant="outlined"
                      onClick={() => {
                        const textarea = orderThankYouMessageRef.current;
                        if (!textarea) return;
                        const start = textarea.selectionStart || 0;
                        const end = textarea.selectionEnd || 0;
                        const current = textarea.value || '';
                        const selected = current.slice(start, end) || '';
                        const [before, after] = getWrap('HTML', t);
                        const next = current.slice(0, start) + before + selected + after + current.slice(end);
                        const pos = start + before.length + selected.length;
                        textarea.value = next;
                        setOrderThankYouMessage(next);
                        requestAnimationFrame(() => {
                          textarea.focus();
                          textarea.setSelectionRange(pos, pos);
                        });
                      }}
                    >
                      {t === 'bold' && 'Жирный'}
                      {t === 'italic' && 'Курсив'}
                      {t === 'link' && 'Ссылка'}
                    </Button>
                  ))}
                </Box>
                <TextField
                  label="Сообщение после подтверждения"
                  value={orderThankYouMessage || ''}
                  onChange={(e) => setOrderThankYouMessage(e.target.value)}
                  fullWidth
                  multiline
                  minRows={4}
                  inputRef={orderThankYouMessageRef}
                  placeholder="✅ Спасибо!&#10;&#10;Мы получили вашу заявку. Администратор свяжется с вами в ближайшее время для уточнения деталей."
                  helperText="Сообщение, которое будет показано пользователю после нажатия кнопки ДА. Используйте HTML-разметку для форматирования. Если не указано, будет использовано сообщение по умолчанию."
                  sx={{
                    '& .MuiOutlinedInput-root': {
                      backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                    },
                    '& .MuiOutlinedInput-inputMultiline': {
                      resize: 'vertical',
                      minHeight: 120,
                    },
                  }}
                />
              </Box>
              )}
            </Box>
          )}

          {showContact && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <TextField
                label="Текст кнопки информации"
                value={contactButtonText}
                onChange={(e) => setContactButtonText(e.target.value)}
                fullWidth
                sx={{
                  '& .MuiOutlinedInput-root': {
                    backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                  },
                }}
              />

              {/* Информация для связи */}
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                    <TextField
                      select
                      label="Шаблон контакта (тег)"
                      value={selectedContactTag}
                      onChange={(e) => {
                        const tagId = e.target.value;
                        setSelectedContactTag(tagId);
                        const found = tags.find((t) => t.id?.toString() === tagId);
                        if (found?.tag_value) {
                          setContactInfo(found.tag_value);
                        }
                      }}
                      helperText="Выберите ранее созданный тег или впишите вручную ниже"
                      fullWidth
                      sx={{
                        '& .MuiOutlinedInput-root': {
                          backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                        },
                      }}
                    >
                      <MenuItem value="">— Без шаблона —</MenuItem>
                      {tags.map((tag) => (
                        <MenuItem key={tag.id} value={tag.id?.toString() ?? ''}>
                          {tag.display_name || tag.tag_name || `Тег #${tag.id}`}
                        </MenuItem>
                      ))}
                    </TextField>
                  </Box>

                  {/* Текстовый редактор для контактной информации */}
                  <Box>
                    <Typography variant="body2" sx={{ mb: 1, fontWeight: 600 }}>
                      Контактная информация
                    </Typography>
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
                        mb: 1,
                      }}
                    >
                      <Typography variant="body2" sx={{ mr: 1, fontWeight: 600 }}>
                        Формат:
                      </Typography>
                      {(['bold', 'italic', 'link'] as const).map((t) => (
                        <Button
                          key={t}
                          size="small"
                          variant="outlined"
                          onClick={() => {
                            const textarea = contactInfoRef.current;
                            if (!textarea) return;
                            const start = textarea.selectionStart || 0;
                            const end = textarea.selectionEnd || 0;
                            const current = textarea.value || '';
                            const selected = current.slice(start, end) || '';
                            const [before, after] = getWrap('HTML', t);
                            const next = current.slice(0, start) + before + selected + after + current.slice(end);
                            const pos = start + before.length + selected.length;
                            textarea.value = next;
                            setContactInfo(next);
                            requestAnimationFrame(() => {
                              textarea.focus();
                              textarea.setSelectionRange(pos, pos);
                            });
                          }}
                        >
                          {t === 'bold' && 'Жирный'}
                          {t === 'italic' && 'Курсив'}
                          {t === 'link' && 'Ссылка'}
                        </Button>
                      ))}
                    </Box>
                    <TextField
                      label="Контактные данные"
                      value={contactInfo}
                      onChange={(e) => setContactInfo(e.target.value)}
                      fullWidth
                      multiline
                      minRows={4}
                      inputRef={contactInfoRef}
                      placeholder="Введите контактную информацию:
• Телефон: +7 (999) 123-45-67
• Telegram: @your_username
• Email: your@email.com
• Сайт: https://yoursite.com"
                      sx={{
                        '& .MuiOutlinedInput-root': {
                          backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                        },
                        '& .MuiOutlinedInput-inputMultiline': {
                          resize: 'vertical',
                          minHeight: 120,
                        },
                      }}
                    />
                  </Box>
                </Box>
            </Box>
          )}

          {errors.save && (
            <Alert severity="error">{errors.save}</Alert>
          )}
        </Box>
      </DialogContent>

      <DialogActions sx={{ 
        borderTop: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        p: 2 
      }}>
        <Button onClick={onClose}>Отмена</Button>
        <Button
          variant="contained"
          onClick={handleUploadAll}
          disabled={uploading || mediaFiles.length === 0}
        >
          {uploading ? 'Загрузка...' : content ? 'Обновить' : 'Сохранить'}
        </Button>
      </DialogActions>

      {/* Inline модальное окно для разделов */}
      <SectionModal
        open={sectionModalOpen}
        onClose={() => {
          setSectionModalOpen(false);
          setEditingSection(null);
        }}
        onSave={handleSaveSection}
        section={editingSection}
      />

      {/* Inline модальное окно для категорий */}
      <CategoryModal
        open={categoryModalOpen}
        onClose={() => {
          setCategoryModalOpen(false);
          setEditingCategory(null);
        }}
        onSave={handleSaveCategory}
        category={editingCategory}
        section={localSections.find(s => s.id === sectionId) || null}
        sections={localSections}
        categories={localCategories}
      />
    </Dialog>
  );
};

export default MediaOnlyModal;

