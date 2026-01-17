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
  FormControl,
  InputLabel,
  Select,
  MenuItem,
} from '@mui/material';
import { Save, Close, EmojiEmotions } from '@mui/icons-material';
import { useTheme } from '../context/ThemeContext';
import { Category, Section, CreateCategoryRequest, UpdateCategoryRequest } from '../types';
import { buildCategoryTreeList, getCategoryPrefix } from '../utils/categoryTree';

interface CategoryModalProps {
  open: boolean;
  onClose: () => void;
  onSave: (data: CreateCategoryRequest | UpdateCategoryRequest) => Promise<void>;
  category?: Category | null;
  section?: Section | null;
  sections?: Section[];
  categories?: Category[];
  loading?: boolean;
}

const CategoryModal: React.FC<CategoryModalProps> = ({
  open,
  onClose,
  onSave,
  category,
  section,
  sections = [],
  categories = [],
  loading = false,
}) => {
  const { isDarkMode } = useTheme();
  const [formData, setFormData] = useState({
    section_id: '',
    title: '',
    emoji: '',
    description: '',
    parent_id: '',
    is_active: true,
    order_index: 0,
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

  useEffect(() => {
    if (open) {
      if (category) {
        setFormData({
          section_id: (category as any).section_id?.toString() || '',
          title: category.title,
          emoji: category.emoji || '',
          description: category.description || '',
          parent_id: (category as any).parent_id?.toString() || '',
          is_active: category.is_active,
          order_index: category.order_index,
        });
      } else {
        setFormData({
          section_id: section?.id?.toString() || '',
          title: '',
          emoji: '',
          description: '',
          parent_id: '',
          is_active: true,
          order_index: 0,
        });
      }
      setErrors({});
    }
  }, [open, category, section]);

  const validateForm = () => {
    const newErrors: Record<string, string> = {};
    
    if (!formData.title.trim()) {
      newErrors.title = 'Название обязательно';
    }
    
    if (!formData.section_id) {
      newErrors.section_id = 'Раздел обязателен';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validateForm()) return;
    
    setIsSubmitting(true);
    try {
      const data: CreateCategoryRequest | UpdateCategoryRequest = {
        section_id: parseInt(formData.section_id),
        title: formData.title.trim(),
        emoji: formData.emoji || undefined,
        description: formData.description || undefined,
        parent_id: formData.parent_id ? parseInt(formData.parent_id) : undefined,
        is_active: formData.is_active,
        order_index: formData.order_index,
      };
      
      await onSave(data);
      onClose();
    } catch (err) {
      console.error('Error saving category:', err);
    } finally {
      setIsSubmitting(false);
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
          backgroundColor: isDarkMode ? '#1b1b1b' : '#111111',
          border: `1px solid ${isDarkMode ? '#2e2e2e' : '#222222'}`,
        },
      }}
    >
      <DialogTitle sx={{ color: isDarkMode ? '#ffffff' : '#ffffff' }}>
        {category ? 'Редактировать категорию' : 'Создать категорию'}
      </DialogTitle>
      <DialogContent>
        <Box sx={{ pt: 1 }}>
          <TextField
            fullWidth
            label="Название"
            value={formData.title}
            onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            error={!!errors.title}
            helperText={errors.title}
            sx={{ mb: 2 }}
            InputProps={{
              sx: { color: isDarkMode ? '#ffffff' : '#ffffff' },
            }}
            InputLabelProps={{
              sx: { color: isDarkMode ? '#aaaaaa' : '#aaaaaa' },
            }}
          />

          <TextField
            fullWidth
            label="Эмодзи"
            value={formData.emoji}
            onChange={(e) => setFormData({ ...formData, emoji: e.target.value })}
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
              sx: { color: isDarkMode ? '#ffffff' : '#ffffff' },
            }}
            InputLabelProps={{
              sx: { color: isDarkMode ? '#aaaaaa' : '#aaaaaa' },
            }}
            sx={{ mb: 2 }}
          />
          
          <FormControl fullWidth sx={{ mb: 2 }}>
            <InputLabel sx={{ color: isDarkMode ? '#aaaaaa' : '#aaaaaa' }}>Раздел</InputLabel>
            <Select
              value={formData.section_id}
              onChange={(e) => setFormData({ ...formData, section_id: e.target.value, parent_id: '' })}
              label="Раздел"
              disabled={!sections.length}
              error={!!errors.section_id}
              sx={{ color: isDarkMode ? '#ffffff' : '#ffffff' }}
              MenuProps={{ 
                disableScrollLock: true,
                PaperProps: {
                  style: {
                    maxHeight: 400,
                  },
                },
              }}
            >
              {sections.map((s) => (
                <MenuItem key={s.id} value={s.id}>
                  {s.title}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          <TextField
            fullWidth
            label="Описание"
            multiline
            rows={3}
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            sx={{ mb: 2 }}
            InputProps={{
              sx: { color: isDarkMode ? '#ffffff' : '#ffffff' },
            }}
            InputLabelProps={{
              sx: { color: isDarkMode ? '#aaaaaa' : '#aaaaaa' },
            }}
          />
          
          <FormControl fullWidth sx={{ mb: 2 }}>
            <InputLabel sx={{ color: isDarkMode ? '#aaaaaa' : '#aaaaaa' }}>Родительская категория</InputLabel>
            <Select
              value={formData.parent_id}
              onChange={(e) => setFormData({ ...formData, parent_id: e.target.value })}
              label="Родительская категория"
              sx={{ color: isDarkMode ? '#ffffff' : '#ffffff' }}
              MenuProps={{ 
                disableScrollLock: true,
                PaperProps: {
                  style: {
                    maxHeight: 400,
                  },
                },
              }}
            >
              <MenuItem value="">
                <em>Корневая категория</em>
              </MenuItem>
              {buildCategoryTreeList(
                categories,
                formData.section_id ? Number(formData.section_id) : null,
                category?.id
              ).map(({ category: c, level }) => (
                <MenuItem key={c.id} value={c.id}>
                  <Box sx={{ pl: level * 2 }}>
                    {getCategoryPrefix(level)}
                    {c.emoji && <span style={{ marginRight: 4 }}>{c.emoji}</span>}
                    {c.title}
                  </Box>
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          
          <TextField
            fullWidth
            label="Порядок"
            type="number"
            value={formData.order_index}
            onChange={(e) => setFormData({ ...formData, order_index: parseInt(e.target.value) || 0 })}
            sx={{ mb: 2 }}
            InputProps={{
              sx: { color: isDarkMode ? '#ffffff' : '#ffffff' },
            }}
            InputLabelProps={{
              sx: { color: isDarkMode ? '#aaaaaa' : '#aaaaaa' },
            }}
          />
          
          <FormControlLabel
            control={
              <Switch
                checked={formData.is_active}
                onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
              />
            }
            label="Активна"
            sx={{ color: isDarkMode ? '#ffffff' : '#ffffff' }}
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
                    setFormData({ ...formData, emoji });
                    setEmojiAnchorEl(null);
                    setEmojiSearch('');
                  }}
                  sx={{ minWidth: 40, fontSize: '1.5em' }}
                >
                  {emoji}
                </Button>
              ))}
          </Box>
        </Box>
      </Popover>
      
      <DialogActions sx={{ borderTop: `1px solid ${isDarkMode ? '#404040' : '#e0e0e0'}`, p: 3, gap: 1 }}>
        <Button onClick={onClose} disabled={isSubmitting}>
          Отмена
        </Button>
        <Button
          variant="contained"
          onClick={handleSubmit}
          disabled={isSubmitting}
          startIcon={isSubmitting ? <CircularProgress size={16} /> : <Save />}
        >
          {category ? 'Сохранить' : 'Создать'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default CategoryModal;

