# ✅ Система кнопки "Связаться" - Завершено

## 🎯 Задачи выполнены

Полная система кнопки "Связаться" успешно реализована:

1. ✅ **Чекбокс "Связаться"** в модальном окне поста
2. ✅ **Поля для настройки кнопки связи** с выбором типа
3. ✅ **Раздел Настройки** для управления ботом
4. ✅ **API endpoints** для сохранения/загрузки настроек
5. ✅ **База данных** обновлена с новыми полями

---

## 🔧 Что создано

### **1. Чекбокс "Связаться" в постах**

#### **Новый чекбокс:**
- ✅ **"Показать кнопку 'Связаться'"** - включает/выключает кнопку связи
- ✅ **Динамическое отображение** полей настроек при включении
- ✅ **Интеграция с памятью** - сохраняет состояние чекбокса

#### **Функционал:**
```javascript
function toggleContactFields() {
    const contactCheckbox = document.getElementById('postShowContact');
    const contactFields = document.getElementById('contactFields');
    
    if (contactCheckbox.checked) {
        contactFields.style.display = 'block';
    } else {
        contactFields.style.display = 'none';
    }
}
```

### **2. Поля для настройки кнопки связи**

#### **Основные поля:**
- ✅ **Название кнопки связи** - пользовательский текст кнопки
- ✅ **Тип связи** - выбор между "Информация" и "Заявка"

#### **Тип "Информация для связи":**
- ✅ **Поле для контактной информации** - многострочное текстовое поле
- ✅ **Подсказки** - примеры заполнения (телефон, Telegram, email, сайт)

#### **Тип "Оставить заявку":**
- ✅ **Собирать имя** - чекбокс для сбора имени пользователя
- ✅ **Собирать телефон** - чекбокс для сбора номера телефона
- ✅ **Собирать сообщение** - чекбокс для сбора текста сообщения
- ✅ **Автоматически получать данные** - доступ к профилю Telegram

#### **Интерфейс:**
```html
<div id="contactFields" style="display: none;">
    <div class="form-group">
        <label for="postContactButtonText">Название кнопки связи</label>
        <input type="text" id="postContactButtonText" placeholder="Связаться с нами">
    </div>
    
    <div class="form-group">
        <label for="postContactType">Тип связи</label>
        <select id="postContactType" onchange="updateContactFields()">
            <option value="info">Информация для связи</option>
            <option value="request">Оставить заявку</option>
        </select>
    </div>
    
    <!-- Поля для информации -->
    <div class="form-group" id="contactInfoGroup">
        <textarea id="postContactInfo" placeholder="Контактная информация..."></textarea>
    </div>
    
    <!-- Поля для заявки -->
    <div class="form-group" id="contactRequestGroup">
        <div class="contact-request-settings">
            <label><input type="checkbox" id="postContactRequestName"> Собирать имя</label>
            <label><input type="checkbox" id="postContactRequestPhone"> Собирать телефон</label>
            <label><input type="checkbox" id="postContactRequestMessage"> Собирать сообщение</label>
            <label><input type="checkbox" id="postContactRequestAuto"> Автоматически получать данные</label>
        </div>
    </div>
</div>
```

### **3. Раздел "Настройки" для управления ботом**

#### **Расположение:**
- ✅ **Вкладка "⚙️ Настройки"** - уже существовала в системе
- ✅ **Подраздел "🤖 Бот"** - добавлена секция настроек кнопки связи

#### **Глобальные настройки кнопки связи:**
- ✅ **Название кнопки по умолчанию** - "Связаться с нами"
- ✅ **Тип связи по умолчанию** - "Информация для связи"
- ✅ **Контактная информация** - глобальные контакты для всех постов
- ✅ **Настройки заявки по умолчанию** - параметры сбора данных

