/**
 * TagManager - Универсальный класс для управления пользовательскими тегами
 * Используется в постах, приветствиях и рассылках
 */

class TagManager {
    constructor() {
        this.tags = [];
        this.container = null;
        this.onTagsChange = null; // Callback при изменении тегов
        this.insertTagFunction = null; // Кастомная функция для вставки тегов
    }

    /**
     * Инициализация TagManager
     * @param {string} containerId - ID контейнера для отображения тегов
     * @param {function} onTagsChange - Callback при изменении тегов
     * @param {function} insertTagFunction - Кастомная функция для вставки тегов (опционально)
     */
    async init(containerId, onTagsChange = null, insertTagFunction = null) {
        this.container = document.getElementById(containerId);
        this.onTagsChange = onTagsChange;
        this.insertTagFunction = insertTagFunction;
        
        if (!this.container) {
            console.error(`Container with ID '${containerId}' not found`);
            return false;
        }

        await this.loadTags();
        this.renderTags();
        return true;
    }

    /**
     * Загрузка тегов с сервера
     */
    async loadTags() {
        try {
            const response = await fetch('/api/tags');
            if (response.ok) {
                const data = await response.json();
                this.tags = data.tags || [];
            } else {
                console.error('Error loading tags:', response.statusText);
                this.tags = [];
            }
        } catch (error) {
            console.error('Error loading tags:', error);
            this.tags = [];
        }
    }

    /**
     * Отображение тегов в контейнере
     */
    renderTags() {
        if (!this.container) return;

        const tagsHtml = `
            <div class="tags-section">
                <div class="tags-header">
                    <h4>Доступные теги</h4>
                </div>
                <div class="tags-list">
                    ${this.tags.length > 0 ? this.renderTagsList() : '<p class="no-tags">Теги не найдены</p>'}
                </div>
                <div class="tags-hint">
                    <small>💡 <b>Как использовать теги:</b> Вставьте {<i>название_тега</i>} в текст сообщения, например: {phone}, {telegram}</small>
                </div>
            </div>
        `;

        this.container.innerHTML = tagsHtml;
    }

    /**
     * Отображение списка тегов
     */
    renderTagsList() {
        // Определяем ID для вызова методов (postTagManager или tagManager)
        const instanceId = this.container.id === 'postCustomTagsContainer' ? 'postTagManager' : 'tagManager';
        
        return this.tags.map(tag => {
            // Определяем действие при клике на тег
            const tagClickAction = this.insertTagFunction 
                ? `${this.insertTagFunction.name}('${tag.tag_value}')`
                : `${instanceId}.copyToClipboard('{${tag.tag_name}}')`;
            
            const tagClickTitle = this.insertTagFunction 
                ? 'Нажмите, чтобы вставить значение в текст'
                : 'Нажмите, чтобы скопировать';
            
                   // Для контейнера постов показываем название, значение и кнопки управления
                   if (this.container.id === 'postCustomTagsContainer') {
                       return `
                       <div class="tag-item ${!tag.is_active ? 'tag-inactive' : ''}" data-tag-id="${tag.id}">
                           <div class="tag-info" onclick="${tagClickAction}" title="${tagClickTitle}" style="cursor: pointer; flex: 1;">
                               <div class="tag-details">
                                   <strong>${tag.display_name}</strong>
                                   <span class="tag-value">${tag.tag_value}</span>
                               </div>
                           </div>
                           <div class="tag-actions">
                               <button type="button" class="btn-icon" onclick="event.stopPropagation(); ${instanceId}.editTag(${tag.id})" title="Редактировать">
                                   ✏️
                               </button>
                               <button type="button" class="btn-icon" onclick="event.stopPropagation(); ${instanceId}.deleteTag(${tag.id})" title="Удалить">
                                   🗑️
                               </button>
                           </div>
                       </div>
                   `;
                   } else {
                       // Для настроек показываем полную информацию с кнопками
                       return `
                       <div class="tag-item ${!tag.is_active ? 'tag-inactive' : ''}" data-tag-id="${tag.id}">
                           <div class="tag-info">
                               <div class="tag-code" onclick="${tagClickAction}" title="${tagClickTitle}">
                                   {${tag.tag_name}}
                               </div>
                               <div class="tag-details">
                                   <strong>${tag.display_name}</strong>
                                   <span class="tag-value">${tag.tag_value}</span>
                                   ${tag.description ? `<small>${tag.description}</small>` : ''}
                               </div>
                           </div>
                           <div class="tag-actions">
                               <button type="button" class="btn-icon" onclick="${instanceId}.editTag(${tag.id})" title="Редактировать">
                                   ✏️
                               </button>
                               <button type="button" class="btn-icon" onclick="${instanceId}.deleteTag(${tag.id})" title="Удалить">
                                   🗑️
                               </button>
                           </div>
                       </div>
                   `;
                   }
        }).join('');
    }

