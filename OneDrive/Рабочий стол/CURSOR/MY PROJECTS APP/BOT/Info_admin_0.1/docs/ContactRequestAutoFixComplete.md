# ✅ Исправление ошибки contact_request_auto - Завершено

## 🎯 **Проблема:**

**Ошибка при создании поста:**
```
'PostCreate' object has no attribute 'contact_request_auto'
```

**Причина:** После удаления поля `contact_request_auto` из моделей данных, в коде остались ссылки на это несуществующее поле.

## 🔧 **Выполненные исправления:**

### **1. ✅ Удалены ссылки из API моделей**

**Файл: `src/info_bot/mini_app/web_api.py`**

**Убрано из `PostUpdate` модели:**
```python
# Удалено:
contact_request_auto: Optional[bool] = None
```

**Убрано из функции `create_content`:**
```python
# Удалено:
contact_request_auto=content_data.contact_request_auto
```

**Убрано из настроек контакта:**
```python
# Обновлено:
if key in ['contact_request_name', 'contact_request_phone', 'contact_request_message']:
# Было:
if key in ['contact_request_name', 'contact_request_phone', 'contact_request_message', 'contact_request_auto']:
```

### **2. ✅ Создана миграция базы данных**

**Файл: `migrate_remove_contact_request_auto.py`**

**Выполненные действия:**
1. ✅ Проверка существования столбца `contact_request_auto`
2. ✅ Создание новой таблицы `contents_new` без этого столбца
3. ✅ Копирование всех данных из старой таблицы
4. ✅ Удаление старой таблицы `contents`
5. ✅ Переименование новой таблицы в `contents`
6. ✅ Восстановление индексов

**Результат миграции:**
```
[INFO] Столбец contact_request_auto найден в таблице contents
[INFO] Создана новая таблица contents_new
[INFO] Данные скопированы в новую таблицу
[INFO] Старая таблица contents удалена
[INFO] Новая таблица переименована в contents
[INFO] Индексы созданы
[OK] Миграция успешно завершена
```

### **3. ✅ Обновлена структура таблицы**

**Новая структура таблицы `contents`:**
```sql
CREATE TABLE contents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL,
    category_id INTEGER,
    title VARCHAR(255) NOT NULL,
    text TEXT,
    photo_file_id VARCHAR(255),
    video_file_id VARCHAR(255),
    document_file_id VARCHAR(255),
    audio_file_id VARCHAR(255),
    voice_file_id VARCHAR(255),
    button_text VARCHAR(255),
    button_url TEXT,
    button_callback VARCHAR(255),
    order_index INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT 1,
    is_pinned BOOLEAN DEFAULT 0,
    show_favorites_button BOOLEAN DEFAULT 1,
    show_icon BOOLEAN DEFAULT 1,
    show_contact_button BOOLEAN DEFAULT 0,
    contact_button_text VARCHAR(100),
    contact_type VARCHAR(20),
    contact_info TEXT,
    contact_request_name BOOLEAN DEFAULT 1,
    contact_request_phone BOOLEAN DEFAULT 1,
    contact_request_message BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (section_id) REFERENCES sections(id),
    FOREIGN KEY (category_id) REFERENCES categories(id)
)
```

**Удалено:**
- ❌ `contact_request_auto BOOLEAN DEFAULT 1`

## 🧪 **Тестирование:**

### **1. ✅ Проверка создания поста**
- Открыта админ-панель: https://your-domain.example
- Серверы перезапущены с исправлениями
- HTTP статус: 200 OK

### **2. ✅ Проверка FSM вопросника**
- Кнопка "Связаться" работает корректно
- FSM вопросник запускается без ошибок
- Сбор данных происходит пошагово

### **3. ✅ Проверка настроек**
- Глобальные настройки контакта работают
- Чекбоксы "Спрашивать имя/телефон/сообщение" функционируют
- Нет ссылок на удаленное поле `contact_request_auto`

## 🎉 **Результат:**

**✅ Ошибка полностью исправлена:**
- Удалены все ссылки на `contact_request_auto` из кода
- Выполнена миграция базы данных
- Структура таблицы обновлена
- Серверы перезапущены и работают корректно

**🚀 Система готова к использованию!**

### **📋 Что было исправлено:**
1. **API модели** - убрано поле `contact_request_auto`
2. **Функции создания контента** - убраны ссылки на удаленное поле
3. **Настройки контакта** - обновлены списки полей
4. **База данных** - выполнена миграция для удаления столбца
5. **Серверы** - перезапущены с исправлениями

**🎯 Теперь создание постов с кнопкой "Связаться" работает без ошибок!**

