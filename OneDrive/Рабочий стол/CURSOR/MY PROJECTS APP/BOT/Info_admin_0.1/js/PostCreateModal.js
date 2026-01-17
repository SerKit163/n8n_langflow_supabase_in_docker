/**
 * PostCreateModal - Класс для модального окна создания/редактирования постов
 * Переиспользуемый компонент для создания постов с полным функционалом
 */
class PostCreateModal {
    constructor(options = {}) {
        this.options = {
            containerId: 'createModal',
            modalTitleId: 'modalTitle',
            modalContentId: 'modalContent',
            onSave: null,
            onCancel: null,
            onFileUpload: null,
            ...options
        };
        
        this.currentData = null;
        this.isEditMode = false;
        this.sections = [];
        this.categories = [];
        
        this.init();
    }
    
    /**
     * Инициализация модального окна
     */
    init() {
        this.createModalHTML();
        this.bindEvents();
        this.loadInitialData();
    }
    
    /**
     * Создание HTML структуры модального окна
     */
    createModalHTML() {
        const modalHTML = `
            <div id="${this.options.containerId}" class="modal">
                <div class="modal-content">
                    <span class="close" onclick="window.postCreateModal.close()">&times;</span>
                    <h2 id="${this.options.modalTitleId}">Создать пост</h2>
                    <form id="postCreateForm">
                        <div id="${this.options.modalContentId}">
                            <!-- Контент будет загружен динамически -->
                        </div>
                    </form>
                </div>
            </div>
        `;
        
        // Добавляем модальное окно в DOM, если его еще нет
        if (!document.getElementById(this.options.containerId)) {
            document.body.insertAdjacentHTML('beforeend', modalHTML);
        }
    }
    
    /**
     * Привязка событий
     */
    bindEvents() {
        // Обработчик отправки формы
        const form = document.getElementById('postCreateForm');
        if (form) {
            form.addEventListener('submit', (e) => this.handleSubmit(e));
        }
        
        // Обработчик изменения раздела
        document.addEventListener('change', (e) => {
            if (e.target.id === 'section_id') {
                this.loadCategoriesForSection(e.target.value);
            }
        });
        
        // Обработчики загрузки файлов
        document.addEventListener('change', (e) => {
            if (e.target.type === 'file') {
                this.handleFileUpload(e.target);
            }
        });
    }
    
    /**
     * Загрузка начальных данных
     */
    async loadInitialData() {
        await this.loadSections();
    }
    
    /**
     * Открытие модального окна для создания нового поста
     */
    async openForCreate() {
        this.isEditMode = false;
        this.currentData = null;
        
        document.getElementById(this.options.modalTitleId).textContent = 'Создать пост';
        document.getElementById(this.options.modalContentId).innerHTML = await this.generateCreateForm();
        
        const modal = document.getElementById(this.options.containerId);
        modal.style.display = 'block';
        
        // Загружаем категории для первого раздела
        const sectionSelect = document.getElementById('section_id');
        if (sectionSelect && sectionSelect.value) {
            await this.loadCategoriesForSection(sectionSelect.value);
        }
    }
    
    /**
     * Открытие модального окна для редактирования существующего поста
     */
    async openForEdit(postData) {
        this.isEditMode = true;
        this.currentData = postData;
        
        document.getElementById(this.options.modalTitleId).textContent = 'Редактировать пост';
        document.getElementById(this.options.modalContentId).innerHTML = await this.generateEditForm(postData);
        
        const modal = document.getElementById(this.options.containerId);
        modal.style.display = 'block';
        
        // Загружаем категории для выбранного раздела
        const sectionSelect = document.getElementById('section_id');
        if (sectionSelect && sectionSelect.value) {
            await this.loadCategoriesForSection(sectionSelect.value);
        }
    }
    
