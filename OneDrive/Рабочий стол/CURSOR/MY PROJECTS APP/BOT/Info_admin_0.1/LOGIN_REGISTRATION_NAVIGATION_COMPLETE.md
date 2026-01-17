# ✅ Навигация между страницами логина и регистрации

## 🎯 Реализованные функции

### 1. Кнопка "Регистрация" на странице логина
- **Отображается**: Только если в системе нет суперадмина (`needs_registration === true`)
- **Скрывается**: Автоматически после создания суперадмина
- **Действие**: Переход на страницу `/registration`

### 2. Кнопка "Уже есть аккаунт?" на странице регистрации
- **Отображается**: Всегда
- **Действие**: Переход на страницу `/login`

## 📝 Изменения в коде

### react-admin/src/pages/LoginPage.tsx

#### Добавлено состояние для проверки регистрации:
```typescript
const [needsRegistration, setNeedsRegistration] = useState(false);
```

#### Добавлена функция проверки:
```typescript
const checkRegistrationStatus = async () => {
  try {
    const result = await apiService.needsRegistration();
    setNeedsRegistration(result.needs_registration);
  } catch (error) {
    console.error('Error checking registration status:', error);
    setNeedsRegistration(false);
  }
};
```

#### Вызов при монтировании:
```typescript
useEffect(() => {
  loadBotInfo();
  checkRegistrationStatus(); // Проверяем необходимость регистрации
  (window as any).onTelegramAuth = handleTelegramAuth;
  return () => {
    delete (window as any).onTelegramAuth;
  };
}, []);
```

#### Добавлена кнопка в UI:
```typescript
<Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
  <Typography variant="h5" sx={{ fontWeight: 700 }}>
    Вход в админ-панель
  </Typography>
  {needsRegistration && (
    <Button
      variant="outlined"
      size="small"
      startIcon={<Telegram />}
      onClick={() => navigate('/registration')}
      sx={{ textTransform: 'none' }}
    >
      Регистрация
    </Button>
  )}
</Box>
```

### react-admin/src/pages/RegistrationPage.tsx

#### Добавлена кнопка "Уже есть аккаунт?":
```typescript
<Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
  <Typography variant="h5" sx={{ fontWeight: 700 }}>
    Регистрация суперадмина
  </Typography>
  <Button
    variant="outlined"
    size="small"
    startIcon={<Info />}
    onClick={() => navigate('/login')}
    sx={{ textTransform: 'none' }}
  >
    Уже есть аккаунт?
  </Button>
</Box>
```

## 🎨 UI/UX особенности

### Страница логина
```
┌─────────────────────────────────────────┐
│ Вход в админ-панель    [Регистрация] ← Показывается только если нет суперадмина
│                                         │
│ Выберите способ авторизации             │
│                                         │
│ [Telegram]  [Telegram ID]               │
│                                         │
│ ... форма входа ...                     │
└─────────────────────────────────────────┘
```

### Страница регистрации
```
┌─────────────────────────────────────────┐
│ Регистрация суперадмина  [Уже есть аккаунт?] ← Всегда показывается
│                                         │
│ Первоначальная настройка системы        │
│                                         │
│ ... форма регистрации ...               │
└─────────────────────────────────────────┘
```

## 🔄 Логика отображения кнопки "Регистрация"

### Когда показывается:
1. **Нет суперадмина в БД** → API возвращает `{"needs_registration": true}`
2. **LoginPage загружается** → Вызывается `checkRegistrationStatus()`
3. **`needsRegistration === true`** → Кнопка отображается

### Когда скрывается:
1. **Суперадмин создан** → API возвращает `{"needs_registration": false}`
2. **LoginPage загружается** → Вызывается `checkRegistrationStatus()`
3. **`needsRegistration === false`** → Кнопка скрыта

## 🚀 Инструкции для пользователя

### 1. Перезапустите веб-сервер:
```bash
# Остановите старый процесс (Ctrl+C)
python start_web_admin.py
```