    /**
     * Копирование тега в буфер обмена
     */
    async copyToClipboard(text) {
        try {
            await navigator.clipboard.writeText(text);
            showNotification(`Тег ${text} скопирован!`, 'success');
        } catch (error) {
            console.error('Error copying to clipboard:', error);
            showNotification('Ошибка копирования', 'error');
        }
    }

    /**
     * Транслитерация русского текста в латиницу
     */
    transliterate(text) {
        const translitMap = {
            'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
            'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
            'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
            'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
            'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
            ' ': '_', '-': '_', '.': '_', ',': '_', '!': '', '?': '', ':': '', ';': '',
            '"': '', "'": '', '(': '', ')': '', '[': '', ']': '', '{': '', '}': ''
        };

        return text
            .toLowerCase()
            .split('')
            .map(char => translitMap[char] || char)
            .join('')
            .replace(/[^a-z0-9_]/g, '')  // Удаляем все недопустимые символы
            .replace(/_+/g, '_')  // Заменяем множественные подчеркивания на одно
            .replace(/^_|_$/g, '');  // Убираем подчеркивания в начале и конце
    }

    /**
     * Транслитерация названия тега из отображаемого названия с проверкой на дубликаты
     */
    async transliterateTagName() {
        const displayNameInput = document.getElementById('tagDisplayName');
        const tagNameInput = document.getElementById('tagName');
        const tagIdInput = document.getElementById('tagId');
        
        if (!displayNameInput || !tagNameInput) {
            console.error('Input fields not found');
            return;
        }

        const displayName = displayNameInput.value.trim();
        
        if (!displayName) {
            showNotification('Сначала введите отображаемое название', 'warning');
            return;
        }

        const transliterated = this.transliterate(displayName);
        
        if (!transliterated) {
            showNotification('Не удалось преобразовать название', 'error');
            return;
        }

        // Генерируем уникальный ключ с проверкой на дубликаты
        const uniqueTagName = await this.generateUniqueTagName(transliterated, tagIdInput ? tagIdInput.value : null);
        
        tagNameInput.value = uniqueTagName;
        
        if (uniqueTagName !== transliterated) {
            showNotification(`Ключ создан с суффиксом: ${uniqueTagName}`, 'info');
        } else {
            showNotification(`Преобразовано: ${uniqueTagName}`, 'success');
        }
    }

    /**
     * Генерация уникального ключа тега с проверкой на дубликаты
     */
    async generateUniqueTagName(baseName, currentTagId = null) {
        let tagName = baseName;
        let counter = 1;
        
        // Загружаем все теги если еще не загружены
        if (this.tags.length === 0) {
            await this.loadTags();
        }
        
        // Проверяем существующие теги
        while (this.tags.some(tag => tag.tag_name === tagName && (!currentTagId || tag.id !== parseInt(currentTagId)))) {
            tagName = `${baseName}_${counter}`;
            counter++;
        }
        
        return tagName;
    }

    /**
     * Открытие модального окна создания тега
     */
    openCreateModal() {
        const modal = document.getElementById('tagModal');
        if (!modal) {
            this.createTagModal();
        }

        this.clearTagForm();
        document.getElementById('tagModalTitle').textContent = 'Создать новый тег';
        document.getElementById('tagModal').style.display = 'flex';
    }

