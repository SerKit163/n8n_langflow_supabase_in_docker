# 🗑️ Функция полной очистки базы данных

## ✅ Реализовано

### 1. Поле bot_username в БД
- ✅ Поле `bot_username` уже существует в таблице `bot_instances`
- ✅ Тип: `String(100)`, nullable
- ✅ Используется для Telegram Widget авторизации

### 2. API Endpoint
**Endpoint:** `POST /api/database/clear`

**Функционал:**
- Полная очистка всех таблиц базы данных
- Сохранение супер-администратора
- Защита от случайного удаления

**Безопасность:**
- Проверка `session_key` (авторизация)
- Проверка роли пользователя (только супер-админ и админ)
- Требуется ввод подтверждающей фразы: `DELETE ALL DATA`

### 3. Пользовательский интерфейс
**Расположение:** Настройки → Система → Опасная зона

**Интерфейс:**
- Красная карточка с предупреждениями
- Список того, что будет удалено
- Кнопка "Очистить всю базу данных"
- Модальное окно с подтверждением

---

## 📊 Что удаляется

При очистке удаляются ВСЕ записи из следующих таблиц:

| Таблица | Описание |
|---------|----------|
| ❌ `contact_requests` | Все контактные запросы |
| ❌ `contact_buttons` | Все кнопки контактов |
| ❌ `broadcasts` | Все рассылки |
| ❌ `analytics` | Вся аналитика |
| ❌ `favorites` | Все избранное |
| ❌ `custom_tags` | Все кастомные теги |
| ❌ `welcome_messages` | Все приветственные сообщения |
| ❌ `contents` | Весь контент |
| ❌ `categories` | Все категории |
| ❌ `sections` | Все разделы |
| ❌ `users` | Все пользователи |
| ❌ `admins` | Все администраторы (кроме супер-админа) |
| ❌ `bot_instances` | Все настройки ботов |

### ✅ Что сохраняется

**Только учётная запись супер-администратора:**
- `telegram_id`
- `username`
- `first_name`
- `last_name`
- `is_bot`
- `is_super_admin = True`
- `role = "super_admin"`

---

## 🔐 Система безопасности

### 1. Уровень API (Backend)
```python
@app.post("/api/database/clear")
async def clear_database(request: Request, clear_data: dict):
    # 1. Проверка session_key
    session_key = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not session_key:
        raise HTTPException(status_code=401, detail="No session key provided")
    
    # 2. Проверка администратора
    admin_id = await access_service.validate_session(session_key)
    if not admin_id:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # 3. Проверка роли
    admin = await db_api.get_admin_by_id(admin_id)
    if admin.get("role") not in ["super_admin", "admin"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # 4. Проверка подтверждения
    confirmation = clear_data.get("confirmation", "")
    if confirmation != "DELETE ALL DATA":
        raise HTTPException(status_code=400, detail="Invalid confirmation")
    
    # 5. Выполнение очистки
    result = await db_api.clear_all_database(keep_super_admin=True)
```

### 2. Уровень UI (Frontend)
```typescript
// 1. Проверка роли на фронтенде (дополнительная защита)
const userRole = localStorage.getItem('userRole');
if (!['super_admin', 'admin'].includes(userRole)) {
  // Кнопка не отображается
}

// 2. Модальное окно с предупреждением
// 3. Поле для ввода подтверждения
// 4. Кнопка активна только при правильном подтверждении
```

### 3. Уровень базы данных
```python
async def clear_all_database(self, keep_super_admin: bool = True):
    # 1. Сохранение супер-админа
    super_admin_data = await get_super_admin()
    
    # 2. Удаление всех записей
    for model, table_name in tables:
        await session.execute(text(f"DELETE FROM {table_name}"))
    
    # 3. Восстановление супер-админа
    if super_admin_data:
        new_super_admin = Admin(**super_admin_data)
        session.add(new_super_admin)
    
    await session.commit()
```

---

## 🎯 Инструкция по использованию

### Шаг 1: Вход в систему
1. Откройте админ-панель: https://your-domain.example
2. Войдите как **супер-администратор** или **администратор**
3. Редакторы **НЕ** имеют доступа к этой функции

### Шаг 2: Переход в раздел очистки
1. Нажмите **"Настройки"** в боковом меню
2. Выберите вкладку **"Система"**
3. Прокрутите вниз до секции **"⚠️ Опасная зона"**

### Шаг 3: Очистка базы данных
1. Прочитайте все предупреждения
2. Нажмите кнопку **"Очистить всю базу данных"**
3. В модальном окне введите подтверждение: **`DELETE ALL DATA`**
4. Нажмите **"Удалить все данные"**