    /**
     * Генерация формы для создания поста
     */
    async generateCreateForm() {
        const sectionsOptions = this.sections.map(section => 
            `<option value="${section.id}">${section.emoji || ''} ${section.title}</option>`
        ).join('');
        
        return `
            <input type="hidden" id="edit_id" value="">
            
            <!-- Основная информация -->
            <div class="form-group">
                <label for="title">Название поста *</label>
                <input type="text" id="title" required placeholder="Введите название поста">
            </div>
            
            <div class="form-group">
                <label for="text">Текст поста</label>
                <textarea id="text" rows="4" placeholder="Введите текст поста"></textarea>
                
                <!-- Доступные теги пользователей -->
                <div class="available-tags">
                    <label class="tags-label">Доступные теги:</label>
                    <div class="tags-container">
                        <button type="button" class="tag-button" onclick="insertTag('{first_name}')">{first_name}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{last_name}')">{last_name}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{username}')">{username}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{full_name}')">{full_name}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{mention}')">{mention}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{@username}')">{@username}</button>
                    </div>
                    <small class="tags-hint">Кликните по тегу, чтобы вставить его в текст</small>
                </div>
            </div>
            
            <!-- Режим форматирования и подсказки -->
            <div class="form-row">
                <div class="form-group">
                    <label for="parse_mode">Режим форматирования</label>
                    <select id="parse_mode">
                        <option value="">Без форматирования</option>
                        <option value="HTML">HTML</option>
                        <option value="Markdown">Markdown</option>
                        <option value="MarkdownV2">MarkdownV2</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label class="checkbox-label">
                        <input type="checkbox" id="disable_web_page_preview">
                        <span>Отключить предварительный просмотр ссылок</span>
                    </label>
                </div>
            </div>
            
            <!-- Подсказки по разметке -->
            <div class="formatting-help">
                <button type="button" class="formatting-toggle" onclick="toggleFormattingHelp()">
                    <span class="formatting-toggle-text">📝 Подсказки по разметке</span>
                    <span class="formatting-toggle-icon">▼</span>
                </button>
                <div class="formatting-content" id="formattingContent" style="display: none;">
                    <div class="formatting-section">
                        <h4>🔸 HTML разметка</h4>
                        <div class="formatting-examples">
                            <div class="example">
                                <strong>Жирный текст:</strong> <code>&lt;b&gt;текст&lt;/b&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Курсив:</strong> <code>&lt;i&gt;текст&lt;/i&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Подчеркнутый:</strong> <code>&lt;u&gt;текст&lt;/u&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Зачеркнутый:</strong> <code>&lt;s&gt;текст&lt;/s&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Моноширинный:</strong> <code>&lt;code&gt;код&lt;/code&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка:</strong> <code>&lt;a href="url"&gt;текст&lt;/a&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка с упоминанием:</strong> <code>&lt;a href="tg://user?id=123"&gt;@username&lt;/a&gt;</code>
                            </div>
                        </div>
                    </div>
                    
                    <div class="formatting-section">
                        <h4>🔸 Markdown разметка</h4>
                        <div class="formatting-examples">
                            <div class="example">
                                <strong>Жирный текст:</strong> <code>*текст*</code> или <code>**текст**</code>
                            </div>
                            <div class="example">
                                <strong>Курсив:</strong> <code>_текст_</code>
                            </div>
                            <div class="example">
                                <strong>Моноширинный:</strong> <code>\`код\`</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка:</strong> <code>[текст](url)</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка с упоминанием:</strong> <code>[@username](tg://user?id=123)</code>
                            </div>
                        </div>
                    </div>
                    
                    <div class="formatting-section">
                        <h4>🔸 MarkdownV2 разметка</h4>
                        <div class="formatting-examples">
                            <div class="example">
                                <strong>Жирный текст:</strong> <code>*текст*</code>
                            </div>
                            <div class="example">
                                <strong>Курсив:</strong> <code>_текст_</code>
                            </div>
                            <div class="example">
                                <strong>Подчеркнутый:</strong> <code>__текст__</code>
                            </div>
                            <div class="example">
                                <strong>Зачеркнутый:</strong> <code>~текст~</code>
                            </div>
                            <div class="example">
                                <strong>Моноширинный:</strong> <code>\`код\`</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка:</strong> <code>[текст](url)</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка с упоминанием:</strong> <code>[@username](tg://user?id=123)</code>
                            </div>
                            <div class="warning">
                                <strong>⚠️ Важно:</strong> В MarkdownV2 нужно экранировать специальные символы: <code>_ * [ ] ( ) ~ ` > # + - = | { } . !</code>
                            </div>
                        </div>
                    </div>
                    
                    <div class="formatting-tips">
                        <h4>💡 Полезные советы:</h4>
                        <ul>
                            <li>Выберите режим форматирования в поле "Режим форматирования"</li>
                            <li>HTML поддерживает больше возможностей форматирования</li>
                            <li>MarkdownV2 требует экранирования специальных символов</li>
                            <li>Теги пользователей ({first_name}, {username}) работают во всех режимах</li>
                            <li>Можно комбинировать форматирование с тегами: <code>&lt;b&gt;Привет, {first_name}!&lt;/b&gt;</code></li>
                        </ul>
                    </div>
                </div>
            </div>
            
            <!-- Выбор раздела и категории -->
            <div class="form-row">
                <div class="form-group">
                    <label for="section_id">Раздел *</label>
                    <select id="section_id" required>
                        <option value="">Выберите раздел</option>
                        ${sectionsOptions}
                    </select>
                </div>
                
                <div class="form-group">
                    <label for="category_id">Категория</label>
                    <select id="category_id">
                        <option value="">Без категории</option>
                        <!-- Категории будут загружены динамически -->
                    </select>
                </div>
            </div>
            
            <!-- Медиа-файлы -->
            <div class="form-section">
                <h4>📎 Медиа-файлы</h4>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="photo_file_id">📷 Фото</label>
                        <input type="text" id="photo_file_id" placeholder="File ID или загрузить файл">
                        <input type="file" id="photo_file" accept="image/*" style="margin-top: 5px;">
                    </div>
                    
                    <div class="form-group">
                        <label for="video_file_id">🎥 Видео</label>
                        <input type="text" id="video_file_id" placeholder="File ID или загрузить файл">
                        <input type="file" id="video_file" accept="video/*" style="margin-top: 5px;">
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="document_file_id">📄 Документ</label>
                        <input type="text" id="document_file_id" placeholder="File ID или загрузить файл">
                        <input type="file" id="document_file" style="margin-top: 5px;">
                    </div>
                    
                    <div class="form-group">
                        <label for="audio_file_id">🎵 Аудио</label>
                        <input type="text" id="audio_file_id" placeholder="File ID или загрузить файл">
                        <input type="file" id="audio_file" accept="audio/*" style="margin-top: 5px;">
                    </div>
                </div>
                
                <div class="form-group">
                    <label for="voice_file_id">🎤 Голосовое сообщение</label>
                    <input type="text" id="voice_file_id" placeholder="File ID или загрузить файл">
                    <input type="file" id="voice_file" accept="audio/*" style="margin-top: 5px;">
                </div>
            </div>
            
            <!-- Кнопка и ссылка -->
            <div class="form-section">
                <h4>🔗 Кнопка действия</h4>
                
                <div class="form-group">
                    <label for="button_text">Текст кнопки</label>
                    <input type="text" id="button_text" placeholder="Например: Подробнее">
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="button_url">URL ссылка</label>
                        <input type="url" id="button_url" placeholder="https://example.com">
                    </div>
                    
                    <div class="form-group">
                        <label for="button_callback">Callback данные</label>
                        <input type="text" id="button_callback" placeholder="callback_data">
                    </div>
                </div>
            </div>
            
            <!-- Настройки отображения -->
            <div class="form-section">
                <h4>⚙️ Настройки отображения</h4>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="order_index">Порядок отображения</label>
                        <input type="number" id="order_index" placeholder="Автоматически">
                    </div>
                    
                    <div class="form-group">
                        <label class="checkbox-label">
                            <input type="checkbox" id="is_active" checked>
                            <span>Активный пост</span>
                        </label>
                    </div>
                </div>
                
                <div class="form-group">
                    <label class="checkbox-label">
                        <input type="checkbox" id="show_favorites_button" checked>
                        <span>Показать кнопку "В избранное"</span>
                    </label>
                </div>
            </div>
            
            <!-- Кнопки управления -->
            <div class="form-actions">
                <button type="button" class="btn btn-secondary" onclick="window.postCreateModal.close()">Отмена</button>
                <button type="submit" class="btn btn-primary">
                    ${this.isEditMode ? 'Сохранить изменения' : 'Создать пост'}
                </button>
            </div>
        `;
    }
    
    /**
     * Генерация формы для редактирования поста
     */
    async generateEditForm(postData) {
        const sectionsOptions = this.sections.map(section => 
            `<option value="${section.id}" ${section.id === postData.section_id ? 'selected' : ''}>
                ${section.emoji || ''} ${section.title}
            </option>`
        ).join('');
        
        return `
            <input type="hidden" id="edit_id" value="${postData.id}">
            
            <!-- Основная информация -->
            <div class="form-group">
                <label for="title">Название поста *</label>
                <input type="text" id="title" value="${postData.title || ''}" required placeholder="Введите название поста">
            </div>
            
            <div class="form-group">
                <label for="text">Текст поста</label>
                <textarea id="text" rows="4" placeholder="Введите текст поста">${postData.text || ''}</textarea>
                
                <!-- Доступные теги пользователей -->
                <div class="available-tags">
                    <label class="tags-label">Доступные теги:</label>
                    <div class="tags-container">
                        <button type="button" class="tag-button" onclick="insertTag('{first_name}')">{first_name}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{last_name}')">{last_name}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{username}')">{username}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{full_name}')">{full_name}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{mention}')">{mention}</button>
                        <button type="button" class="tag-button" onclick="insertTag('{@username}')">{@username}</button>
                    </div>
                    <small class="tags-hint">Кликните по тегу, чтобы вставить его в текст</small>
                </div>
            </div>
            
