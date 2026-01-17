/**
 * Пример использования PostCreateModal
 * Демонстрирует как интегрировать модальное окно в существующую админ-панель
 */

// Глобальная переменная для модального окна
let postCreateModal = null;

/**
 * Инициализация модального окна при загрузке страницы
 */
function initPostCreateModal() {
    // Создаем экземпляр модального окна с настройками
    postCreateModal = new PostCreateModal({
        containerId: 'postCreateModal',
        modalTitleId: 'postModalTitle',
        modalContentId: 'postModalContent',
        
        // Обработчик успешного сохранения
        onSave: (formData, isEditMode) => {
            console.log('Пост сохранен:', formData);
            
            // Обновляем список постов
            if (typeof loadPosts === 'function') {
                loadPosts();
            }
            
            // Обновляем статистику
            if (typeof loadStats === 'function') {
                loadStats();
            }
            
            // Обновляем структуру
            if (typeof loadStructure === 'function') {
                loadStructure();
            }
            
            // Показываем уведомление
            showMessage(
                isEditMode ? 'Пост обновлен успешно' : 'Пост создан успешно', 
                'success'
            );
        },
        
        // Обработчик отмены
        onCancel: () => {
            console.log('Создание/редактирование поста отменено');
        },
        
        // Обработчик загрузки файлов
        onFileUpload: (fileType, file, fileIdField) => {
            console.log('Загружается файл:', fileType, file.name);
            
            // Здесь можно добавить логику загрузки файла на сервер
            // и получения Telegram File ID
            
            // Пример загрузки файла
            uploadFileToServer(fileType, file, fileIdField);
        }
    });
}

/**
 * Функция загрузки файла на сервер (пример)
 */
