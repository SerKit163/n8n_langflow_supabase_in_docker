# ✅ Обновление системы пользовательских тегов - CRUD + новая структура

## 🎯 **Что сделано:**

### **1. ✅ Переделана структура пользовательских тегов**

**Новая структура:**
- **Ключ тега** (`tag_name`) - техническое название (например: `phone`)
- **Название отображения** (`display_name`) - русское название (например: `Телефон`)
- **Значение** (`tag_value`) - фактическое значение (например: `89053000317`)

### **2. ✅ Обновлена логика вставки тегов**

**Было:**
- При выборе тега "Телефон" вставлялся `{phone}`
- В тексте отображался `{phone}`

**Стало:**
- При выборе тега "Телефон" вставляется `89053000317`
- В тексте отображается фактическое значение

### **3. ✅ Добавлены CRUD операции**

**В настройках (Бот → Связь):**
- ➕ Кнопка "Добавить тег"
- ✏️ Кнопки редактирования для каждого тега
- 🗑️ Кнопки удаления для каждого тега

**В создании поста:**
- ➕ Кнопка "Добавить тег"
- Клик по тегу вставляет его значение в текст

### **4. ✅ Обновлено отображение тегов**

**В настройках:**
- Показывается полная информация с кнопками управления
- Код тега `{phone}`, название "Телефон", значение "89053000317"

**В создании поста:**
- Показывается только название и значение
- Убрано отображение кода тега `{phone}`
- Клик по тегу вставляет значение в текст

## 🎨 **Как это выглядит:**

### **В настройках (Бот → Связь):**

```
🏷️ Управление тегами                    [➕ Добавить тег]

┌─────────────────────────────────────────────────────────┐
│ {phone}    Телефон                    [✏️] [🗑️]        │
│           89053000317                                   │
│           Контактный телефон компании                   │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ {telegram} Telegram                    [✏️] [🗑️]        │
│           @mycompany                                     │
│           Наш Telegram канал                            │
└─────────────────────────────────────────────────────────┘
```

### **В создании поста:**

```
🏷️ Пользовательские теги                [➕ Добавить тег]

┌─────────────────────────────────────────────────────────┐
│ Телефон                                                 │
│ 89053000317                                             │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ Telegram                                                │
│ @mycompany                                              │
└─────────────────────────────────────────────────────────┘
```

## 🔧 **Технические изменения:**

### **1. Обновлен TagManager (js/tag_manager.js):**

```javascript
// Новая логика вставки тегов
const tagClickAction = this.insertTagFunction 
    ? `${this.insertTagFunction.name}('${tag.tag_value}')`  // Вставляем значение
    : `${instanceId}.copyToClipboard('{${tag.tag_name}}')`;

// Обновленное отображение в постах
if (this.container.id === 'postCustomTagsContainer') {
    return `
    <div class="tag-item" onclick="${tagClickAction}" title="Нажмите, чтобы вставить значение в текст">
        <div class="tag-info">
            <div class="tag-details">
                <strong>${tag.display_name}</strong>      <!-- Только название -->
                <span class="tag-value">${tag.tag_value}</span>  <!-- И значение -->
            </div>
        </div>
    </div>
    `;
}
```

### **2. Обновлена функция insertPostTag (admin_panel_improved.html):**

```javascript
function insertPostTag(tagValue) {
    // tagValue приходит как значение тега (например: "89053000317")
    const textarea = document.getElementById('postText');
    if (textarea) {
        const start = textarea.selectionStart;
        const end = textarea.selectionEnd;
        const text = textarea.value;
        const before = text.substring(0, start);
        const after = text.substring(end);
        
        textarea.value = before + tagValue + after;  // Вставляем значение
        textarea.focus();
        textarea.setSelectionRange(start + tagValue.length, start + tagValue.length);
    }
}
```

### **3. Добавлены кнопки CRUD:**

**В настройках:**
```html
<div class="tag-management-header">
    <h4>🏷️ Управление тегами</h4>
    <button class="btn btn-primary btn-sm" onclick="tagManager.openCreateModal()">
        ➕ Добавить тег
    </button>
</div>
```

**В создании поста:**
```html
<div class="custom-tags-header">
    <h4>🏷️ Пользовательские теги</h4>
    <button type="button" class="btn btn-primary btn-sm" onclick="postTagManager.openCreateModal()">
        ➕ Добавить тег
    </button>
</div>
```

### **4. Обновлены CSS стили (css/tag_manager.css):**

```css
/* Управление тегами в настройках */
.tag-management-section {
    margin-top: 20px;
    padding: 15px;
    background: #f8f9fa;
    border-radius: 8px;
    border: 1px solid #e9ecef;
}

.tag-management-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 15px;
}

/* Упрощенное отображение тегов в постах */
.custom-tags-section .tag-item {
    padding: 8px;
    margin: 5px 0;
    border: 1px solid #90caf9;
    border-radius: 6px;
    background: #f8f9fa;
    cursor: pointer;
    transition: all 0.2s;
}

.custom-tags-section .tag-item:hover {
    background: #e3f2fd;
    border-color: #42a5f5;
    transform: translateY(-1px);
}

.custom-tags-section .tag-value {
    display: block;
    color: #666;
    font-size: 12px;
    margin-top: 2px;
    font-family: monospace;
    background: #fff;
    padding: 2px 6px;
    border-radius: 3px;
    border: 1px solid #e0e0e0;
}
```

## 🎯 **Результат:**

### **Теперь при использовании тегов:**

1. **✅ Создание тега** - вводим название "Телефон", ключ "phone", значение "89053000317"
2. **✅ Отображение** - показывается "Телефон" и "89053000317"
3. **✅ Вставка** - клик по тегу вставляет "89053000317" в текст поста
4. **✅ Редактирование** - можно изменить любой тег через кнопку ✏️
5. **✅ Удаление** - можно удалить тег через кнопку 🗑️
6. **✅ CRUD операции** - доступны в настройках и создании поста

### **Пример использования:**

1. Создаем тег: "Телефон" → ключ: "phone" → значение: "89053000317"
2. В тексте поста пишем: "Свяжитесь с нами: "
3. Кликаем по тегу "Телефон"
4. В текст вставляется: "Свяжитесь с нами: 89053000317"
5. Пользователь видит в боте: "Свяжитесь с нами: 89053000317"

---

**Дата обновления:** 2025-10-08  
**Статус:** ✅ Система тегов полностью переработана!

**Теперь пользовательские теги работают корректно с CRUD операциями!**