            <!-- Режим форматирования и подсказки -->
            <div class="form-row">
                <div class="form-group">
                    <label for="parse_mode">Режим форматирования</label>
                    <select id="parse_mode">
                        <option value="">Без форматирования</option>
                        <option value="HTML" ${postData.parse_mode === 'HTML' ? 'selected' : ''}>HTML</option>
                        <option value="Markdown" ${postData.parse_mode === 'Markdown' ? 'selected' : ''}>Markdown</option>
                        <option value="MarkdownV2" ${postData.parse_mode === 'MarkdownV2' ? 'selected' : ''}>MarkdownV2</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label class="checkbox-label">
                        <input type="checkbox" id="disable_web_page_preview" ${postData.disable_web_page_preview ? 'checked' : ''}>
                        <span>Отключить предварительный просмотр ссылок</span>
                    </label>
                </div>
            </div>
            
            <!-- Подсказки по разметке -->
            <div class="formatting-help">
                <button type="button" class="formatting-toggle" onclick="toggleFormattingHelp()">
                    <span class="formatting-toggle-text">📝 Подсказки по разметке</span>
                    <span class="formatting-toggle-icon">▼</span>
                </button>
                <div class="formatting-content" id="formattingContent" style="display: none;">
                    <div class="formatting-section">
                        <h4>🔸 HTML разметка</h4>
                        <div class="formatting-examples">
                            <div class="example">
                                <strong>Жирный текст:</strong> <code>&lt;b&gt;текст&lt;/b&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Курсив:</strong> <code>&lt;i&gt;текст&lt;/i&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Подчеркнутый:</strong> <code>&lt;u&gt;текст&lt;/u&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Зачеркнутый:</strong> <code>&lt;s&gt;текст&lt;/s&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Моноширинный:</strong> <code>&lt;code&gt;код&lt;/code&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка:</strong> <code>&lt;a href="url"&gt;текст&lt;/a&gt;</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка с упоминанием:</strong> <code>&lt;a href="tg://user?id=123"&gt;@username&lt;/a&gt;</code>
                            </div>
                        </div>
                    </div>
                    