### Шаг 4: После очистки
1. Система покажет сообщение об успешной очистке
2. Будет отображено количество удалённых записей
3. Вы останетесь авторизованы как супер-админ
4. Начните настройку системы заново

---

## ⚠️ ВАЖНЫЕ ПРЕДУПРЕЖДЕНИЯ

### 🔴 Операция необратима!
- Удалённые данные **НЕВОЗМОЖНО** восстановить
- Резервное копирование выполняется **ТОЛЬКО ВРУЧНУЮ**
- Перед очисткой **ОБЯЗАТЕЛЬНО** сделайте бэкап БД

### 🔴 Потеря данных
После очистки вы потеряете:
- Всех пользователей бота
- Весь контент (посты, разделы, категории)
- Всю статистику и аналитику
- Все настройки ботов
- Всех администраторов (кроме супер-админа)

### 🔴 Необходимость настройки
После очистки нужно заново:
- Добавить токен бота
- Создать разделы и категории
- Загрузить контент
- Добавить администраторов
- Настроить приветственные сообщения
- Настроить систему тегов

---

## 🧪 Для разработчиков

### Файлы, которые были изменены:

1. **Backend:**
   - `src/info_bot/api/database_api.py`:
     - Добавлен метод `clear_all_database()`
     - Добавлен метод `get_admin_by_id()`
   
   - `src/info_bot/mini_app/web_api.py`:
     - Добавлен endpoint `POST /api/database/clear`

2. **Frontend:**
   - `react-admin/src/services/api.ts`:
     - Добавлен метод `clearDatabase()`
   
   - `react-admin/src/pages/SettingsPage.tsx`:
     - Добавлена секция "Опасная зона"
     - Добавлен диалог подтверждения
     - Добавлены state: `clearDbDialogOpen`, `clearDbConfirmation`, `clearingDb`
     - Добавлена функция `handleClearDatabase()`

### API Request Example:
```bash
curl -X POST https://your-domain.example/api/database/clear \
  -H "Authorization: Bearer YOUR_SESSION_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "confirmation": "DELETE ALL DATA",
    "keep_super_admin": true
  }'
```

### API Response Example (Success):
```json
{
  "success": true,
  "message": "Database cleared successfully",
  "deleted_records": {
    "contact_requests": 0,
    "contact_buttons": 2,
    "broadcasts": 0,
    "analytics": 45,
    "favorites": 12,
    "custom_tags": 5,
    "welcome_messages": 3,
    "contents": 18,
    "categories": 7,
    "sections": 4,
    "users": 156,
    "admins": 2,
    "bot_instances": 1
  },
  "kept_super_admin": {
    "telegram_id": 123456789,
    "username": "admin_username",
    "first_name": "Admin",
    "last_name": "User",
    "is_bot": false
  }
}
```

### API Response Example (Error):
```json
{
  "detail": "Access denied. Only super-admins and admins can clear database."
}
```

---

## 📝 Логирование

Все операции очистки логируются:

```python
logger.info(f"Database cleared by admin {admin_id} ({admin.get('username', 'unknown')})")
logger.info(f"Deleted {count} records from {table_name}")
```

**Пример логов:**
```
2026-01-05 00:45:23 - INFO - Database cleared by admin 1 (admin_username)
2026-01-05 00:45:23 - INFO - Deleted 0 records from contact_requests
2026-01-05 00:45:23 - INFO - Deleted 2 records from contact_buttons
2026-01-05 00:45:23 - INFO - Deleted 156 records from users
2026-01-05 00:45:23 - INFO - Database cleared successfully
```

---

## 🔧 Резервное копирование

### Перед очисткой ОБЯЗАТЕЛЬНО создайте бэкап:

**Windows:**
```bash
copy info_bot.db info_bot_backup_%date:~-4,4%%date:~-10,2%%date:~-7,2%.db
```

**Linux/Mac:**
```bash
cp info_bot.db info_bot_backup_$(date +%Y%m%d).db
```

### Восстановление из бэкапа:
```bash
# Остановите сервер
# Замените текущую БД на бэкап
copy info_bot_backup_YYYYMMDD.db info_bot.db
# Запустите сервер
```

---

## ✅ Заключение

Функция полной очистки базы данных полностью реализована и готова к использованию.

**Основные преимущества:**
- ✅ Безопасная (многоуровневая защита)
- ✅ Удобная (понятный UI)
- ✅ Надёжная (сохранение супер-админа)
- ✅ Информативная (подробные логи)

**Используйте с осторожностью!** ⚠️
