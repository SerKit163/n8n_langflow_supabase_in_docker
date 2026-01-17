import React, { useState, useEffect, useRef, useMemo } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Button,
  Box,
  FormControlLabel,
  Switch,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Checkbox,
  Divider,
  CircularProgress,
  Alert,
  Card,
  CardContent,
  IconButton,
  Chip,
  LinearProgress,
} from '@mui/material';
import {
  Save,
  Close,
  Photo,
  VideoFile,
  Upload,
  Delete,
  Description,
  AudioFile,
  KeyboardVoice,
  Tag,
  Videocam,
  Add,
  Edit,
} from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { renderTextPreview } from '../utils/markdownRenderer';
import { apiService } from '../services/api';
import { Content, Section, Category, CreateContentRequest, UpdateContentRequest, Tag as TagType, CreateSectionRequest, UpdateSectionRequest, CreateCategoryRequest, UpdateCategoryRequest } from '../types';
import { buildCategoryTreeList, getCategoryPrefix } from '../utils/categoryTree';
import SectionModal from './SectionModal';
import CategoryModal from './CategoryModal';

interface ContentModalProps {
  open: boolean;
  onClose: () => void;
  onSave: (data: CreateContentRequest | UpdateContentRequest) => Promise<void>;
  content?: Content | null;
  sections: Section[];
  categories: Category[];
  loading?: boolean;
  onSectionsUpdate?: () => Promise<void>;
  onCategoriesUpdate?: () => Promise<void>;
}