async function uploadFileToServer(fileType, file, fileIdField) {
    try {
        // Показываем прогресс загрузки
        fileIdField.value = '📤 Загружается...';
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('type', fileType);
        formData.append('admin_id', getCurrentAdminId());
        
        const response = await fetch('/api/upload-file', {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            const result = await response.json();
            if (result.success) {
                fileIdField.value = result.file_id;
                fileIdField.title = `File ID: ${result.file_id}`;
                showMessage(`Файл ${file.name} загружен успешно`, 'success');
            } else {
                throw new Error(result.error || 'Ошибка загрузки файла');
            }
        } else {
            throw new Error('Ошибка сервера при загрузке файла');
        }
        
    } catch (error) {
        console.error('Ошибка загрузки файла:', error);
        fileIdField.value = '';
        showMessage(`Ошибка загрузки файла: ${error.message}`, 'error');
    }
}

/**
 * Открытие модального окна для создания нового поста
 */
function openPostCreateModal() {
    if (postCreateModal) {
        postCreateModal.openForCreate();
    } else {
        console.error('PostCreateModal не инициализирован');
    }
}

/**
 * Открытие модального окна для редактирования поста
 */
function openPostEditModal(postId) {
    if (!postCreateModal) {
        console.error('PostCreateModal не инициализирован');
        return;
    }
    
    // Загружаем данные поста
    fetchPostData(postId)
        .then(postData => {
            postCreateModal.openForEdit(postData);
        })
        .catch(error => {
            console.error('Ошибка загрузки данных поста:', error);
            showMessage('Ошибка загрузки данных поста', 'error');
        });
}

/**
 * Загрузка данных поста для редактирования
 */
async function fetchPostData(postId) {
    try {
        const response = await fetch(`/api/contents/${postId}`);
        if (response.ok) {
            return await response.json();
        } else {
            throw new Error('Ошибка загрузки данных поста');
        }
    } catch (error) {
        console.error('Ошибка при загрузке данных поста:', error);
        throw error;
    }
}

/**
 * Интеграция с существующими функциями админ-панели
 */
function integrateWithExistingAdminPanel() {
    // Заменяем существующие функции создания постов
    
    // Переопределяем функцию openCreateModal для постов
    const originalOpenCreateModal = window.openCreateModal;
    window.openCreateModal = function(type) {
        if (type === 'post') {
            openPostCreateModal();
        } else {
            // Для других типов используем оригинальную функцию
            originalOpenCreateModal(type);
        }
    };
    
    // Переопределяем функцию editItem для постов
    const originalEditItem = window.editItem;
    window.editItem = function(type, id) {
        if (type === 'post') {
            openPostEditModal(id);
        } else {
            // Для других типов используем оригинальную функцию
            originalEditItem(type, id);
        }
    };
    
    console.log('PostCreateModal интегрирован с существующей админ-панелью');
}

/**
 * Создание кнопки для быстрого доступа к модальному окну
 */
function createQuickAccessButton() {
    const button = document.createElement('button');
    button.className = 'btn btn-primary';
    button.innerHTML = '➕ Создать пост (новая версия)';
    button.onclick = openPostCreateModal;
    button.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        z-index: 1000;
        box-shadow: 0 4px 12px rgba(0, 123, 255, 0.3);
        border-radius: 25px;
        padding: 12px 20px;
        font-weight: 500;
    `;
    
    document.body.appendChild(button);
}

/**
 * Инициализация при загрузке DOM
 */
document.addEventListener('DOMContentLoaded', function() {
    // Инициализируем модальное окно
    initPostCreateModal();
    
    // Интегрируем с существующей админ-панелью
    integrateWithExistingAdminPanel();
    
    // Создаем кнопку быстрого доступа (опционально)
    // createQuickAccessButton();
    
    console.log('PostCreateModal готов к использованию');
});

/**
 * Примеры использования для разных сценариев
 */
const PostCreateModalExamples = {
    
    /**
     * Пример 1: Простое создание поста
     */
    simpleCreate: function() {
        const modal = new PostCreateModal({
            onSave: (data) => {
                console.log('Пост создан:', data);
                alert('Пост создан успешно!');
            }
        });
        
        modal.openForCreate();
    },
    
    /**
     * Пример 2: Создание поста с кастомными настройками
     */
    advancedCreate: function() {
        const modal = new PostCreateModal({
            containerId: 'customModal',
            onSave: (data, isEdit) => {
                // Кастомная логика сохранения
                this.customSaveLogic(data, isEdit);
            },
            onFileUpload: (type, file, field) => {
                // Кастомная логика загрузки файлов
                this.customFileUpload(type, file, field);
            }
        });
        
        modal.openForCreate();
    },
    
    /**
     * Пример 3: Создание поста с предзаполненными данными
     */
    createWithDefaults: function() {
        const modal = new PostCreateModal({
            onSave: (data) => {
                // Добавляем значения по умолчанию
                data.is_active = true;
                data.show_favorites_button = true;
                data.order_index = 999;
                
                console.log('Пост с настройками по умолчанию:', data);
            }
        });
        
        modal.openForCreate();
    },
    
    /**
     * Кастомная логика сохранения
     */
    customSaveLogic: function(data, isEdit) {
        // Добавляем дополнительные поля
        data.created_by = getCurrentAdminId();
        data.created_at = new Date().toISOString();
        
        // Отправляем на кастомный endpoint
        fetch('/api/custom/contents', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        }).then(response => {
            if (response.ok) {
                showMessage('Пост сохранен с кастомной логикой', 'success');
            }
        });
    },
    
    /**
     * Кастомная логика загрузки файлов
     */
    customFileUpload: function(type, file, field) {
        // Используем другой сервис загрузки файлов
        const uploadUrl = '/api/custom/upload';
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('type', type);
        
        fetch(uploadUrl, {
            method: 'POST',
            body: formData
        }).then(response => response.json())
          .then(result => {
              field.value = result.custom_file_id;
              showMessage('Файл загружен через кастомный сервис', 'success');
          });
    }
};

// Экспортируем примеры для использования
window.PostCreateModalExamples = PostCreateModalExamples;