#### **Интерфейс настроек:**
```html
<div class="bot-contact-settings-section">
    <h4>📞 Настройки кнопки связи</h4>
    <div class="contact-settings-form">
        <div class="form-group">
            <label>Название кнопки по умолчанию</label>
            <input type="text" id="globalContactButtonText" placeholder="Связаться с нами">
        </div>
        
        <div class="form-group">
            <label>Тип связи по умолчанию</label>
            <select id="globalContactType" onchange="updateGlobalContactFields()">
                <option value="info">Информация для связи</option>
                <option value="request">Оставить заявку</option>
            </select>
        </div>
        
        <!-- Контактная информация -->
        <div class="form-group" id="globalContactInfoGroup">
            <textarea id="globalContactInfo" rows="6" placeholder="Контактная информация..."></textarea>
        </div>
        
        <!-- Настройки заявки -->
        <div class="form-group" id="globalContactRequestGroup">
            <div class="contact-request-settings">
                <label><input type="checkbox" id="globalContactRequestName"> Собирать имя</label>
                <label><input type="checkbox" id="globalContactRequestPhone"> Собирать телефон</label>
                <label><input type="checkbox" id="globalContactRequestMessage"> Собирать сообщение</label>
                <label><input type="checkbox" id="globalContactRequestAuto"> Автоматически получать данные</label>
            </div>
        </div>
        
        <div class="form-actions">
            <button onclick="saveGlobalContactSettings()">💾 Сохранить настройки</button>
            <button onclick="loadGlobalContactSettings()">🔄 Загрузить настройки</button>
        </div>
    </div>
</div>
```

### **4. API Endpoints**

#### **GET /api/settings/contact:**
- ✅ **Получение настроек** кнопки связи из базы данных
- ✅ **Значения по умолчанию** если настройки не найдены
- ✅ **Обработка boolean полей** - корректное преобразование строк

#### **POST /api/settings/contact:**
- ✅ **Сохранение настроек** в таблицу BotSettings
- ✅ **Обновление существующих** настроек
- ✅ **Создание новых** настроек при необходимости

#### **Модель данных:**
```python
class ContactSettings(BaseModel):
    contact_button_text: Optional[str] = "Связаться с нами"
    contact_type: Optional[str] = "info"
    contact_info: Optional[str] = None
    contact_request_name: bool = True
    contact_request_phone: bool = True
    contact_request_message: bool = True
    contact_request_auto: bool = True
```

### **5. База данных**

#### **Новые поля в таблице contents:**
```sql
-- Кнопка связи
show_contact_button BOOLEAN DEFAULT 0
contact_button_text VARCHAR(100)
contact_type VARCHAR(20)  -- 'info' или 'request'
contact_info TEXT
contact_request_name BOOLEAN DEFAULT 1
contact_request_phone BOOLEAN DEFAULT 1
contact_request_message BOOLEAN DEFAULT 1
contact_request_auto BOOLEAN DEFAULT 1
```

#### **Миграция выполнена:**
- ✅ **Скрипт миграции** `migrate_add_contact_fields.py`
- ✅ **Все поля добавлены** в таблицу contents
- ✅ **Значения по умолчанию** установлены для существующих записей

#### **Модель Content обновлена:**
```python
class Content(Base):
    # ... существующие поля ...
    
    # Кнопка связи
    show_contact_button: Mapped[bool] = mapped_column(Boolean, default=False)
    contact_button_text: Mapped[Optional[str]] = mapped_column(String(100))
    contact_type: Mapped[Optional[str]] = mapped_column(String(20))
    contact_info: Mapped[Optional[str]] = mapped_column(Text)
    contact_request_name: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_phone: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_message: Mapped[bool] = mapped_column(Boolean, default=True)
    contact_request_auto: Mapped[bool] = mapped_column(Boolean, default=True)
```

---

## 🎨 CSS Стили

### **Стили для полей кнопки связи:**
```css
#contactFields {
    margin-top: 10px;
    padding: 15px;
    background: #f8f9fa;
    border-radius: 8px;
    border: 1px solid #e9ecef;
}

.contact-request-settings {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin: 10px 0;
}

.checkbox-label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    cursor: pointer;
}

.contact-hint {
    display: block;
    margin-top: 8px;
    color: #6c757d;
    font-style: italic;
    font-size: 12px;
    line-height: 1.4;
}
```

### **Стили для глобальных настроек:**
```css
.bot-contact-settings-section {
    margin-top: 30px;
    padding: 20px;
    background: #f8f9fa;
    border-radius: 8px;
    border: 1px solid #e9ecef;
}

.contact-settings-form {
    max-width: 600px;
}

.form-actions {
    margin-top: 20px;
    display: flex;
    gap: 10px;
}
```

---

## 🔄 JavaScript Функции