                    <div class="formatting-section">
                        <h4>🔸 Markdown разметка</h4>
                        <div class="formatting-examples">
                            <div class="example">
                                <strong>Жирный текст:</strong> <code>*текст*</code> или <code>**текст**</code>
                            </div>
                            <div class="example">
                                <strong>Курсив:</strong> <code>_текст_</code>
                            </div>
                            <div class="example">
                                <strong>Моноширинный:</strong> <code>\`код\`</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка:</strong> <code>[текст](url)</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка с упоминанием:</strong> <code>[@username](tg://user?id=123)</code>
                            </div>
                        </div>
                    </div>
                    
                    <div class="formatting-section">
                        <h4>🔸 MarkdownV2 разметка</h4>
                        <div class="formatting-examples">
                            <div class="example">
                                <strong>Жирный текст:</strong> <code>*текст*</code>
                            </div>
                            <div class="example">
                                <strong>Курсив:</strong> <code>_текст_</code>
                            </div>
                            <div class="example">
                                <strong>Подчеркнутый:</strong> <code>__текст__</code>
                            </div>
                            <div class="example">
                                <strong>Зачеркнутый:</strong> <code>~текст~</code>
                            </div>
                            <div class="example">
                                <strong>Моноширинный:</strong> <code>\`код\`</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка:</strong> <code>[текст](url)</code>
                            </div>
                            <div class="example">
                                <strong>Ссылка с упоминанием:</strong> <code>[@username](tg://user?id=123)</code>
                            </div>
                            <div class="warning">
                                <strong>⚠️ Важно:</strong> В MarkdownV2 нужно экранировать специальные символы: <code>_ * [ ] ( ) ~ ` > # + - = | { } . !</code>
                            </div>
                        </div>
                    </div>
                    
