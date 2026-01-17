# PostCreateModal - Документация

## 📋 Обзор

`PostCreateModal` - это переиспользуемый JavaScript класс для создания модального окна создания и редактирования постов. Класс предоставляет полный функционал для работы с постами, включая выбор разделов, категорий, загрузку медиа-файлов и настройки отображения.

## 🚀 Быстрый старт

### 1. Подключение файлов

```html
<!-- CSS стили -->
<link rel="stylesheet" href="css/PostCreateModal.css">

<!-- JavaScript класс -->
<script src="js/PostCreateModal.js"></script>

<!-- Пример использования (опционально) -->
<script src="js/PostCreateModalExample.js"></script>
```

### 2. Базовое использование

```javascript
// Создание экземпляра модального окна
const postModal = new PostCreateModal({
    onSave: (formData, isEditMode) => {
        console.log('Пост сохранен:', formData);
        // Обновить список постов
        loadPosts();
    }
});

// Открытие для создания нового поста
postModal.openForCreate();

// Открытие для редактирования существующего поста
postModal.openForEdit(postData);
```

## ⚙️ Конфигурация

### Параметры конструктора

| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `containerId` | string | `'createModal'` | ID контейнера модального окна |
| `modalTitleId` | string | `'modalTitle'` | ID элемента заголовка |
| `modalContentId` | string | `'modalContent'` | ID элемента контента |
| `onSave` | function | `null` | Обработчик успешного сохранения |
| `onCancel` | function | `null` | Обработчик отмены |
| `onFileUpload` | function | `null` | Обработчик загрузки файлов |

### Пример конфигурации

```javascript
const modal = new PostCreateModal({
    containerId: 'myPostModal',
    modalTitleId: 'myModalTitle',
    modalContentId: 'myModalContent',
    
    onSave: (formData, isEditMode) => {
        if (isEditMode) {
            console.log('Пост обновлен:', formData);
        } else {
            console.log('Пост создан:', formData);
        }
        
        // Обновить интерфейс
        refreshPostList();
    },
    
    onCancel: () => {
        console.log('Создание поста отменено');
    },
    
    onFileUpload: (fileType, file, fileIdField) => {
        console.log('Загружается файл:', fileType, file.name);
        // Кастомная логика загрузки файлов
    }
});
```

## 📝 Структура формы

### Основные поля

- **Название поста** (обязательное)
- **Текст поста** (многострочное поле)
- **Раздел** (выбор из списка, обязательное)
- **Категория** (выбор из списка, зависит от раздела)

### Медиа-файлы

- 📷 **Фото** (File ID или загрузка файла)
- 🎥 **Видео** (File ID или загрузка файла)
- 📄 **Документ** (File ID или загрузка файла)
- 🎵 **Аудио** (File ID или загрузка файла)
- 🎤 **Голосовое сообщение** (File ID или загрузка файла)

### Кнопка действия