    /**
     * Создание модального окна для тегов
     */
    createTagModal() {
        const modalHtml = `
            <div id="tagModal" class="modal-overlay" style="display: none;">
                <div class="modal-content" style="max-width: 600px;">
                    <div class="modal-header">
                        <h2 id="tagModalTitle">Создать новый тег</h2>
                        <button class="modal-close" onclick="tagManager.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="tagForm" onsubmit="tagManager.saveTag(event)">
                            <input type="hidden" id="tagId">
                            
                            <div class="form-group">
                                <label for="tagDisplayName">Название отображения тега:</label>
                                <input type="text" id="tagDisplayName" placeholder="Телефон" required>
                                <small>Название, которое будет отображаться в списке тегов</small>
                            </div>

                            <div class="form-group">
                                <label for="tagName">Ключ тега:</label>
                                <div style="display: flex; gap: 10px; align-items: flex-start;">
                                    <input type="text" id="tagName" placeholder="phone, telegram, email..." required pattern="[a-z0-9_]+" title="Только строчные латинские буквы, цифры и подчеркивание" style="flex: 1;">
                                    <button type="button" class="btn btn-secondary" onclick="transliterateTagNameGlobal()" title="Преобразовать из отображаемого названия">
                                        🔤 Транслит
                                    </button>
                                </div>
                                <small>Технический ключ тега (только строчные латинские буквы, цифры и подчеркивание). Например: <code>phone</code></small>
                            </div>

                            <div class="form-group">
                                <label for="tagValue">Значение тега:</label>
                                <textarea id="tagValue" rows="4" placeholder="89053000347, @username, https://example.com" required style="resize: vertical; min-height: 100px;"></textarea>
                                <small>Фактическое значение, которое будет вставлено в текст при выборе тега</small>
                            </div>

                            <div class="form-group">
                                <label for="tagDescription">Описание (необязательно):</label>
                                <textarea id="tagDescription" rows="2" placeholder="Контактный телефон компании"></textarea>
                            </div>

                            <div class="form-group">
                                <label>
                                    <input type="checkbox" id="tagIsActive" checked>
                                    Активен
                                </label>
                            </div>

                            <div class="modal-footer">
                                <button type="button" class="btn btn-secondary" onclick="tagManager.closeModal()">Отмена</button>
                                <button type="submit" class="btn btn-success">Сохранить</button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', modalHtml);
    }

    /**
     * Обновление всех экземпляров TagManager
     */
    async updateAllTagManagers() {
        // Обновляем postTagManager если он существует
        if (window.postTagManager && window.postTagManager !== this) {
            await window.postTagManager.loadTags();
            window.postTagManager.renderTags();
        }
        
        // Обновляем основной tagManager если он существует
        if (window.tagManager && window.tagManager !== this) {
            await window.tagManager.loadTags();
            window.tagManager.renderTags();
        }
    }

    /**
     * Закрытие модального окна
     */
    closeModal() {
        const modal = document.getElementById('tagModal');
        if (modal) {
            modal.style.display = 'none';
        }
    }

    /**
     * Очистка формы тега
     */
    clearTagForm() {
        document.getElementById('tagId').value = '';
        document.getElementById('tagName').value = '';
        document.getElementById('tagDisplayName').value = '';
        document.getElementById('tagValue').value = '';
        document.getElementById('tagDescription').value = '';
        document.getElementById('tagIsActive').checked = true;
    }

    /**
     * Редактирование тега
     */
    async editTag(tagId) {
        try {
            // Убеждаемся, что модальное окно создано
            let modal = document.getElementById('tagModal');
            if (!modal) {
                this.createTagModal();
                // Небольшая задержка для создания DOM элементов
                await new Promise(resolve => setTimeout(resolve, 100));
                modal = document.getElementById('tagModal');
            }

            const response = await fetch(`/api/tags/${tagId}`);
            if (!response.ok) {
                throw new Error('Tag not found');
            }

            const tag = await response.json();

            // Проверяем наличие всех элементов
            const elements = {
                title: document.getElementById('tagModalTitle'),
                id: document.getElementById('tagId'),
                name: document.getElementById('tagName'),
                displayName: document.getElementById('tagDisplayName'),
                value: document.getElementById('tagValue'),
                description: document.getElementById('tagDescription'),
                isActive: document.getElementById('tagIsActive')
            };

            // Проверяем, что все элементы найдены
            for (const [key, element] of Object.entries(elements)) {
                if (!element) {
                    console.error(`Element not found: tagModal${key.charAt(0).toUpperCase() + key.slice(1)}`);
                    throw new Error(`Element not found: ${key}`);
                }
            }

            elements.title.textContent = 'Редактировать тег';
            elements.id.value = tag.id;
            elements.name.value = tag.tag_name;
            elements.displayName.value = tag.display_name;
            elements.value.value = tag.tag_value;
            elements.description.value = tag.description || '';
            elements.isActive.checked = tag.is_active;

            document.getElementById('tagModal').style.display = 'flex';

        } catch (error) {
            console.error('Error loading tag:', error);
            showNotification('Ошибка загрузки тега', 'error');
        }
    }

    /**
     * Сохранение тега (создание или обновление)
     */
    async saveTag(event) {
        event.preventDefault();

        const tagId = document.getElementById('tagId').value;
        const tagName = document.getElementById('tagName').value.trim();
        const displayName = document.getElementById('tagDisplayName').value.trim();
        const tagValue = document.getElementById('tagValue').value.trim();
        
        // Показываем индикатор загрузки
        const submitButton = event.target.querySelector('button[type="submit"]');
        const originalText = submitButton.textContent;
        submitButton.textContent = 'Сохранение...';
        submitButton.disabled = true;

        // Валидация полей
        if (!tagName || !displayName || !tagValue) {
            showNotification('Все поля обязательны для заполнения', 'error');
            submitButton.textContent = originalText;
            submitButton.disabled = false;
            return;
        }
        
        // Проверка на дубликаты (только при создании нового тега)
        if (!tagId) {
            const existingTag = this.tags.find(tag => tag.tag_name === tagName);
            if (existingTag) {
                showNotification(`Тег с именем '${tagName}' уже существует`, 'error');
                submitButton.textContent = originalText;
                submitButton.disabled = false;
                return;
            }
        }
        
        const tagData = {
            tag_name: tagName,
            display_name: displayName,
            tag_value: tagValue,
            description: document.getElementById('tagDescription').value.trim() || null,
            is_active: document.getElementById('tagIsActive').checked
        };

        try {
            let response;
            if (tagId) {
                // Обновление существующего тега
                response = await fetch(`/api/tags/${tagId}`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(tagData)
                });
            } else {
                // Создание нового тега
                response = await fetch('/api/tags', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(tagData)
                });
            }

            if (response.ok) {
                const result = await response.json();
                showNotification(tagId ? 'Тег обновлен!' : 'Тег создан!', 'success');
                this.closeModal();
                await this.loadTags();
                this.renderTags();
                
                // Обновляем все экземпляры TagManager
                this.updateAllTagManagers();

                // Вызываем callback при изменении
                if (this.onTagsChange) {
                    this.onTagsChange(this.tags);
                }
            } else {
                const error = await response.json();
                console.error('Error saving tag:', error);
                showNotification(error.detail || 'Ошибка сохранения тега', 'error');
                
                // НЕ обновляем список тегов при ошибке
                return;
            }

        } catch (error) {
            console.error('Error saving tag:', error);
            showNotification('Ошибка сохранения тега', 'error');
        } finally {
            // Восстанавливаем кнопку
            submitButton.textContent = originalText;
            submitButton.disabled = false;
        }
    }

    /**
     * Удаление тега
     */
    async deleteTag(tagId) {
        if (!confirm('Вы уверены, что хотите удалить этот тег?')) {
            return;
        }

        try {
            const response = await fetch(`/api/tags/${tagId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                showNotification('Тег удален!', 'success');
                await this.loadTags();
                this.renderTags();

                // Вызываем callback при изменении
                if (this.onTagsChange) {
                    this.onTagsChange(this.tags);
                }
            } else {
                const error = await response.json();
                showNotification(error.detail || 'Ошибка удаления тега', 'error');
            }

        } catch (error) {
            console.error('Error deleting tag:', error);
            showNotification('Ошибка удаления тега', 'error');
        }
    }

    /**
     * Получение всех активных тегов
     */
    getActiveTags() {
        return this.tags.filter(tag => tag.is_active);
    }

    /**
     * Замена тегов в тексте на их значения
     * @param {string} text - Текст с тегами
     * @returns {string} - Текст с замененными тегами
     */
    processText(text) {
        if (!text) return text;

        let processedText = text;
        this.tags.forEach(tag => {
            if (tag.is_active) {
                const tagPattern = new RegExp(`\\{${tag.tag_name}\\}`, 'g');
                processedText = processedText.replace(tagPattern, tag.tag_value);
            }
        });

        return processedText;
    }

    /**
     * Получение карты тегов для отображения в UI
     * Возвращает теги в формате для вставки в textarea
     */
    getTagsMap() {
        return this.tags.reduce((map, tag) => {
            map[tag.tag_name] = tag.tag_value;
            return map;
        }, {});
    }
}

// Глобальный экземпляр TagManager
const tagManager = new TagManager();

// Глобальная функция для транслитерации (для использования в модальном окне)
function transliterateTagNameGlobal() {
    // Определяем, какой экземпляр использовать
    if (window.postTagManager && document.getElementById('postCustomTagsContainer')) {
        window.postTagManager.transliterateTagName();
    } else {
        tagManager.transliterateTagName();
    }
}

