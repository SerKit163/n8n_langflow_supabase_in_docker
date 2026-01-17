/**
 * Визуальный редактор форматирования текста для Telegram ботов
 * Поддерживает HTML, Markdown и MarkdownV2 форматы с автоматическим переключением
 */

class TextFormatEditor {
    constructor(textareaId, options = {}) {
        this.textarea = document.getElementById(textareaId);
        if (!this.textarea) {
            console.error(`TextFormatEditor: Element with id '${textareaId}' not found`);
            return;
        }

        // Конфигурация
        this.options = {
            format: options.format || 'html', // 'html', 'markdown' или 'markdownv2'
            buttons: options.buttons || ['bold', 'italic', 'underline', 'strikethrough', 'code', 'link', 'header'],
            showFormatSelector: options.showFormatSelector !== false,
            placeholder: options.placeholder || this.textarea.placeholder,
            rows: options.rows || this.textarea.rows || 6,
            onFormatChange: options.onFormatChange || null,
            onContentChange: options.onContentChange || null,
            ...options
        };

        this.currentFormat = this.options.format;
        this.container = null;
        this.toolbar = null;
        this.editorTextarea = null;
        
        this.init();
    }

    /**
     * Инициализация редактора
     */
    init() {
        this.createEditorContainer();
        this.createToolbar();
        this.createTextarea();
        this.bindEvents();
        this.updateButtonStates();
        
        // Уведомляем о создании
        if (this.options.onContentChange) {
            this.options.onContentChange(this.getValue());
        }
    }

    /**
     * Создание контейнера редактора
     */
    createEditorContainer() {
        this.container = document.createElement('div');
        this.container.className = 'text-format-editor';
        this.container.style.position = 'relative';
        
        // Заменяем оригинальный textarea
        this.textarea.parentNode.insertBefore(this.container, this.textarea);
        this.textarea.style.display = 'none';
        
        // Сохраняем ссылку на оригинальный элемент для совместимости
        this.container.originalTextarea = this.textarea;
    }

    /**
     * Создание панели инструментов
     */
    createToolbar() {
        this.toolbar = document.createElement('div');
        this.toolbar.className = 'format-toolbar';
        
        // Кнопки форматирования
        this.options.buttons.forEach(buttonType => {
            const button = this.createFormatButton(buttonType);
            this.toolbar.appendChild(button);
        });

        // Селектор формата
        if (this.options.showFormatSelector) {
            this.toolbar.appendChild(this.createFormatSelector());
        }

        this.container.appendChild(this.toolbar);
    }

    /**
     * Создание кнопки форматирования
     */
    createFormatButton(type) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'format-button';
        button.dataset.format = type;
        
        const buttonConfig = this.getButtonConfig(type);
        button.innerHTML = buttonConfig.icon;
        button.title = buttonConfig.title;
        