- **Текст кнопки** (например: "Подробнее")
- **URL ссылка** (https://example.com)
- **Callback данные** (для обработки в боте)

### Настройки отображения

- **Порядок отображения** (числовое поле)
- **Активный пост** (чекбокс)
- **Показать кнопку "В избранное"** (чекбокс)

## 🔧 API методы

### Основные методы

#### `openForCreate()`
Открывает модальное окно для создания нового поста.

```javascript
modal.openForCreate();
```

#### `openForEdit(postData)`
Открывает модальное окно для редактирования существующего поста.

```javascript
const postData = {
    id: 1,
    title: "Название поста",
    text: "Текст поста",
    section_id: 1,
    category_id: 2,
    // ... другие поля
};

modal.openForEdit(postData);
```

#### `close()`
Закрывает модальное окно.

```javascript
modal.close();
```

### Вспомогательные методы

#### `loadSections()`
Загружает список разделов из API.

```javascript
await modal.loadSections();
```

#### `loadCategoriesForSection(sectionId)`
Загружает список категорий для указанного раздела.

```javascript
await modal.loadCategoriesForSection(1);
```

#### `collectFormData()`
Собирает данные из формы в объект.

```javascript
const formData = modal.collectFormData();
console.log(formData);
```

## 📊 Структура данных

### Формат данных поста

```javascript
{
    id: 1,                          // ID поста (только для редактирования)
    title: "Название поста",        // Обязательное поле
    text: "Текст поста",           // Опциональное поле
    section_id: 1,                 // Обязательное поле
    category_id: 2,                // Опциональное поле
    photo_file_id: "BAAD...",      // Telegram File ID
    video_file_id: "BAAD...",      // Telegram File ID
    document_file_id: "BAAD...",   // Telegram File ID
    audio_file_id: "BAAD...",      // Telegram File ID
    voice_file_id: "BAAD...",      // Telegram File ID
    button_text: "Подробнее",      // Текст кнопки
    button_url: "https://...",     // URL ссылка
    button_callback: "callback",   // Callback данные
    order_index: 1,                // Порядок отображения
    is_active: true,               // Активный пост
    show_favorites_button: true    // Показать кнопку избранного
}
```

## 🔌 Интеграция с API

### Endpoints

Модальное окно работает со следующими API endpoints:

- `GET /api/sections` - получение списка разделов
- `GET /api/categories?section_id={id}` - получение категорий раздела
- `POST /api/contents` - создание нового поста
- `PUT /api/contents/{id}` - обновление поста
- `POST /api/upload-file` - загрузка файлов (опционально)

### Пример интеграции с существующей админ-панелью

```javascript
// Замена существующей функции создания постов
const originalOpenCreateModal = window.openCreateModal;
window.openCreateModal = function(type) {
    if (type === 'post') {
        postCreateModal.openForCreate();
    } else {
        originalOpenCreateModal(type);
    }
};

// Замена существующей функции редактирования постов
const originalEditItem = window.editItem;
window.editItem = function(type, id) {
    if (type === 'post') {
        openPostEditModal(id);
    } else {
        originalEditItem(type, id);
    }
};
```

## 🎨 Кастомизация стилей

### CSS переменные

```css
:root {
    --modal-primary-color: #007bff;
    --modal-success-color: #28a745;
    --modal-danger-color: #dc3545;
    --modal-warning-color: #ffc107;
    --modal-info-color: #17a2b8;
    --modal-light-color: #f8f9fa;
    --modal-dark-color: #343a40;
    --modal-border-radius: 8px;
    --modal-box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}
```

### Кастомные классы

```css
/* Стилизация секций формы */
.post-create-modal .form-section.custom-section {
    background: #e3f2fd;
    border-left-color: #2196f3;
}

/* Стилизация кнопок */
.post-create-modal .btn.custom-btn {
    background: linear-gradient(135deg, #ff6b6b, #ee5a24);
    color: white;
}

/* Стилизация полей */
.post-create-modal .form-group.custom-field input {
    border-color: #ff6b6b;
    background: #fff5f5;
}
```

## 📱 Адаптивность

Модальное окно автоматически адаптируется под различные размеры экранов:

- **Desktop** (>768px): Двухколоночная сетка, полный функционал
- **Tablet** (768px-480px): Одноколоночная сетка, адаптированные размеры
- **Mobile** (<480px): Полноэкранный режим, оптимизированная навигация

## 🔧 Расширение функционала

### Добавление новых полей

```javascript
// Переопределение метода генерации формы
PostCreateModal.prototype.generateCreateForm = function() {
    const baseForm = PostCreateModal.prototype.generateCreateForm.call(this);
    
    const customFields = `
        <div class="form-section">
            <h4>🔧 Дополнительные настройки</h4>
            <div class="form-group">
                <label for="custom_field">Кастомное поле</label>
                <input type="text" id="custom_field" placeholder="Введите значение">
            </div>
        </div>
    `;
    
    return baseForm + customFields;
};
```

### Кастомная валидация

```javascript
// Добавление валидации
PostCreateModal.prototype.validateForm = function(formData) {
    const errors = [];
    
    // Кастомная валидация
    if (formData.title.length < 5) {
        errors.push('Название должно содержать минимум 5 символов');
    }
    
    if (formData.section_id === 1 && !formData.category_id) {
        errors.push('Для раздела "Услуги" необходимо выбрать категорию');
    }
    
    return errors;
};
```

## 🐛 Отладка

### Включение подробного логирования

```javascript
const modal = new PostCreateModal({
    onSave: (data, isEdit) => {
        console.log('Данные формы:', data);
        console.log('Режим редактирования:', isEdit);
    },
    
    onFileUpload: (type, file, field) => {
        console.log('Тип файла:', type);
        console.log('Файл:', file);
        console.log('Поле:', field);
    }
});
```

### Проверка состояния модального окна

```javascript
// Проверка, открыто ли модальное окно
const isOpen = modal.isEditMode !== null;

// Получение текущих данных формы
const currentData = modal.currentData;

// Проверка загруженных разделов
console.log('Разделы:', modal.sections);

// Проверка загруженных категорий
console.log('Категории:', modal.categories);
```

## 📚 Примеры использования

### Пример 1: Простое создание поста

```javascript
const modal = new PostCreateModal();
modal.openForCreate();
```

### Пример 2: Создание поста с обработчиками

```javascript
const modal = new PostCreateModal({
    onSave: (data, isEdit) => {
        // Сохранение через кастомный API
        fetch('/api/custom/posts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        }).then(response => {
            if (response.ok) {
                showNotification('Пост сохранен!', 'success');
                refreshPostList();
            }
        });
    }
});

modal.openForCreate();
```

### Пример 3: Редактирование поста

```javascript
// Загрузка данных поста
fetch('/api/contents/123')
    .then(response => response.json())
    .then(postData => {
        const modal = new PostCreateModal();
        modal.openForEdit(postData);
    });
```

### Пример 4: Кастомная загрузка файлов

```javascript
const modal = new PostCreateModal({
    onFileUpload: async (fileType, file, fileIdField) => {
        // Показываем прогресс
        fileIdField.value = '📤 Загружается...';
        
        try {
            // Загружаем на кастомный сервер
            const formData = new FormData();
            formData.append('file', file);
            formData.append('type', fileType);
            
            const response = await fetch('/api/custom/upload', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            fileIdField.value = result.file_id;
            
        } catch (error) {
            fileIdField.value = '';
            showNotification('Ошибка загрузки файла', 'error');
        }
    }
});
```

## 🔗 Связанные файлы

- `js/PostCreateModal.js` - основной класс
- `css/PostCreateModal.css` - стили
- `js/PostCreateModalExample.js` - примеры использования
- `docs/PostCreateModal.md` - документация

## 📞 Поддержка

При возникновении проблем:

1. Проверьте консоль браузера на наличие ошибок
2. Убедитесь, что все необходимые файлы подключены
3. Проверьте, что API endpoints доступны
4. Используйте подробное логирование для отладки

---

**PostCreateModal** - универсальное решение для создания и редактирования постов с полным функционалом и возможностью кастомизации! 🚀