### 2. Откройте браузер в режиме инкогнито:
```
https://your-domain.example
```

### 3. Сценарий использования:

#### Первый запуск (нет суперадмина):
1. Открывается страница логина
2. **Видна кнопка "Регистрация"** в правом верхнем углу
3. Нажимаете "Регистрация" → переход на `/registration`
4. Заполняете форму и создаете суперадмина
5. Автоматический вход в систему

#### После создания суперадмина:
1. Открывается страница логина
2. **Кнопка "Регистрация" скрыта** (суперадмин уже есть)
3. Входите через Telegram Widget или Telegram ID + пароль

#### Если случайно попали на страницу регистрации:
1. Видна кнопка "Уже есть аккаунт?"
2. Нажимаете → переход на `/login`

## 🧪 Тестирование

### Проверка API endpoint:
```bash
# Когда нет суперадмина
curl https://your-domain.example/api/auth/needs-registration
# Ответ: {"needs_registration":true}

# После создания суперадмина
curl https://your-domain.example/api/auth/needs-registration
# Ответ: {"needs_registration":false}
```

### Проверка в браузере:
1. **Откройте консоль (F12)**
2. **Перейдите на `/login`**
3. **Проверьте логи:**
   ```
   LoginPage: Checking registration status...
   LoginPage: Registration status: {needs_registration: true/false}
   ```
4. **Проверьте наличие кнопки "Регистрация"**

## 📊 Состояния системы

### Состояние 1: Нет суперадмина
- **API**: `{"needs_registration": true}`
- **LoginPage**: Кнопка "Регистрация" **видна**
- **RegistrationPage**: Кнопка "Уже есть аккаунт?" **видна**
- **InitialRoute**: Показывает `RegistrationPage` напрямую

### Состояние 2: Суперадмин создан
- **API**: `{"needs_registration": false}`
- **LoginPage**: Кнопка "Регистрация" **скрыта**
- **RegistrationPage**: Кнопка "Уже есть аккаунт?" **видна**
- **InitialRoute**: Редиректит на `/login`

## ✅ Преимущества реализации

1. **Интуитивная навигация** - пользователь всегда знает, куда можно перейти
2. **Автоматическое скрытие** - кнопка регистрации исчезает после создания суперадмина
3. **Безопасность** - регистрация доступна только когда нет суперадмина
4. **Удобство** - можно переключаться между страницами без ручного ввода URL
5. **Responsive дизайн** - кнопки адаптируются под размер экрана

## 🔧 Техническая информация

### Зависимости:
- `react-router-dom` - для навигации (`useNavigate`)
- `@mui/material` - для UI компонентов (`Button`, `Box`, `Typography`)
- `@mui/icons-material` - для иконок (`Telegram`, `Info`)

### API endpoints:
- `GET /api/auth/needs-registration` - проверка необходимости регистрации

### React компоненты:
- `LoginPage` - страница входа с условной кнопкой регистрации
- `RegistrationPage` - страница регистрации с кнопкой возврата
- `InitialRoute` - маршрутизатор для корневого пути

## 📝 Примечания

1. **Кнопка "Регистрация" на LoginPage** - показывается только при `needsRegistration === true`
2. **Кнопка "Уже есть аккаунт?" на RegistrationPage** - показывается всегда
3. **Проверка статуса** - выполняется при каждой загрузке LoginPage
4. **React build** - обновлен с новыми изменениями

## 🎉 Результат

Теперь система имеет полноценную навигацию между страницами логина и регистрации:
- ✅ Кнопка "Регистрация" на странице логина (условная)
- ✅ Кнопка "Уже есть аккаунт?" на странице регистрации
- ✅ Автоматическое скрытие кнопки регистрации после создания суперадмина
- ✅ Интуитивная навигация для пользователя
- ✅ React build обновлен и готов к использованию

**Перезапустите веб-сервер и проверьте в браузере!** 🚀