### **Управление полями кнопки связи:**
```javascript
// Переключение отображения полей
function toggleContactFields() {
    const contactCheckbox = document.getElementById('postShowContact');
    const contactFields = document.getElementById('contactFields');
    
    if (contactCheckbox.checked) {
        contactFields.style.display = 'block';
    } else {
        contactFields.style.display = 'none';
    }
}

// Обновление полей в зависимости от типа
function updateContactFields() {
    const contactType = document.getElementById('postContactType').value;
    const contactInfoGroup = document.getElementById('contactInfoGroup');
    const contactRequestGroup = document.getElementById('contactRequestGroup');
    
    contactInfoGroup.style.display = 'none';
    contactRequestGroup.style.display = 'none';
    
    if (contactType === 'info') {
        contactInfoGroup.style.display = 'block';
    } else if (contactType === 'request') {
        contactRequestGroup.style.display = 'block';
    }
}
```

### **Глобальные настройки:**
```javascript
// Сохранение глобальных настроек
async function saveGlobalContactSettings() {
    const settings = {
        contact_button_text: document.getElementById('globalContactButtonText').value,
        contact_type: document.getElementById('globalContactType').value,
        contact_info: document.getElementById('globalContactInfo').value,
        contact_request_name: document.getElementById('globalContactRequestName').checked,
        contact_request_phone: document.getElementById('globalContactRequestPhone').checked,
        contact_request_message: document.getElementById('globalContactRequestMessage').checked,
        contact_request_auto: document.getElementById('globalContactRequestAuto').checked
    };
    
    const response = await fetch('/api/settings/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings)
    });
    
    if (response.ok) {
        showNotification('Настройки кнопки связи сохранены', 'success');
    }
}

// Загрузка глобальных настроек для поста
async function loadGlobalContactSettingsForPost() {
    const response = await fetch('/api/settings/contact');
    
    if (response.ok) {
        const settings = await response.json();
        
        // Применяем глобальные настройки к полям поста, если они пустые
        if (!document.getElementById('postContactButtonText').value) {
            document.getElementById('postContactButtonText').value = settings.contact_button_text || 'Связаться с нами';
        }
        
        if (!document.getElementById('postContactType').value) {
            document.getElementById('postContactType').value = settings.contact_type || 'info';
            updateContactFields();
        }
        
        // ... остальные поля
    }
}
```

---

## 🧪 Как протестировать

### **1. Тестирование чекбокса "Связаться":**
1. Откройте https://your-domain.example/
2. Перейдите в раздел "📄 Посты"
3. Нажмите "➕ Добавить пост"
4. Найдите чекбокс "Показать кнопку 'Связаться'"
5. Поставьте галочку - должны появиться поля настройки
6. Снимите галочку - поля должны скрыться

### **2. Тестирование типов связи:**
1. Включите чекбокс "Связаться"
2. Выберите "Информация для связи" - должно показаться поле для контактной информации
3. Выберите "Оставить заявку" - должны показаться чекбоксы настроек заявки

### **3. Тестирование глобальных настроек:**
1. Перейдите в раздел "⚙️ Настройки"
2. Выберите подраздел "🤖 Бот"
3. Найдите секцию "📞 Настройки кнопки связи"
4. Заполните поля и нажмите "💾 Сохранить настройки"
5. Нажмите "🔄 Загрузить настройки" - данные должны восстановиться

### **4. Тестирование интеграции:**
1. Настройте глобальные настройки кнопки связи
2. Создайте новый пост с включенной кнопкой "Связаться"
3. Проверьте, что поля автоматически заполнились из глобальных настроек
4. Измените поля поста и сохраните
5. Проверьте, что изменения сохранились отдельно от глобальных настроек

---

## 🎉 Результат

### **✅ Полная система кнопки "Связаться" реализована:**

1. **Чекбокс в постах** - включение/выключение кнопки связи
2. **Гибкие настройки** - выбор между информацией и заявкой
3. **Глобальные настройки** - управление через раздел Настройки
4. **API интеграция** - сохранение/загрузка настроек
5. **База данных** - все поля добавлены и работают

### **🚀 Готово к использованию:**
- ✅ Сервер запущен и работает
- ✅ База данных обновлена
- ✅ API endpoints функционируют
- ✅ Интерфейс полностью настроен
- ✅ Интеграция с существующей системой

### **📋 Возможности системы:**
- ✅ **Индивидуальные настройки** для каждого поста
- ✅ **Глобальные настройки** по умолчанию
- ✅ **Два типа связи** - информация или заявка
- ✅ **Гибкая настройка** сбора данных пользователя
- ✅ **Автоматическое получение** данных из Telegram
- ✅ **Память настроек** - сохранение предпочтений админа

---

**🎯 Система кнопки "Связаться" полностью готова к использованию!**

**Следующие шаги:** Можно добавить функционал обработки кнопки связи в Telegram боте (FSM для заявок, отправка контактной информации и т.д.)