        return button;
    }

    /**
     * Конфигурация кнопок
     */
    getButtonConfig(type) {
        const configs = {
            bold: { icon: '<strong>B</strong>', title: 'Жирный текст' },
            italic: { icon: '<em>I</em>', title: 'Курсив' },
            underline: { icon: '<u>U</u>', title: 'Подчеркнутый текст' },
            strikethrough: { icon: '<s>S</s>', title: 'Зачеркнутый текст' },
            code: { icon: '<code>C</code>', title: 'Моноширинный текст' },
            link: { icon: '🔗', title: 'Ссылка' },
            header: { icon: 'H3', title: 'Заголовок' }
        };
        
        return configs[type] || { icon: type, title: type };
    }

    /**
     * Создание селектора формата
     */
    createFormatSelector() {
        const selector = document.createElement('select');
        selector.className = 'format-selector';
        
        const htmlOption = document.createElement('option');
        htmlOption.value = 'html';
        htmlOption.textContent = 'HTML';
        
        const markdownOption = document.createElement('option');
        markdownOption.value = 'markdown';
        markdownOption.textContent = 'Markdown';
        
        const markdownV2Option = document.createElement('option');
        markdownV2Option.value = 'markdownv2';
        markdownV2Option.textContent = 'MarkdownV2';
        
        selector.appendChild(htmlOption);
        selector.appendChild(markdownOption);
        selector.appendChild(markdownV2Option);
        selector.value = this.currentFormat;
        
        return selector;
    }

    /**
     * Создание textarea
     */
    createTextarea() {
        this.editorTextarea = document.createElement('textarea');
        this.editorTextarea.className = 'format-textarea';
        this.editorTextarea.placeholder = this.options.placeholder;
        this.editorTextarea.rows = this.options.rows;
        this.editorTextarea.value = this.textarea.value;
        
        this.container.appendChild(this.editorTextarea);
    }

    /**
     * Привязка событий
     */
    bindEvents() {
        // Клики по кнопкам форматирования
        this.toolbar.addEventListener('click', (e) => {
            if (e.target.classList.contains('format-button')) {
                const format = e.target.dataset.format;
                this.applyFormat(format);
            }
        });

        // Переключение формата
        const formatSelector = this.toolbar.querySelector('.format-selector');
        if (formatSelector) {
            formatSelector.addEventListener('change', (e) => {
                this.switchFormat(e.target.value);
            });
        }

        // Изменение текста
        this.editorTextarea.addEventListener('input', () => {
            this.syncWithOriginal();
            if (this.options.onContentChange) {
                this.options.onContentChange(this.getValue());
            }
        });

        // Выделение текста
        this.editorTextarea.addEventListener('select', () => {
            this.updateButtonStates();
        });

        // Фокус
        this.editorTextarea.addEventListener('focus', () => {
            this.updateButtonStates();
        });
    }

    /**
     * Применение форматирования
     */
    applyFormat(format) {
        const start = this.editorTextarea.selectionStart;
        const end = this.editorTextarea.selectionEnd;
        const selectedText = this.editorTextarea.value.substring(start, end);
        
        if (!selectedText && format !== 'link') {
            // Если ничего не выделено, показываем подсказку
            this.showFormatHint(format);
            return;
        }

        let formattedText = '';
        
        switch (format) {
            case 'bold':
                formattedText = this.formatText(selectedText, 
                    this.currentFormat === 'html' ? 'bold' : 
                    this.currentFormat === 'markdownv2' ? 'bold_mdv2' : 'bold_md');
                break;
            case 'italic':
                formattedText = this.formatText(selectedText, 
                    this.currentFormat === 'html' ? 'italic' : 
                    this.currentFormat === 'markdownv2' ? 'italic_mdv2' : 'italic_md');
                break;
            case 'underline':
                formattedText = this.formatText(selectedText, 
                    this.currentFormat === 'html' ? 'underline' : 
                    this.currentFormat === 'markdownv2' ? 'underline_mdv2' : 'underline_md');
                break;
            case 'strikethrough':
                formattedText = this.formatText(selectedText, 
                    this.currentFormat === 'html' ? 'strikethrough' : 
                    this.currentFormat === 'markdownv2' ? 'strikethrough_mdv2' : 'strikethrough_md');
                break;
            case 'code':
                formattedText = this.formatText(selectedText, 
                    this.currentFormat === 'html' ? 'code' : 
                    this.currentFormat === 'markdownv2' ? 'code_mdv2' : 'code_md');
                break;
            case 'header':
                formattedText = this.formatText(selectedText, 
                    this.currentFormat === 'html' ? 'header' : 
                    this.currentFormat === 'markdownv2' ? 'header_mdv2' : 'header_md');
                break;
            case 'link':
                this.insertLink();
                return;
        }

        // Вставляем отформатированный текст
        const before = this.editorTextarea.value.substring(0, start);
        const after = this.editorTextarea.value.substring(end);
        
        this.editorTextarea.value = before + formattedText + after;
        
        // Устанавливаем курсор после вставленного текста
        const newCursorPos = start + formattedText.length;
        this.editorTextarea.setSelectionRange(newCursorPos, newCursorPos);
        this.editorTextarea.focus();
        
        this.syncWithOriginal();
        this.updateButtonStates();
    }

    /**
     * Форматирование текста
     */
    formatText(text, formatType) {
        const formats = {
            // HTML форматы
            bold: `<b>${text}</b>`,
            italic: `<i>${text}</i>`,
            underline: `<u>${text}</u>`,
            strikethrough: `<s>${text}</s>`,
            code: `<code>${text}</code>`,
            header: `<h3>${text}</h3>`,
            
            // Markdown форматы
            bold_md: `**${text}**`,
            italic_md: `*${text}*`,
            underline_md: `__${text}__`,
            strikethrough_md: `~~${text}~~`,
            code_md: `\`${text}\``,
            header_md: `### ${text}`,
            
            // MarkdownV2 форматы (с экранированием спецсимволов)
            bold_mdv2: `*${this.escapeMarkdownV2(text)}*`,
            italic_mdv2: `_${this.escapeMarkdownV2(text)}_`,
            underline_mdv2: `__${this.escapeMarkdownV2(text)}__`,
            strikethrough_mdv2: `~${this.escapeMarkdownV2(text)}~`,
            code_mdv2: `\`${text}\``,
            header_mdv2: `*${this.escapeMarkdownV2(text)}*`  // MarkdownV2 не поддерживает заголовки, используем жирный
        };
        
        return formats[formatType] || text;
    }

    /**
     * Вставка ссылки
     */
    insertLink() {
        const url = prompt('Введите URL:', 'https://');
        if (!url || url === 'https://') return;
        
        const text = prompt('Введите текст ссылки:', 'Ссылка');
        if (!text) return;
        
        const linkText = this.currentFormat === 'html' 
            ? `<a href="${url}">${text}</a>`
            : this.currentFormat === 'markdownv2'
            ? `[${this.escapeMarkdownV2(text)}](${this.escapeMarkdownV2(url)})`
            : `[${text}](${url})`;
        
        const start = this.editorTextarea.selectionStart;
        const before = this.editorTextarea.value.substring(0, start);
        const after = this.editorTextarea.value.substring(this.editorTextarea.selectionEnd);
        
        this.editorTextarea.value = before + linkText + after;
        
        const newCursorPos = start + linkText.length;
        this.editorTextarea.setSelectionRange(newCursorPos, newCursorPos);
        this.editorTextarea.focus();
        
        this.syncWithOriginal();
    }

    /**
     * Переключение формата
     */
    switchFormat(newFormat) {
        if (newFormat === this.currentFormat) return;
        
        const currentText = this.editorTextarea.value;
        const convertedText = this.convertFormat(this.currentFormat, newFormat, currentText);
        
        this.editorTextarea.value = convertedText;
        this.currentFormat = newFormat;
        
        this.syncWithOriginal();
        this.updateButtonStates();
        
        if (this.options.onFormatChange) {
            this.options.onFormatChange(newFormat);
        }
    }

    /**
     * Конвертация между форматами
     */
    convertFormat(fromFormat, toFormat, text) {
        if (fromFormat === toFormat) return text;
        
        let convertedText = text;
        
        // HTML conversions
        if (fromFormat === 'html' && toFormat === 'markdown') {
            convertedText = this.convertHTMLToMarkdown(text);
        } else if (fromFormat === 'html' && toFormat === 'markdownv2') {
            convertedText = this.convertHTMLToMarkdownV2(text);
        }
        // Markdown conversions
        else if (fromFormat === 'markdown' && toFormat === 'html') {
            convertedText = this.convertMarkdownToHTML(text);
        } else if (fromFormat === 'markdown' && toFormat === 'markdownv2') {
            convertedText = this.convertMarkdownToMarkdownV2(text);
        }
        // MarkdownV2 conversions
        else if (fromFormat === 'markdownv2' && toFormat === 'html') {
            convertedText = this.convertMarkdownV2ToHTML(text);
        } else if (fromFormat === 'markdownv2' && toFormat === 'markdown') {
            convertedText = this.convertMarkdownV2ToMarkdown(text);
        }
        
        return convertedText;
    }

    /**
     * Конвертация HTML в Markdown
     */
    convertHTMLToMarkdown(htmlText) {
        return htmlText
            .replace(/<b>(.*?)<\/b>/g, '**$1**')
            .replace(/<strong>(.*?)<\/strong>/g, '**$1**')
            .replace(/<i>(.*?)<\/i>/g, '*$1*')
            .replace(/<em>(.*?)<\/em>/g, '*$1*')
            .replace(/<u>(.*?)<\/u>/g, '__$1__')
            .replace(/<s>(.*?)<\/s>/g, '~~$1~~')
            .replace(/<del>(.*?)<\/del>/g, '~~$1~~')
            .replace(/<code>(.*?)<\/code>/g, '`$1`')
            .replace(/<h3>(.*?)<\/h3>/g, '### $1')
            .replace(/<a href="([^"]*)">(.*?)<\/a>/g, '[$2]($1)');
    }

    /**
     * Конвертация Markdown в HTML
     */
    convertMarkdownToHTML(markdownText) {
        return markdownText
            .replace(/\*\*(.*?)\*\*/g, '<b>$1</b>')
            .replace(/\*(.*?)\*/g, '<i>$1</i>')
            .replace(/__(.*?)__/g, '<u>$1</u>')
            .replace(/~~(.*?)~~/g, '<s>$1</s>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/### (.*?)$/gm, '<h3>$1</h3>')
            .replace(/\[(.*?)\]\((.*?)\)/g, '<a href="$2">$1</a>');
    }

    /**
     * Показ подсказки по форматированию
     */
    showFormatHint(format) {
        const hints = {
            bold: 'Выделите текст и нажмите кнопку для применения жирного шрифта',
            italic: 'Выделите текст и нажмите кнопку для применения курсива',
            underline: 'Выделите текст и нажмите кнопку для подчеркивания',
            strikethrough: 'Выделите текст и нажмите кнопку для зачеркивания',
            code: 'Выделите текст и нажмите кнопку для моноширинного шрифта',
            header: 'Выделите текст и нажмите кнопку для создания заголовка',
            link: 'Нажмите кнопку для вставки ссылки'
        };
        
        alert(hints[format] || 'Выделите текст для применения форматирования');
    }

    /**
     * Обновление состояний кнопок
     */
    updateButtonStates() {
        const buttons = this.toolbar.querySelectorAll('.format-button');
        buttons.forEach(button => {
            button.classList.remove('active');
        });
    }

    /**
     * Синхронизация с оригинальным textarea
     */
    syncWithOriginal() {
        this.textarea.value = this.editorTextarea.value;
        
        // Триггерим событие change для совместимости
        const event = new Event('change', { bubbles: true });
        this.textarea.dispatchEvent(event);
    }

    /**
     * Получение значения
     */
    getValue() {
        return this.editorTextarea.value;
    }

    /**
     * Установка значения
     */
    setValue(value) {
        this.editorTextarea.value = value || '';
        this.syncWithOriginal();
    }

    /**
     * Получение текущего формата
     */
    getFormat() {
        return this.currentFormat;
    }

    /**
     * Установка формата
     */
    setFormat(format) {
        this.switchFormat(format);
    }

    /**
     * Фокус на редакторе
     */
    focus() {
        this.editorTextarea.focus();
    }

    /**
     * Уничтожение редактора
     */
    destroy() {
        if (this.container && this.container.parentNode) {
            this.container.parentNode.removeChild(this.container);
        }
        if (this.textarea) {
            this.textarea.style.display = '';
        }
    }

    /**
     * Экранирование специальных символов для MarkdownV2
     */
    escapeMarkdownV2(text) {
        if (!text) return text;
        // Экранируем специальные символы MarkdownV2: _*[]()~`>#+-=|{}.!
        return text.replace(/([_*\[\]()~`>#+=|{}.!-])/g, '\\$1');
    }

    /**
     * Конвертация HTML в MarkdownV2
     */
    convertHTMLToMarkdownV2(htmlText) {
        if (!htmlText) return htmlText;
        
        let result = htmlText;
        
        // Заменяем HTML теги на MarkdownV2
        result = result.replace(/<b>(.*?)<\/b>/gi, '*$1*');
        result = result.replace(/<strong>(.*?)<\/strong>/gi, '*$1*');
        result = result.replace(/<i>(.*?)<\/i>/gi, '_$1_');
        result = result.replace(/<em>(.*?)<\/em>/gi, '_$1_');
        result = result.replace(/<u>(.*?)<\/u>/gi, '__$1__');
        result = result.replace(/<s>(.*?)<\/s>/gi, '~$1~');
        result = result.replace(/<strike>(.*?)<\/strike>/gi, '~$1~');
        result = result.replace(/<del>(.*?)<\/del>/gi, '~$1~');
        result = result.replace(/<code>(.*?)<\/code>/gi, '`$1`');
        result = result.replace(/<h[1-6]>(.*?)<\/h[1-6]>/gi, '*$1*'); // Заголовки как жирный текст
        result = result.replace(/<a href="([^"]*?)">(.*?)<\/a>/gi, '[$2]($1)');
        
        return result;
    }

    /**
     * Конвертация MarkdownV2 в HTML
     */
    convertMarkdownV2ToHTML(mdv2Text) {
        if (!mdv2Text) return mdv2Text;
        
        let result = mdv2Text;
        
        // Заменяем MarkdownV2 на HTML
        result = result.replace(/\*([^*]+)\*/g, '<b>$1</b>');
        result = result.replace(/_([^_]+)_/g, '<i>$1</i>');
        result = result.replace(/__([^_]+)__/g, '<u>$1</u>');
        result = result.replace(/~([^~]+)~/g, '<s>$1</s>');
        result = result.replace(/`([^`]+)`/g, '<code>$1</code>');
        result = result.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>');
        
        return result;
    }

    /**
     * Конвертация Markdown в MarkdownV2
     */
    convertMarkdownToMarkdownV2(mdText) {
        if (!mdText) return mdText;
        
        let result = mdText;
        
        // Заменяем Markdown на MarkdownV2
        result = result.replace(/\*\*([^*]+)\*\*/g, '*$1*'); // Жирный
        result = result.replace(/~~([^~]+)~~/g, '~$1~'); // Зачеркнутый
        result = result.replace(/### (.*)/g, '*$1*'); // Заголовки как жирный
        
        return result;
    }

    /**
     * Конвертация MarkdownV2 в Markdown
     */
    convertMarkdownV2ToMarkdown(mdv2Text) {
        if (!mdv2Text) return mdv2Text;
        
        let result = mdv2Text;
        
        // Заменяем MarkdownV2 на Markdown
        result = result.replace(/\*([^*]+)\*/g, '**$1**'); // Жирный
        result = result.replace(/~([^~]+)~/g, '~~$1~~'); // Зачеркнутый
        
        return result;
    }
}

/**
 * Утилиты для работы с редактором
 */
const TextFormatEditorUtils = {
    /**
     * Инициализация всех редакторов на странице
     */
    initAll() {
        const textareas = document.querySelectorAll('[data-format-editor]');
        const editors = [];
        
        textareas.forEach(textarea => {
            const options = JSON.parse(textarea.dataset.formatEditor || '{}');
            const editor = new TextFormatEditor(textarea.id, options);
            editors.push(editor);
        });
        
        return editors;
    },

    /**
     * Создание редактора для существующего textarea
     */
    createForTextarea(textareaId, options = {}) {
        return new TextFormatEditor(textareaId, options);
    },

    /**
     * Конвертация текста между форматами
     */
    convertText(text, fromFormat, toFormat) {
        const editor = new TextFormatEditor('temp', { format: fromFormat });
        return editor.convertFormat(fromFormat, toFormat, text);
    }
};

// Экспорт для использования в других модулях
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { TextFormatEditor, TextFormatEditorUtils };
}

// Глобальный доступ
window.TextFormatEditor = TextFormatEditor;
window.TextFormatEditorUtils = TextFormatEditorUtils;
