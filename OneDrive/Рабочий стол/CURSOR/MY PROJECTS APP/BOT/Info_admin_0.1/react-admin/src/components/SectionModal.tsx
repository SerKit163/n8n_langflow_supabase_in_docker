import React, { useState, useEffect } from 'react';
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
  Alert,
  CircularProgress,
  Popover,
  IconButton,
} from '@mui/material';
import { Save, Close, EmojiEmotions } from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { Section, CreateSectionRequest, UpdateSectionRequest } from '../types';

interface SectionModalProps {
  open: boolean;
  onClose: () => void;
  onSave: (data: CreateSectionRequest | UpdateSectionRequest) => Promise<void>;
  section?: Section | null;
  loading?: boolean;
}

const SectionModal: React.FC<SectionModalProps> = ({
  open,
  onClose,
  onSave,
  section,
  loading = false,
}) => {
  const { isDarkMode } = useTheme();
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    emoji: '',
    order_index: 1,
    is_active: true,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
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

  // Инициализация формы при открытии модального окна
  useEffect(() => {
    if (open) {
      if (section) {
        // Режим редактирования
        setFormData({
          title: section.title || '',
          description: section.description || '',
          emoji: section.emoji || '',
          order_index: section.order_index || 1,
          is_active: section.is_active,
        });
      } else {
        // Режим создания
        setFormData({
          title: '',
          description: '',
          emoji: '',
          order_index: 1,
          is_active: true,
        });
      }
      setErrors({});
    }
  }, [open, section]);

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.title.trim()) {
      newErrors.title = 'Название раздела обязательно';
    } else if (formData.title.length < 3) {
      newErrors.title = 'Название должно содержать минимум 3 символа';
    }

    if (formData.description && formData.description.length > 500) {
      newErrors.description = 'Описание не должно превышать 500 символов';
    }

    if (formData.emoji && formData.emoji.length > 10) {
      newErrors.emoji = 'Эмодзи не должно превышать 10 символов';
    }

    if (formData.order_index < 1) {
      newErrors.order_index = 'Порядок должен быть больше 0';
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
      await onSave(formData);
      onClose();
    } catch (error) {
      console.error('Error saving section:', error);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleInputChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    // Очищаем ошибку для этого поля при изменении
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="sm"
      fullWidth
      PaperProps={{
        sx: {
          backgroundColor: isDarkMode ? '#2c2c2c' : '#ffffff',
          border: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        },
      }}
    >
      <DialogTitle sx={{ 
        borderBottom: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        pb: 2 
      }}>
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          {section ? 'Редактировать раздел' : 'Создать раздел'}
        </Typography>
      </DialogTitle>

      <DialogContent sx={{ pt: 3 }}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          {/* Название раздела */}
          <TextField
            label="Название раздела"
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

          {/* Описание */}
          <TextField
            label="Описание"
            value={formData.description}
            onChange={(e) => handleInputChange('description', e.target.value)}
            error={!!errors.description}
            helperText={errors.description || 'Необязательное поле'}
            fullWidth
            multiline
            rows={3}
            variant="outlined"
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          />

          {/* Эмодзи */}
          <TextField
            label="Эмодзи"
            value={formData.emoji}
            onChange={(e) => handleInputChange('emoji', e.target.value)}
            error={!!errors.emoji}
            helperText={errors.emoji || 'Необязательное поле, например: 📁'}
            fullWidth
            variant="outlined"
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
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          />

          {/* Порядок */}
          <TextField
            label="Порядок отображения"
            type="number"
            value={formData.order_index}
            onChange={(e) => handleInputChange('order_index', parseInt(e.target.value) || 1)}
            error={!!errors.order_index}
            helperText={errors.order_index || 'Число для сортировки разделов'}
            fullWidth
            variant="outlined"
            inputProps={{ min: 1 }}
            sx={{
              '& .MuiOutlinedInput-root': {
                backgroundColor: isDarkMode ? '#1a1a1a' : '#ffffff',
              },
            }}
          />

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
                  Активный раздел
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {formData.is_active 
                    ? 'Раздел будет отображаться пользователям' 
                    : 'Раздел будет скрыт от пользователей'
                  }
                </Typography>
              </Box>
            }
            sx={{ alignSelf: 'flex-start' }}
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
                    handleInputChange('emoji', emoji);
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

      <DialogActions sx={{ 
        borderTop: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`,
        p: 3,
        gap: 1 
      }}>
        <Button
          onClick={onClose}
          disabled={isSubmitting}
          startIcon={<Close />}
          sx={{ color: 'text.secondary' }}
        >
          Отмена
        </Button>
        <Button
          onClick={handleSubmit}
          variant="contained"
          disabled={isSubmitting}
          startIcon={isSubmitting ? <CircularProgress size={16} /> : <Save />}
          sx={{ minWidth: 120 }}
        >
          {isSubmitting ? 'Сохранение...' : section ? 'Обновить' : 'Создать'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default SectionModal;