                    <div class="formatting-tips">
                        <h4>💡 Полезные советы:</h4>
                        <ul>
                            <li>Выберите режим форматирования в поле "Режим форматирования"</li>
                            <li>HTML поддерживает больше возможностей форматирования</li>
                            <li>MarkdownV2 требует экранирования специальных символов</li>
                            <li>Теги пользователей ({first_name}, {username}) работают во всех режимах</li>
                            <li>Можно комбинировать форматирование с тегами: <code>&lt;b&gt;Привет, {first_name}!&lt;/b&gt;</code></li>
                        </ul>
                    </div>
                </div>
            </div>
            
            <!-- Выбор раздела и категории -->
            <div class="form-row">
                <div class="form-group">
                    <label for="section_id">Раздел *</label>
                    <select id="section_id" required>
                        <option value="">Выберите раздел</option>
                        ${sectionsOptions}
                    </select>
                </div>
                
                <div class="form-group">
                    <label for="category_id">Категория</label>
                    <select id="category_id">
                        <option value="">Без категории</option>
                        <!-- Категории будут загружены динамически -->
                    </select>
                </div>
            </div>
            
            <!-- Медиа-файлы -->
            <div class="form-section">
                <h4>📎 Медиа-файлы</h4>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="photo_file_id">📷 Фото</label>
                        <input type="text" id="photo_file_id" value="${postData.photo_file_id || ''}" placeholder="File ID или загрузить файл">
                        <input type="file" id="photo_file" accept="image/*" style="margin-top: 5px;">
                    </div>
                    
                    <div class="form-group">
                        <label for="video_file_id">🎥 Видео</label>
                        <input type="text" id="video_file_id" value="${postData.video_file_id || ''}" placeholder="File ID или загрузить файл">
                        <input type="file" id="video_file" accept="video/*" style="margin-top: 5px;">
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="document_file_id">📄 Документ</label>
                        <input type="text" id="document_file_id" value="${postData.document_file_id || ''}" placeholder="File ID или загрузить файл">
                        <input type="file" id="document_file" style="margin-top: 5px;">
                    </div>
                    
                    <div class="form-group">
                        <label for="audio_file_id">🎵 Аудио</label>
                        <input type="text" id="audio_file_id" value="${postData.audio_file_id || ''}" placeholder="File ID или загрузить файл">
                        <input type="file" id="audio_file" accept="audio/*" style="margin-top: 5px;">
                    </div>
                </div>
                
                <div class="form-group">
                    <label for="voice_file_id">🎤 Голосовое сообщение</label>
                    <input type="text" id="voice_file_id" value="${postData.voice_file_id || ''}" placeholder="File ID или загрузить файл">
                    <input type="file" id="voice_file" accept="audio/*" style="margin-top: 5px;">
                </div>
            </div>
            
            <!-- Кнопка и ссылка -->
            <div class="form-section">
                <h4>🔗 Кнопка действия</h4>
                
                <div class="form-group">
                    <label for="button_text">Текст кнопки</label>
                    <input type="text" id="button_text" value="${postData.button_text || ''}" placeholder="Например: Подробнее">
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="button_url">URL ссылка</label>
                        <input type="url" id="button_url" value="${postData.button_url || ''}" placeholder="https://example.com">
                    </div>
                    
                    <div class="form-group">
                        <label for="button_callback">Callback данные</label>
                        <input type="text" id="button_callback" value="${postData.button_callback || ''}" placeholder="callback_data">
                    </div>
                </div>
            </div>
            
            <!-- Настройки отображения -->
            <div class="form-section">
                <h4>⚙️ Настройки отображения</h4>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="order_index">Порядок отображения</label>
                        <input type="number" id="order_index" value="${postData.order_index || ''}" placeholder="Автоматически">
                    </div>
                    
