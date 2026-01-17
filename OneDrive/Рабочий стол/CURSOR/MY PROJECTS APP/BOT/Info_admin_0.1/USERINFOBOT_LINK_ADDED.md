# ✅ Добавлена ссылка на @userinfobot в форму регистрации

## 🎯 Что добавлено

В поле "Telegram ID суперадмина" на странице регистрации добавлена ссылка на @userinfobot для удобного получения Telegram ID.

## 📝 Изменения

### react-admin/src/pages/RegistrationPage.tsx

**Было:**
```tsx
<TextField
  fullWidth
  label="Telegram ID суперадмина"
  value={telegramId}
  onChange={(e) => setTelegramId(e.target.value)}
  margin="normal"
  required
  inputProps={{ inputMode: 'numeric', pattern: '[0-9]*' }}
  placeholder="123456789"
  helperText="Ваш Telegram ID для доступа к админ-панели"
/>
```

**Стало:**
```tsx
<TextField
  fullWidth
  label="Telegram ID суперадмина"
  value={telegramId}
  onChange={(e) => setTelegramId(e.target.value)}
  margin="normal"
  required
  inputProps={{ inputMode: 'numeric', pattern: '[0-9]*' }}
  placeholder="123456789"
  helperText={
    <span>
      Узнать свой Telegram ID через{' '}
      <Link
        href="https://t.me/userinfobot"
        target="_blank"
        rel="noreferrer"
        underline="hover"
      >
        @userinfobot
      </Link>
    </span>
  }
/>
```

## 🎨 Как это выглядит

```
┌────────────────────────────────────────────┐
│ Telegram ID суперадмина                    │
│ ┌────────────────────────────────────────┐ │
│ │ 123456789                              │ │
│ └────────────────────────────────────────┘ │
│ Узнать свой Telegram ID через @userinfobot │ ← Кликабельная ссылка
└────────────────────────────────────────────┘
```

## ✨ Особенности

1. **Кликабельная ссылка** - при клике открывается @userinfobot в новой вкладке
2. **target="_blank"** - открывается в новой вкладке
3. **rel="noreferrer"** - безопасность (не передает referrer)
4. **underline="hover"** - подчеркивание при наведении
5. **Интеграция в helperText** - ссылка является частью подсказки

## 🚀 Инструкции

### 1. Перезапустите веб-сервер:
```bash
# Ctrl+C для остановки
python start_web_admin.py
```

### 2. Откройте страницу регистрации:
```
https://your-domain.example/registration
```

### 3. Проверьте:
- Под полем "Telegram ID суперадмина" должна быть подсказка
- Текст "Узнать свой Telegram ID через @userinfobot"
- "@userinfobot" должен быть кликабельной ссылкой
- При клике открывается https://t.me/userinfobot в новой вкладке

## 📊 React Build

- ✅ Build обновлен
- ✅ Размер: 365.86 kB
- ✅ Готов к деплою

## 🎉 Результат

Теперь пользователи могут легко узнать свой Telegram ID прямо из формы регистрации, кликнув на ссылку @userinfobot!

**Перезапустите веб-сервер и проверьте!** 🚀