const ContentModal: React.FC<ContentModalProps> = ({
  open,
  onClose,
  onSave,
  content,
  sections,
  categories,
  loading = false,
  onSectionsUpdate,
  onCategoriesUpdate,
}) => {
  const { isDarkMode } = useTheme();
  const textRef = useRef<HTMLTextAreaElement | null>(null);
  const contactInfoRef = useRef<HTMLTextAreaElement | null>(null);
  const orderConfirmationMessageRef = useRef<HTMLTextAreaElement | null>(null);
  const orderThankYouMessageRef = useRef<HTMLTextAreaElement | null>(null);
  const [formData, setFormData] = useState({
    title: '',
    text: '',
    section_id: 0,
    category_id: '',
    order_index: 1,
    is_active: true,
    photo_file_id: '',
    video_file_id: '',
    document_file_id: '',
    audio_file_id: '',
    voice_file_id: '',
    video_note_file_id: '',
    button_text: '',
    button_url: '',
    parse_mode: 'HTML',
    disable_web_page_preview: false,
    show_favorites_button: true,
    show_order_button: false,
    order_button_text: '',
    order_type: 'contact',
    order_confirmation_message: '',
    order_thank_you_message: '',
    show_contact_button: false,
    contact_button_text: '',
    contact_type: '',
    contact_info: '',
    contact_request_name: true,
    contact_request_phone: true,
    contact_request_message: true,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  
  // Состояние для загрузки файлов
  const [uploading, setUploading] = useState<Record<string, boolean>>({
    photo: false,
    video: false,
    document: false,
    audio: false,
    voice: false,
  });
  const [photoPreview, setPhotoPreview] = useState<string | null>(null);
  const [videoPreview, setVideoPreview] = useState<string | null>(null);
  const [documentPreview, setDocumentPreview] = useState<string | null>(null);
  const [audioPreview, setAudioPreview] = useState<string | null>(null);
  const [voicePreview, setVoicePreview] = useState<string | null>(null);
  const [waitingForVoiceId, setWaitingForVoiceId] = useState(false);
  const voiceCheckIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const [videoNotePreview, setVideoNotePreview] = useState<string | null>(null);
  const [waitingForVideoNoteId, setWaitingForVideoNoteId] = useState(false);
  const videoNoteCheckIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const [tags, setTags] = useState<TagType[]>([]);
  const [selectedContactTag, setSelectedContactTag] = useState<string>('');
  const [selectedOrderTag, setSelectedOrderTag] = useState<string>('');
  const [selectedOrderThankYouTag, setSelectedOrderThankYouTag] = useState<string>('');

  // Локальные списки для inline модальных окон
  const [localSections, setLocalSections] = useState<Section[]>(sections);
  const [localCategories, setLocalCategories] = useState<Category[]>(categories);
  
  // Обновляем локальные списки при изменении пропсов
  useEffect(() => {
    setLocalSections(sections);
    setLocalCategories(categories);
  }, [sections, categories]);

  // Состояние для inline модальных окон разделов и категорий
  const [sectionModalOpen, setSectionModalOpen] = useState(false);
  const [editingSection, setEditingSection] = useState<Section | null>(null);
  const [categoryModalOpen, setCategoryModalOpen] = useState(false);
  const [editingCategory, setEditingCategory] = useState<Category | null>(null);

  // Категории по выбранному разделу с иерархией
  const categoryTreeList = useMemo(() => {
    return buildCategoryTreeList(
      localCategories,
      formData.section_id ? Number(formData.section_id) : null
    );
  }, [localCategories, formData.section_id]);

  useEffect(() => {
    if (open) {
      apiService.getTags(true).then((res) => setTags(res.tags || [])).catch(() => {});
    }
  }, [open]);

  const renderPreview = () => {
    const text = formData.text || '';
    const parseMode = formData.parse_mode || 'HTML';
    const renderedHtml = renderTextPreview(text, parseMode);
    
    return (
      <Box 
        sx={{ 
          whiteSpace: 'pre-wrap',
          '& b': { fontWeight: 'bold' },
          '& i': { fontStyle: 'italic' },
          '& u': { textDecoration: 'underline' },
          '& s': { textDecoration: 'line-through' },
          '& code': { 
            fontFamily: 'monospace',
            backgroundColor: isDarkMode ? '#2c2c2c' : '#f5f5f5',
            padding: '2px 4px',
            borderRadius: '3px',
            fontSize: '0.9em',
          },
          '& a': {
            color: 'primary.main',
            textDecoration: 'none',
            '&:hover': {
              textDecoration: 'underline',
            },
          },
        }} 
        dangerouslySetInnerHTML={{ __html: renderedHtml }} 
      />
    );
  };

  const insertPlaceholder = (value: string) => {
    const textarea = textRef.current;
    if (!textarea) {
      insertAtCursor(value);
      return;
    }
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const next = current.slice(0, start) + value + current.slice(end);
    textarea.value = next;
    setFormData((prev) => ({ ...prev, text: next }));
    const pos = start + value.length;
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

  // Инициализация формы при открытии модального окна
  useEffect(() => {
    if (open) {
      if (content) {
        // Режим редактирования
        setFormData({
          title: content.title || '',
          text: content.text || '',
          section_id: content.section_id || 0,
          category_id: (content as any).category_id ? (content as any).category_id.toString() : '',
          order_index: content.order_index || 1,
          is_active: content.is_active,
          photo_file_id: content.photo_file_id || '',
          video_file_id: content.video_file_id || '',
          document_file_id: (content as any).document_file_id || '',
          audio_file_id: (content as any).audio_file_id || '',
          voice_file_id: (content as any).voice_file_id || '',
          video_note_file_id: (content as any).video_note_file_id || '',
          button_text: content.button_text || '',
          button_url: content.button_url || '',
          parse_mode: (content as any).parse_mode || 'HTML',
          disable_web_page_preview: !!(content as any).disable_web_page_preview,
          show_favorites_button: (content as any).show_favorites_button ?? true,
          show_order_button: (content as any).show_order_button ?? false,
          order_button_text: (content as any).order_button_text || '',
          order_type: (content as any).order_type || 'contact',
          order_confirmation_message: (content as any).order_confirmation_message || '',
          order_thank_you_message: (content as any).order_thank_you_message || '',
          show_contact_button: (content as any).show_contact_button ?? false,
          contact_button_text: (content as any).contact_button_text || '',
          contact_type: (content as any).contact_type || '',
          contact_info: (content as any).contact_info || '',
          contact_request_name: (content as any).contact_request_name ?? true,
          contact_request_phone: (content as any).contact_request_phone ?? true,
          contact_request_message: (content as any).contact_request_message ?? true,
        });
        setPhotoPreview(content.photo_file_id ? 'Фото загружено' : null);
        setVideoPreview(content.video_file_id ? 'Видео загружено' : null);
        setDocumentPreview((content as any).document_file_id ? 'Документ загружен' : null);
        setAudioPreview((content as any).audio_file_id ? 'Аудио загружено' : null);
        setVoicePreview((content as any).voice_file_id ? 'Голосовое загружено' : null);
      } else {
        // Режим создания
        setFormData({
          title: '',
          text: '',
          section_id: sections.length > 0 ? sections[0].id : 0,
          category_id: '',
          order_index: 1,
          is_active: true,
          photo_file_id: '',
          video_file_id: '',
          document_file_id: '',
          audio_file_id: '',
          voice_file_id: '',
          video_note_file_id: '',
          button_text: '',
          button_url: '',
          parse_mode: 'HTML',
          disable_web_page_preview: false,
          show_favorites_button: true,
          show_order_button: false,
          order_button_text: '',
          order_type: 'contact',
          order_confirmation_message: '',
          order_thank_you_message: '',
          show_contact_button: false,
          contact_button_text: '',
          contact_type: '',
          contact_info: '',
          contact_request_name: true,
          contact_request_phone: true,
          contact_request_message: true,
        });
        setPhotoPreview(null);
        setVideoPreview(null);
        setDocumentPreview(null);
        setAudioPreview(null);
        setVoicePreview(null);
        setVideoNotePreview(null);
      }
      setErrors({});
      setWaitingForVoiceId(false);
      if (voiceCheckIntervalRef.current) {
        clearInterval(voiceCheckIntervalRef.current);
        voiceCheckIntervalRef.current = null;
      }
    }
  }, [open, content, sections]);

  // Очистка интервала при закрытии модального окна
  useEffect(() => {
    return () => {
      if (voiceCheckIntervalRef.current) {
        clearInterval(voiceCheckIntervalRef.current);
      }
      if (videoNoteCheckIntervalRef.current) {
        clearInterval(videoNoteCheckIntervalRef.current);
      }
    };
  }, []);

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.title.trim()) {
      newErrors.title = 'Название контента обязательно';
    } else if (formData.title.length < 3) {
      newErrors.title = 'Название должно содержать минимум 3 символа';
    }

    const hasAnyMedia =
      !!formData.photo_file_id ||
      !!formData.video_file_id ||
      !!formData.document_file_id ||
      !!formData.audio_file_id ||
      !!formData.voice_file_id ||
      !!formData.video_note_file_id;

    if (!formData.text.trim() && !hasAnyMedia) {
      newErrors.text = 'Заполните текст или прикрепите медиа';
    } else if (formData.text.trim() && formData.text.length < 3) {
      newErrors.text = 'Текст должен содержать минимум 3 символа или прикрепите медиа';
    }

    if (formData.section_id === 0) {
      newErrors.section_id = 'Выберите раздел';
    }

    if (formData.order_index < 1) {
      newErrors.order_index = 'Порядок должен быть больше 0';
    }

    if (formData.button_url && !formData.button_url.startsWith('http')) {
      newErrors.button_url = 'URL должен начинаться с http/https';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validateForm()) {
      return;
    }

    setIsSubmitting(true);
    try {
      const payload = {
        ...formData,
        category_id: formData.category_id ? Number(formData.category_id) : undefined,
      };
      await onSave(payload);
      onClose();
    } catch (error) {
      console.error('Error saving content:', error);
    } finally {
      setIsSubmitting(false);
    }
  };

  // Обработчики для разделов
  const handleCreateSection = () => {
    setEditingSection(null);
    setSectionModalOpen(true);
  };

  const handleEditSection = () => {
    const selectedSection = localSections.find(s => s.id === formData.section_id);
    if (selectedSection) {
      setEditingSection(selectedSection);
      setSectionModalOpen(true);
    }
  };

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
      const errorMessage = error.detail || error.message || 'Ошибка сохранения раздела';
      alert(errorMessage);
      throw error;
    }
  };

  // Обработчики для категорий
  const handleCreateCategory = () => {
    setEditingCategory(null);
    setCategoryModalOpen(true);
  };

  const handleEditCategory = () => {
    const selectedCategory = localCategories.find(c => c.id === Number(formData.category_id));
    if (selectedCategory) {
      setEditingCategory(selectedCategory);
      setCategoryModalOpen(true);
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
      const errorMessage = error.detail || error.message || 'Ошибка сохранения категории';
      alert(errorMessage);
      throw error;
    }
  };

  const handleInputChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    // Очищаем ошибку для этого поля при изменении
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  const handleFileUpload = async (file: File, type: 'photo' | 'video' | 'document' | 'audio' | 'voice') => {
    if (!file) return;

    // Валидация размера файла (50MB)
    const maxSize = 50 * 1024 * 1024;
    if (file.size > maxSize) {
      setErrors(prev => ({
        ...prev,
        [type === 'photo' ? 'photo_file_id' : 'video_file_id']: 'Файл слишком большой. Максимальный размер: 50MB'
      }));
      return;
    }

    try {
      setUploading(prev => ({ ...prev, [type]: true }));

      // Загружаем файл через API (используем admin_id из сессии)
      const response = await apiService.uploadFile(file, type);
      
      if (response.success) {
        handleInputChange(
          `${type}_file_id`,
          response.file_id
        );
        
        // Создаем превью
        const reader = new FileReader();
        reader.onload = (e) => {
          const result = e.target?.result as string;
          if (type === 'photo') setPhotoPreview(result);
          if (type === 'video') setVideoPreview(result);
          if (type === 'document') setDocumentPreview(file.name);
          if (type === 'audio') setAudioPreview(file.name);
          if (type === 'voice') setVoicePreview(file.name);
        };
        reader.readAsDataURL(file);
        
        // Очищаем ошибки
        setErrors(prev => ({
          ...prev,
          [`${type}_file_id`]: ''
        }));
      }
    } catch (error) {
      console.error('Error uploading file:', error);
      setErrors(prev => ({
        ...prev,
        [`${type}_file_id`]: 'Ошибка загрузки файла'
      }));
    } finally {
      setUploading(prev => ({ ...prev, [type]: false }));
    }
  };

  const handleRemoveFile = (type: 'photo' | 'video' | 'document' | 'audio' | 'voice' | 'video_note') => {
    handleInputChange(`${type}_file_id`, '');
    if (type === 'photo') setPhotoPreview(null);
    if (type === 'video') setVideoPreview(null);
    if (type === 'document') setDocumentPreview(null);
    if (type === 'audio') setAudioPreview(null);
    if (type === 'voice') {
      setVoicePreview(null);
      setWaitingForVoiceId(false);
      if (voiceCheckIntervalRef.current) {
        clearInterval(voiceCheckIntervalRef.current);
        voiceCheckIntervalRef.current = null;
      }
    }
  };

  const handleGetVoiceId = async () => {
    try {
      setWaitingForVoiceId(true);
      setVoicePreview('⏳ Ожидаем голосовое сообщение...');
      
      await apiService.createPendingFileId('voice');
      
      // Запускаем проверку получения File ID
      let checkCount = 0;
      const maxChecks = 120; // 2 минуты (120 * 1 секунда)
      
      voiceCheckIntervalRef.current = setInterval(async () => {
        checkCount++;
        
        if (checkCount > maxChecks) {
          // Превышено время ожидания
          clearInterval(voiceCheckIntervalRef.current!);
          voiceCheckIntervalRef.current = null;
          setWaitingForVoiceId(false);
          setVoicePreview(null);
        setVideoNotePreview(null);
          handleInputChange('voice_file_id', '');
          alert('⏰ Время ожидания истекло. Попробуйте снова.');
          return;
        }
        
        try {
          const result = await apiService.getPendingFileId('voice');
          if (result.file_id) {
            clearInterval(voiceCheckIntervalRef.current!);
            voiceCheckIntervalRef.current = null;
            handleInputChange('voice_file_id', result.file_id);
            setVoicePreview(`Голосовое загружено (${result.file_id.substring(0, 8)}...)`);
            setWaitingForVoiceId(false);
            alert(`✅ Получен ID голосового сообщения: ${result.file_id}`);
          }
        } catch (error) {
          // Игнорируем ошибки при проверке
          console.log('Checking for voice ID...', checkCount);
        }
      }, 1000); // Проверяем каждую секунду
      
      alert('🎤 Ожидаем голосовое сообщение\n\nПроверьте Telegram - там должно прийти служебное сообщение.\nОтправьте голосовое сообщение боту, и File ID появится автоматически.\n\n⏰ Запрос действителен в течение 2 минут');
    } catch (error: any) {
      console.error('Error creating voice ID request:', error);
      setWaitingForVoiceId(false);
      setVoicePreview(null);
      alert(`❌ Ошибка: ${error.message || 'Не удалось создать запрос на получение File ID'}`);
    }
  };

  const handleGetVideoNoteId = async () => {
    try {
      setWaitingForVideoNoteId(true);
      setVideoNotePreview('⏳ Ожидаем видеосообщение...');
      
      await apiService.createPendingFileId('video_note');
      
      // Запускаем проверку получения File ID
      let checkCount = 0;
      const maxChecks = 120; // 2 минуты (120 * 1 секунда)
      
      videoNoteCheckIntervalRef.current = setInterval(async () => {
        checkCount++;
        
        if (checkCount > maxChecks) {
          // Превышено время ожидания
          clearInterval(videoNoteCheckIntervalRef.current!);
          videoNoteCheckIntervalRef.current = null;
          setWaitingForVideoNoteId(false);
          setVideoNotePreview(null);
          handleInputChange('video_note_file_id', '');
          alert('⏰ Время ожидания истекло. Попробуйте снова.');
          return;
        }
        
        try {
          const result = await apiService.getPendingFileId('video_note');
          if (result.file_id) {
            clearInterval(videoNoteCheckIntervalRef.current!);
            videoNoteCheckIntervalRef.current = null;
            handleInputChange('video_note_file_id', result.file_id);
            setVideoNotePreview(`Видеосообщение загружено (${result.file_id.substring(0, 8)}...)`);
            setWaitingForVideoNoteId(false);
            alert(`✅ Получен ID видеосообщения: ${result.file_id}`);
          }
        } catch (error) {
          // Игнорируем ошибки при проверке
          console.log('Checking for video note ID...', checkCount);
        }
      }, 1000); // Проверяем каждую секунду
      
      alert('📹 Ожидаем видеосообщение\n\nПроверьте Telegram - там должно прийти служебное сообщение.\nОтправьте видеосообщение боту, и File ID появится автоматически.\n\n⏰ Запрос действителен в течение 2 минут');
    } catch (error: any) {
      console.error('Error creating video note ID request:', error);
      setWaitingForVideoNoteId(false);
      setVideoNotePreview(null);
      alert(`❌ Ошибка: ${error.message || 'Не удалось создать запрос на получение File ID'}`);
    }
  };

  const insertAtCursor = (textToInsert: string) => {
    const textarea = textRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const next = current.slice(0, start) + textToInsert + current.slice(end);
    textarea.value = next;
    setFormData(prev => ({ ...prev, text: next }));
    // place cursor after inserted text
    const pos = start + textToInsert.length;
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

  const getWrap = (mode: string, type: 'bold' | 'italic' | 'underline' | 'strike' | 'code' | 'link') => {
    if (mode === 'HTML') {
      const map: Record<string, [string, string]> = {
        bold: ['<b>', '</b>'],
        italic: ['<i>', '</i>'],
        underline: ['<u>', '</u>'],
        strike: ['<s>', '</s>'],
        code: ['<code>', '</code>'],
        link: ['<a href="https://example.com">', '</a>'],
      };
      return map[type];
    }
    if (mode === 'Markdown') {
      const map: Record<string, [string, string]> = {
        bold: ['**', '**'],
        italic: ['*', '*'],
        underline: ['__', '__'],
        strike: ['~~', '~~'],
        code: ['`', '`'],
        link: ['[', '](https://example.com)'],
      };
      return map[type];
    }
    if (mode === 'MarkdownV2') {
      const map: Record<string, [string, string]> = {
        bold: ['*', '*'],
        italic: ['_', '_'],
        underline: ['__', '__'],
        strike: ['~', '~'],
        code: ['`', '`'],
        link: ['[', '](https://example.com)'],
      };
      return map[type];
    }
    return ['', ''];
  };

  const wrapSelection = (type: 'bold' | 'italic' | 'underline' | 'strike' | 'code' | 'link') => {
    const textarea = textRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart || 0;
    const end = textarea.selectionEnd || 0;
    const current = textarea.value || '';
    const selected = current.slice(start, end) || '';
    const [before, after] = getWrap(formData.parse_mode, type);
    const next = current.slice(0, start) + before + selected + after + current.slice(end);
    const pos = start + before.length + selected.length;
    textarea.value = next;
    setFormData(prev => ({ ...prev, text: next }));
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(pos, pos);
    });
  };

  const renderFormattingHelper = () => (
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
      }}
    >
      <Typography variant="body2" sx={{ mr: 1, fontWeight: 600 }}>
        Формат:
      </Typography>
      {(['bold', 'italic', 'underline', 'strike', 'code', 'link'] as const).map((t) => (
        <Button
          key={t}
          size="small"
          variant="outlined"
          onClick={() => wrapSelection(t)}
        >
          {t === 'bold' && 'Жирный'}
          {t === 'italic' && 'Курсив'}
          {t === 'underline' && 'Подчеркнутый'}
          {t === 'strike' && 'Зачеркнутый'}
          {t === 'code' && 'Код'}
          {t === 'link' && 'Ссылка'}
        </Button>
      ))}

          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mt: 1 }}>
            <Typography variant="body2" sx={{ fontWeight: 600, mr: 1 }}>
              Переменные:
            </Typography>
            {['{first_name}', '{last_name}', '{username}', '{full_name}'].map((v) => (
              <Chip
                key={v}
                label={v}
                size="small"
                onClick={() => insertPlaceholder(v)}
                clickable
              />
            ))}
            {tags
              .filter((t) => t.is_active !== false)
              .map((t) => (
                <Chip
                  key={t.id}
                  label={t.display_name || t.tag_name}
                  size="small"
                  onClick={() => insertPlaceholder(t.tag_value || '')}
                  clickable
                />
              ))}
          </Box>
    </Box>
  );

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
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          {content ? 'Редактировать контент' : 'Создать контент'}
        </Typography>
      </DialogTitle>

      <DialogContent sx={{ pt: 3 }}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          {/* Название контента */}
          <TextField
            label="Название контента"
            value={formData.title}
            onChange={(e) => handleInputChange('title', e.target.value)}
            error={!!errors.title}
            helperText={errors.title}
            fullWidth
            required
            variant="outlined"
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          />

          {/* Текст контента */}
          <TextField
            label="Текст контента"
            value={formData.text}
            onChange={(e) => handleInputChange('text', e.target.value)}
            error={!!errors.text}
            helperText={errors.text}
            fullWidth
            multiline
            rows={4}
            required
            inputRef={textRef}
            variant="outlined"
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
              '& .MuiOutlinedInput-inputMultiline': {
                resize: 'vertical',
                minHeight: 160,
              },
            }}
          />

          {renderFormattingHelper()}

          {/* Режим форматирования и предпросмотр ссылок */}
          <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
            <FormControl fullWidth>
              <InputLabel>Режим форматирования</InputLabel>
              <Select
                value={formData.parse_mode}
                label="Режим форматирования"
                onChange={(e) => handleInputChange('parse_mode', e.target.value)}
                MenuProps={{ 
                  disableScrollLock: true,
                  PaperProps: {
                    style: {
                      maxHeight: 400,
                    },
                  },
                }}
              >
                <MenuItem value="HTML">HTML</MenuItem>
                <MenuItem value="Markdown">Markdown</MenuItem>
                <MenuItem value="MarkdownV2">MarkdownV2</MenuItem>
                <MenuItem value="">Без форматирования</MenuItem>
              </Select>
            </FormControl>
            <FormControlLabel
              control={
                <Switch
                  checked={formData.disable_web_page_preview}
                  onChange={(e) => handleInputChange('disable_web_page_preview', e.target.checked)}
                />
              }
              label="Отключить предпросмотр ссылок"
            />
          </Box>

          {/* Раздел */}
          <Box>
          <FormControl fullWidth error={!!errors.section_id}>
            <InputLabel>Раздел</InputLabel>
            <Select
              value={formData.section_id}
                onChange={(e) => {
                  handleInputChange('section_id', e.target.value);
                  handleInputChange('category_id', '');
                }}
              label="Раздел"
                MenuProps={{ disableScrollLock: true }}
            >
                {localSections.map(section => (
                <MenuItem key={section.id} value={section.id}>
                  {section.title}
                </MenuItem>
              ))}
            </Select>
            {errors.section_id && (
              <Typography variant="caption" color="error" sx={{ mt: 1, ml: 2 }}>
                {errors.section_id}
              </Typography>
            )}
          </FormControl>
            <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
              <IconButton
                size="small"
                onClick={handleCreateSection}
                color="primary"
                sx={{ border: `1px solid ${isDarkMode ? '#555' : '#ddd'}` }}
              >
                <Add fontSize="small" />
              </IconButton>
              {formData.section_id > 0 && (
                <IconButton
                  size="small"
                  onClick={handleEditSection}
                  color="primary"
                  sx={{ border: `1px solid ${isDarkMode ? '#555' : '#ddd'}` }}
                >
                  <Edit fontSize="small" />
                </IconButton>
              )}
            </Box>
          </Box>

          {/* Категория */}
          <Box>
            <FormControl fullWidth>
              <InputLabel>Категория</InputLabel>
              <Select
                value={formData.category_id}
                onChange={(e) => handleInputChange('category_id', e.target.value)}
                label="Категория"
                disabled={!formData.section_id}
                MenuProps={{ disableScrollLock: true }}
              >
                <MenuItem value="">
                  <em>Без категории</em>
                </MenuItem>
                {categoryTreeList.map(({ category, level, path }) => (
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
            <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
              <IconButton
                size="small"
                onClick={handleCreateCategory}
                color="primary"
                disabled={!formData.section_id}
                sx={{ border: `1px solid ${isDarkMode ? '#555' : '#ddd'}` }}
              >
                <Add fontSize="small" />
              </IconButton>
              {formData.category_id && (
                <IconButton
                  size="small"
                  onClick={handleEditCategory}
                  color="primary"
                  sx={{ border: `1px solid ${isDarkMode ? '#555' : '#ddd'}` }}
                >
                  <Edit fontSize="small" />
                </IconButton>
              )}
            </Box>
          </Box>

          {/* Порядок */}
          <TextField
            label="Порядок отображения"
            type="number"
            value={formData.order_index}
            onChange={(e) => handleInputChange('order_index', parseInt(e.target.value) || 1)}
            error={!!errors.order_index}
            helperText={errors.order_index || 'Число для сортировки контента'}
            fullWidth
            variant="outlined"
            inputProps={{ min: 1 }}
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          />

          {/* Загрузка фото */}
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Фото
            </Typography>
            <Card
              sx={{
                border: `2px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                backgroundColor: isDarkMode ? '#1a1a1a' : '#f8f9fa',
              }}
            >
              <CardContent>
                {photoPreview ? (
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <Photo color="primary" />
                    <Typography variant="body2" sx={{ flexGrow: 1 }}>
                      {typeof photoPreview === 'string' && photoPreview.startsWith('data:') 
                        ? 'Фото загружено' 
                        : photoPreview}
                    </Typography>
                    <IconButton
                      size="small"
                      onClick={() => handleRemoveFile('photo')}
                      color="error"
                    >
                      <Delete />
                    </IconButton>
                  </Box>
                ) : (
                  <Box sx={{ textAlign: 'center' }}>
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload(file, 'photo');
                      }}
                      style={{ display: 'none' }}
                      id="photo-upload"
                    />
                    <label htmlFor="photo-upload">
                      <Button
                        component="span"
                        startIcon={<Upload />}
                        variant="outlined"
                        disabled={uploading.photo}
                      >
                        {uploading.photo ? 'Загрузка...' : 'Загрузить фото'}
                      </Button>
                    </label>
                    {uploading.photo && (
                      <LinearProgress sx={{ mt: 1 }} />
                    )}
                  </Box>
                )}
                {errors.photo_file_id && (
                  <Typography variant="caption" color="error" sx={{ mt: 1, display: 'block' }}>
                    {errors.photo_file_id}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Box>

          {/* Загрузка видео */}
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Видео
            </Typography>
            <Card
              sx={{
                border: `2px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                backgroundColor: isDarkMode ? '#1a1a1a' : '#f8f9fa',
              }}
            >
              <CardContent>
                {videoPreview ? (
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <VideoFile color="secondary" />
                    <Typography variant="body2" sx={{ flexGrow: 1 }}>
                      {typeof videoPreview === 'string' && videoPreview.startsWith('data:') 
                        ? 'Видео загружено' 
                        : videoPreview}
                    </Typography>
                    <IconButton
                      size="small"
                      onClick={() => handleRemoveFile('video')}
                      color="error"
                    >
                      <Delete />
                    </IconButton>
                  </Box>
                ) : (
                  <Box sx={{ textAlign: 'center' }}>
                    <input
                      type="file"
                      accept="video/*"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload(file, 'video');
                      }}
                      style={{ display: 'none' }}
                      id="video-upload"
                    />
                    <label htmlFor="video-upload">
                      <Button
                        component="span"
                        startIcon={<Upload />}
                        variant="outlined"
                        disabled={uploading.video}
                      >
                        {uploading.video ? 'Загрузка...' : 'Загрузить видео'}
                      </Button>
                    </label>
                    {uploading.video && (
                      <LinearProgress sx={{ mt: 1 }} />
                    )}
                  </Box>
                )}
                {errors.video_file_id && (
                  <Typography variant="caption" color="error" sx={{ mt: 1, display: 'block' }}>
                    {errors.video_file_id}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Box>

          {/* Документ */}
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Документ
            </Typography>
            <Card
              sx={{
                border: `2px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                backgroundColor: isDarkMode ? '#1a1a1a' : '#f8f9fa',
              }}
            >
              <CardContent>
                {documentPreview ? (
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <Description color="secondary" />
                    <Typography variant="body2" sx={{ flexGrow: 1 }}>
                      {documentPreview}
                    </Typography>
                    <IconButton
                      size="small"
                      onClick={() => handleRemoveFile('document')}
                      color="error"
                    >
                      <Delete />
                    </IconButton>
                  </Box>
                ) : (
                  <Box sx={{ textAlign: 'center' }}>
                    <input
                      type="file"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload(file, 'document');
                      }}
                      style={{ display: 'none' }}
                      id="document-upload"
                    />
                    <label htmlFor="document-upload">
                      <Button
                        component="span"
                        startIcon={<Upload />}
                        variant="outlined"
                        disabled={uploading.document}
                      >
                        {uploading.document ? 'Загрузка...' : 'Загрузить документ'}
                      </Button>
                    </label>
                    {uploading.document && <LinearProgress sx={{ mt: 1 }} />}
                  </Box>
                )}
                {errors.document_file_id && (
                  <Typography variant="caption" color="error" sx={{ mt: 1, display: 'block' }}>
                    {errors.document_file_id}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Box>

          {/* Аудио */}
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Аудио
            </Typography>
            <Card
              sx={{
                border: `2px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                backgroundColor: isDarkMode ? '#1a1a1a' : '#f8f9fa',
              }}
            >
              <CardContent>
                {audioPreview ? (
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <AudioFile color="info" />
                    <Typography variant="body2" sx={{ flexGrow: 1 }}>
                      {audioPreview}
                    </Typography>
                    <IconButton
                      size="small"
                      onClick={() => handleRemoveFile('audio')}
                      color="error"
                    >
                      <Delete />
                    </IconButton>
                  </Box>
                ) : (
                  <Box sx={{ textAlign: 'center' }}>
                    <input
                      type="file"
                      accept="audio/*"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload(file, 'audio');
                      }}
                      style={{ display: 'none' }}
                      id="audio-upload"
                    />
                    <label htmlFor="audio-upload">
                      <Button
                        component="span"
                        startIcon={<Upload />}
                        variant="outlined"
                        disabled={uploading.audio}
                      >
                        {uploading.audio ? 'Загрузка...' : 'Загрузить аудио'}
                      </Button>
                    </label>
                    {uploading.audio && <LinearProgress sx={{ mt: 1 }} />}
                  </Box>
                )}
                {errors.audio_file_id && (
                  <Typography variant="caption" color="error" sx={{ mt: 1, display: 'block' }}>
                    {errors.audio_file_id}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Box>

          {/* Голосовое */}
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Голосовое
            </Typography>
            <Card
              sx={{
                border: `2px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                backgroundColor: isDarkMode ? '#1a1a1a' : '#f8f9fa',
              }}
            >
              <CardContent>
                {voicePreview ? (
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <KeyboardVoice color="primary" />
                    <Typography variant="body2" sx={{ flexGrow: 1 }}>
                      {voicePreview}
                    </Typography>
                    <IconButton
                      size="small"
                      onClick={() => handleRemoveFile('voice')}
                      color="error"
                    >
                      <Delete />
                    </IconButton>
                  </Box>
                ) : (
                  <Box sx={{ textAlign: 'center', display: 'flex', flexDirection: 'column', gap: 2 }}>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      Голосовые сообщения можно получить только через Telegram
                    </Typography>
                    <Button
                      startIcon={<KeyboardVoice />}
                      variant="outlined"
                      onClick={handleGetVoiceId}
                      disabled={waitingForVoiceId}
                      color="secondary"
                    >
                      {waitingForVoiceId ? 'Ожидаем голосовое сообщение...' : 'Получить File ID через Telegram'}
                    </Button>
                    {waitingForVoiceId && (
                      <Typography variant="caption" color="info.main" sx={{ mt: 1 }}>
                        ⏳ Отправьте голосовое сообщение боту в Telegram
                      </Typography>
                    )}
                  </Box>
                )}
                {errors.voice_file_id && (
                  <Typography variant="caption" color="error" sx={{ mt: 1, display: 'block' }}>
                    {errors.voice_file_id}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Box>

          {/* Видеосообщение */}
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Видеосообщение
            </Typography>
            <Card
              sx={{
                border: `2px dashed ${isDarkMode ? '#404040' : '#e0e0e0'}`,
                backgroundColor: isDarkMode ? '#1a1a1a' : '#f8f9fa',
              }}
            >
              <CardContent>
                {videoNotePreview ? (
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <Videocam color="primary" />
                    <Typography variant="body2" sx={{ flexGrow: 1 }}>
                      {videoNotePreview}
                    </Typography>
                    <IconButton
                      size="small"
                      onClick={() => handleRemoveFile('video_note')}
                      color="error"
                    >
                      <Delete />
                    </IconButton>
                  </Box>
                ) : (
                  <Box sx={{ textAlign: 'center', display: 'flex', flexDirection: 'column', gap: 2 }}>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      Видеосообщения можно получить только через Telegram
                    </Typography>
                    <Button
                      startIcon={<Videocam />}
                      variant="outlined"
                      onClick={handleGetVideoNoteId}
                      disabled={waitingForVideoNoteId}
                      color="secondary"
                    >
                      {waitingForVideoNoteId ? 'Ожидаем видеосообщение...' : 'Получить File ID через Telegram'}
                    </Button>
                    {waitingForVideoNoteId && (
                      <Typography variant="caption" color="info.main" sx={{ mt: 1 }}>
                        ⏳ Отправьте видеосообщение боту в Telegram
                      </Typography>
                    )}
                  </Box>
                )}
                {errors.video_note_file_id && (
                  <Typography variant="caption" color="error" sx={{ mt: 1, display: 'block' }}>
                    {errors.video_note_file_id}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Box>

          {/* Предпросмотр */}
          <Card
            sx={{
              backgroundColor: isDarkMode ? '#161616' : '#f7f7f7',
              border: `1px solid ${isDarkMode ? '#333' : '#ddd'}`,
            }}
          >
            <CardContent>
              <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>
                Предпросмотр
              </Typography>
              {renderPreview()}
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mt: 1 }}>
                {formData.photo_file_id && <Chip size="small" label={`Фото: ${formData.photo_file_id}`} />}
                {formData.video_file_id && <Chip size="small" label={`Видео: ${formData.video_file_id}`} />}
                {formData.document_file_id && <Chip size="small" label={`Документ: ${formData.document_file_id}`} />}
                {formData.audio_file_id && <Chip size="small" label={`Аудио: ${formData.audio_file_id}`} />}
                {formData.voice_file_id && <Chip size="small" label={`Голосовое: ${formData.voice_file_id}`} />}
                {formData.video_note_file_id && <Chip size="small" label={`Видеосообщение: ${formData.video_note_file_id}`} />}
              </Box>
            </CardContent>
          </Card>

          {/* Статус активности */}
          <FormControlLabel
            control={
              <Switch
                checked={formData.is_active}
                onChange={(e) => handleInputChange('is_active', e.target.checked)}
                color="primary"
              />
            }
            label={
              <Box>
                <Typography variant="body2" sx={{ fontWeight: 500 }}>
                  Активный контент
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {formData.is_active 
                    ? 'Контент будет отображаться пользователям' 
                    : 'Контент будет скрыт от пользователей'
                  }
                </Typography>
              </Box>
            }
            sx={{ alignSelf: 'flex-start' }}
          />

          {/* Кнопка действия */}
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            Кнопка действия
          </Typography>
          <TextField
            label="Текст кнопки"
            value={formData.button_text}
            onChange={(e) => handleInputChange('button_text', e.target.value)}
            fullWidth
            sx={{ mb: 2 }}
          />
          <TextField
            label="URL ссылка"
            value={formData.button_url}
            onChange={(e) => handleInputChange('button_url', e.target.value)}
            error={!!errors.button_url}
            helperText={errors.button_url}
            fullWidth
            sx={{ mb: 2 }}
          />

          {/* Флаги отображения */}
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
            <FormControlLabel
              control={
                <Switch
                  checked={formData.show_favorites_button}
                  onChange={(e) => handleInputChange('show_favorites_button', e.target.checked)}
                />
              }
              label="Показывать кнопку избранного"
            />
            <FormControlLabel
              control={
                <Switch
                  checked={formData.show_contact_button}
                  onChange={(e) => handleInputChange('show_contact_button', e.target.checked)}
                />
              }
              label="Кнопка информации"
            />
            <FormControlLabel
              control={
                <Switch
                  checked={formData.show_order_button ?? false}
                  onChange={(e) => handleInputChange('show_order_button', e.target.checked)}
                />
              }
              label="Кнопка связи"
            />
          </Box>

          {formData.show_contact_button && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <TextField
                label="Текст кнопки информации"
                value={formData.contact_button_text}
                onChange={(e) => handleInputChange('contact_button_text', e.target.value)}
                fullWidth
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
                          handleInputChange('contact_info', found.tag_value);
                        }
                      }}
                      helperText="Выберите ранее созданный тег или впишите вручную ниже"
                      fullWidth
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
                            const [before, after] = getWrap(formData.parse_mode || 'HTML', t);
                            const next = current.slice(0, start) + before + selected + after + current.slice(end);
                            const pos = start + before.length + selected.length;
                            textarea.value = next;
                            handleInputChange('contact_info', next);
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
                      value={formData.contact_info}
                      onChange={(e) => handleInputChange('contact_info', e.target.value)}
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

          {/* Настройки кнопки связи */}
          {formData.show_order_button && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 2 }}>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                Настройки кнопки связи
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                <TextField
                  label="Текст кнопки"
                  value={formData.order_button_text || ''}
                  onChange={(e) => handleInputChange('order_button_text', e.target.value)}
                  placeholder="Заказать"
                  fullWidth
                  helperText="По умолчанию: Заказать"
                />
                <FormControl fullWidth>
                  <InputLabel>Тип связи</InputLabel>
                  <Select
                    value={formData.order_type || ''}
                    onChange={(e) => handleInputChange('order_type', e.target.value)}
                    label="Тип связи"
                    MenuProps={{ 
                      disableScrollLock: true,
                      PaperProps: {
                        style: {
                          maxHeight: 400,
                        },
                      },
                    }}
                  >
                    <MenuItem value="request">Оставить заявку</MenuItem>
                    <MenuItem value="contact">Связаться с нами</MenuItem>
                  </Select>
                </FormControl>
              </Box>

              {/* Настройки заявки - только для типа "request" */}
              {formData.order_type === 'request' && (
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    Настройки заявки
                  </Typography>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={formData.contact_request_name ?? true}
                          onChange={(e) => handleInputChange('contact_request_name', e.target.checked)}
                        />
                      }
                      label="Спрашивать имя"
                    />
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={formData.contact_request_phone ?? true}
                          onChange={(e) => handleInputChange('contact_request_phone', e.target.checked)}
                        />
                      }
                      label="Спрашивать телефон"
                    />
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={formData.contact_request_message ?? true}
                          onChange={(e) => handleInputChange('contact_request_message', e.target.checked)}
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
              {formData.order_type === 'contact' && (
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
                        handleInputChange('order_confirmation_message', found.tag_value);
                      }
                    }}
                    helperText="Выберите ранее созданный тег или впишите вручную ниже"
                    fullWidth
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
                          const [before, after] = getWrap(formData.parse_mode || 'HTML', t);
                          const next = current.slice(0, start) + before + selected + after + current.slice(end);
                          const pos = start + before.length + selected.length;
                          textarea.value = next;
                          handleInputChange('order_confirmation_message', next);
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
                    value={formData.order_confirmation_message || ''}
                    onChange={(e) => handleInputChange('order_confirmation_message', e.target.value)}
                    fullWidth
                    multiline
                    minRows={4}
                    inputRef={orderConfirmationMessageRef}
                    placeholder="📞 <b>Связаться с нами</b>\n\nДля связи с вами администраторам потребуется доступ к вашему профилю Telegram.\n\nВы согласны поделиться ссылкой на ваш аккаунт?"
                    helperText="Сообщение, которое будет показано пользователю перед подтверждением. Используйте HTML-разметку для форматирования. Если не указано, будет использовано сообщение по умолчанию."
                    sx={{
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
              {formData.order_type === 'contact' && (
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
                        handleInputChange('order_thank_you_message', found.tag_value);
                      }
                    }}
                    helperText="Выберите ранее созданный тег или впишите вручную ниже"
                    fullWidth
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
                        const [before, after] = getWrap(formData.parse_mode || 'HTML', t);
                        const next = current.slice(0, start) + before + selected + after + current.slice(end);
                        const pos = start + before.length + selected.length;
                        textarea.value = next;
                        handleInputChange('order_thank_you_message', next);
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
                  value={formData.order_thank_you_message || ''}
                  onChange={(e) => handleInputChange('order_thank_you_message', e.target.value)}
                  fullWidth
                  multiline
                  minRows={4}
                  inputRef={orderThankYouMessageRef}
                  placeholder="✅ Спасибо!&#10;&#10;Мы получили вашу заявку. Администратор свяжется с вами в ближайшее время для уточнения деталей."
                  helperText="Сообщение, которое будет показано пользователю после нажатия кнопки ДА. Используйте HTML-разметку для форматирования. Если не указано, будет использовано сообщение по умолчанию."
                  sx={{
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
        </Box>
      </DialogContent>

      <DialogActions sx={{ 
        borderTop: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        p: 3,
        gap: 1 
      }}>
        <Button
          onClick={onClose}
          disabled={
            isSubmitting ||
            uploading.photo ||
            uploading.video ||
            uploading.document ||
            uploading.audio ||
            uploading.voice
          }
          startIcon={<Close />}
          sx={{ color: 'text.secondary' }}
        >
          Отмена
        </Button>
        <Button
          onClick={handleSubmit}
          variant="contained"
          disabled={
            isSubmitting ||
            uploading.photo ||
            uploading.video ||
            uploading.document ||
            uploading.audio ||
            uploading.voice
          }
          startIcon={isSubmitting ? <CircularProgress size={16} /> : <Save />}
          sx={{ minWidth: 120 }}
        >
          {isSubmitting ? 'Сохранение...' : content ? 'Обновить' : 'Создать'}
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
        section={localSections.find(s => s.id === formData.section_id) || null}
        sections={localSections}
        categories={localCategories}
      />
    </Dialog>
  );
};

export default ContentModal;