                    <div class="form-group">
                        <label class="checkbox-label">
                            <input type="checkbox" id="is_active" ${postData.is_active ? 'checked' : ''}>
                            <span>Активный пост</span>
                        </label>
                    </div>
                </div>
                
                <div class="form-group">
                    <label class="checkbox-label">
                        <input type="checkbox" id="show_favorites_button" ${postData.show_favorites_button ? 'checked' : ''}>
                        <span>Показать кнопку "В избранное"</span>
                    </label>
                </div>
            </div>
            
            <!-- Кнопки управления -->
            <div class="form-actions">
                <button type="button" class="btn btn-secondary" onclick="window.postCreateModal.close()">Отмена</button>
                <button type="submit" class="btn btn-primary">
                    ${this.isEditMode ? 'Сохранить изменения' : 'Создать пост'}
                </button>
            </div>
        `;
    }
    
    /**
     * Загрузка разделов
     */
    async loadSections() {
        try {
            const response = await fetch('/api/sections');
            const data = await response.json();
            this.sections = data.sections || [];
        } catch (error) {
            console.error('Ошибка загрузки разделов:', error);
            this.sections = [];
        }
    }
    
    /**
     * Загрузка категорий для выбранного раздела
     */
    async loadCategoriesForSection(sectionId) {
        if (!sectionId) {
            this.updateCategoriesSelect([]);
            return;
        }
        
        try {
            const response = await fetch(`/api/categories?section_id=${sectionId}`);
            const data = await response.json();
            this.categories = data.categories || [];
            this.updateCategoriesSelect(this.categories);
        } catch (error) {
            console.error('Ошибка загрузки категорий:', error);
            this.categories = [];
            this.updateCategoriesSelect([]);
        }
    }
    
    /**
     * Обновление выпадающего списка категорий
     */
    updateCategoriesSelect(categories) {
        const categorySelect = document.getElementById('category_id');
        if (!categorySelect) return;
        
        // Сохраняем текущее значение
        const currentValue = categorySelect.value;
        
        // Очищаем и заполняем список
        categorySelect.innerHTML = '<option value="">Без категории</option>';
        
        categories.forEach(category => {
            const option = document.createElement('option');
            option.value = category.id;
            option.textContent = `${category.emoji || ''} ${category.title}`;
            categorySelect.appendChild(option);
        });
        
        // Восстанавливаем значение, если оно есть
        if (currentValue && categories.some(cat => cat.id == currentValue)) {
            categorySelect.value = currentValue;
        }
    }
    
    /**
     * Обработка загрузки файлов
     */
    handleFileUpload(input) {
        const file = input.files[0];
        if (!file) return;
        
        const fileType = input.id.replace('_file', '');
        const fileIdField = document.getElementById(`${fileType}_file_id`);
        
        if (fileIdField) {
            fileIdField.value = `📁 ${file.name}`;
            fileIdField.title = `Выбран файл: ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
        }
        
        // Вызываем пользовательский обработчик, если он есть
        if (this.options.onFileUpload) {
            this.options.onFileUpload(fileType, file, fileIdField);
        }
    }
    
    /**
     * Обработка отправки формы
     */
    async handleSubmit(event) {
        event.preventDefault();
        
        try {
            const formData = this.collectFormData();
            
            if (this.isEditMode) {
                await this.updatePost(formData);
            } else {
                await this.createPost(formData);
            }
            
            this.close();
            
            // Вызываем пользовательский обработчик
            if (this.options.onSave) {
                this.options.onSave(formData, this.isEditMode);
            }
            
        } catch (error) {
            console.error('Ошибка сохранения поста:', error);
            this.showMessage('Ошибка сохранения поста', 'error');
        }
    }
    
    /**
     * Сбор данных формы
     */
    collectFormData() {
        const form = document.getElementById('postCreateForm');
        const data = {};
        
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            if (input.type === 'checkbox') {
                data[input.id] = input.checked;
            } else if (input.type === 'number') {
                data[input.id] = parseInt(input.value) || null;
            } else if (input.id === 'category_id' && input.value === '') {
                data[input.id] = null;
            } else {
                data[input.id] = input.value;
            }
        });
        
        return data;
    }
    
    /**
     * Создание нового поста
     */
    async createPost(formData) {
        const response = await fetch('/api/contents', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка создания поста');
        }
        
        const result = await response.json();
        this.showMessage('Пост создан успешно', 'success');
        return result;
    }
    
    /**
     * Обновление существующего поста
     */
    async updatePost(formData) {
        const postId = formData.edit_id;
        delete formData.edit_id;
        
        const response = await fetch(`/api/contents/${postId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка обновления поста');
        }
        
        const result = await response.json();
        this.showMessage('Пост обновлен успешно', 'success');
        return result;
    }
    
    /**
     * Показ сообщения пользователю
     */
    showMessage(message, type = 'info') {
        // Используем существующую систему уведомлений
        if (window.showMessage) {
            window.showMessage(message, type);
        } else {
            console.log(`[${type.toUpperCase()}] ${message}`);
        }
    }
    
    /**
     * Переключение видимости подсказок по разметке
     */
    toggleFormattingHelp() {
        const content = document.getElementById('formattingContent');
        const icon = document.querySelector('.formatting-toggle-icon');
        
        if (content && icon) {
            if (content.style.display === 'none' || content.style.display === '') {
                content.style.display = 'block';
                icon.textContent = '▲';
                icon.style.transform = 'rotate(0deg)';
            } else {
                content.style.display = 'none';
                icon.textContent = '▼';
                icon.style.transform = 'rotate(0deg)';
            }
        }
    }
    
    /**
     * Вставка тега пользователя в текстовое поле
     */
    insertTag(tag) {
        const textarea = document.getElementById('text');
        if (textarea) {
            const start = textarea.selectionStart;
            const end = textarea.selectionEnd;
            const text = textarea.value;
            
            // Вставляем тег в позицию курсора
            const newText = text.substring(0, start) + tag + text.substring(end);
            textarea.value = newText;
            
            // Устанавливаем курсор после вставленного тега
            const newPosition = start + tag.length;
            textarea.setSelectionRange(newPosition, newPosition);
            textarea.focus();
            
            console.log(`Вставлен тег: ${tag}`);
        }
    }
    
    /**
     * Закрытие модального окна
     */
    close() {
        const modal = document.getElementById(this.options.containerId);
        if (modal) {
            modal.style.display = 'none';
        }
        
        // Вызываем пользовательский обработчик
        if (this.options.onCancel) {
            this.options.onCancel();
        }
    }
    
    /**
     * Статический метод для быстрого создания модального окна
     */
    static create(options = {}) {
        return new PostCreateModal(options);
    }
}

// Экспортируем класс для использования в других модулях
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PostCreateModal;
}

// Глобальная переменная для удобства использования
window.PostCreateModal = PostCreateModal;

// Глобальная функция для переключения подсказок по разметке
window.toggleFormattingHelp = function() {
    if (window.postCreateModal && window.postCreateModal.toggleFormattingHelp) {
        window.postCreateModal.toggleFormattingHelp();
    } else {
        // Fallback для случаев, когда модальное окно не инициализировано
        const content = document.getElementById('formattingContent');
        const icon = document.querySelector('.formatting-toggle-icon');
        
        if (content && icon) {
            if (content.style.display === 'none' || content.style.display === '') {
                content.style.display = 'block';
                icon.textContent = '▲';
                icon.style.transform = 'rotate(0deg)';
            } else {
                content.style.display = 'none';
                icon.textContent = '▼';
                icon.style.transform = 'rotate(0deg)';
            }
        }
    }
};

// Глобальная функция для вставки тегов пользователей
window.insertTag = function(tag) {
    if (window.postCreateModal && window.postCreateModal.insertTag) {
        window.postCreateModal.insertTag(tag);
    } else {
        // Fallback для случаев, когда модальное окно не инициализировано
        const textarea = document.getElementById('text');
        if (textarea) {
            const start = textarea.selectionStart;
            const end = textarea.selectionEnd;
            const text = textarea.value;
            
            // Вставляем тег в позицию курсора
            const newText = text.substring(0, start) + tag + text.substring(end);
            textarea.value = newText;
            
            // Устанавливаем курсор после вставленного тега
            const newPosition = start + tag.length;
            textarea.setSelectionRange(newPosition, newPosition);
            textarea.focus();
            
            console.log(`Вставлен тег: ${tag}`);
        }
    }
};
