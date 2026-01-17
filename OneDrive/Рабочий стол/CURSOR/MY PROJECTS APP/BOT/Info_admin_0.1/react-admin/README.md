# Info Bot React Admin Panel

Современный React UI для админ панели Info Bot с Material Design и Telegram-эстетикой.

## 🎨 Особенности

- **Material Design** - современный дизайн с компонентами Material-UI
- **Темная/светлая тема** - переключение между темами с сохранением в localStorage
- **Telegram-эстетика** - цветовая палитра в стиле Telegram
- **Адаптивный дизайн** - работает на всех устройствах
- **TypeScript** - полная типизация для безопасности кода
- **Динамическое меню** - левое меню с разделами и подразделами

## 🚀 Быстрый старт

### 1. Установка зависимостей
```bash
cd react-admin
npm install
```

### 2. Запуск в режиме разработки
```bash
npm start
```
Приложение будет доступно по адресу: http://your-dev-host:3000

### 3. Сборка для продакшена
```bash
npm run build
```

### 4. Запуск с FastAPI сервером
```bash
# Из корневой папки проекта
python start_react_admin.py
```
Админ панель будет доступна по адресу: https://your-domain.example

## 🎯 Структура проекта

```
react-admin/
├── src/
│   ├── components/          # React компоненты
│   │   ├── Layout.tsx       # Основной макет
│   │   └── Sidebar.tsx      # Левое меню
│   ├── pages/              # Страницы приложения
│   │   ├── Dashboard.tsx   # Главная страница
│   │   ├── SectionsPage.tsx # Управление разделами
│   │   └── ...
│   ├── services/           # API сервисы
│   │   └── api.ts          # Централизованный API клиент
│   ├── context/            # React Context
│   │   └── ThemeContext.tsx # Управление темами
│   ├── types/              # TypeScript типы
│   │   └── index.ts        # Определения типов
│   ├── App.tsx             # Главный компонент
│   └── index.tsx           # Точка входа
├── public/                 # Статические файлы
├── package.json           # Зависимости
└── README.md             # Документация
```

## 🎨 Цветовая палитра

### Темная тема
- **Основной фон**: `#1e1e1e`
- **Вторичный фон**: `#2c2c2c`
- **Сайдбар**: `#1a1a1a`
- **Акцент (Telegram)**: `#0088cc`
- **Текст**: `#ffffff` / `#b0b0b0`

### Светлая тема
- **Основной фон**: `#ffffff`
- **Вторичный фон**: `#f5f5f5`
- **Сайдбар**: `#fafafa`
- **Акцент (Telegram)**: `#0088cc`
- **Текст**: `#212121` / `#757575`

## 📱 Компоненты

### Layout
- **AppBar** - верхняя панель с переключателем темы
- **Sidebar** - левое меню с разделами
- **Main Content** - основная область контента

### Страницы
- **Dashboard** - статистика и быстрые действия
- **Sections** - управление разделами контента
- **Content** - управление контентом
- **Users** - управление пользователями
- **Analytics** - аналитика и отчеты
- **Settings** - настройки системы

## 🔌 API Integration

Все API вызовы централизованы в `services/api.ts`:

```typescript
import { apiService } from './services/api';

// Получение статистики
const stats = await apiService.getStats();

// Получение разделов
const sections = await apiService.getSections();

// Создание раздела
const newSection = await apiService.createSection({
  title: 'Новый раздел',
  description: 'Описание раздела'
});
```

## 🎭 Темы

Переключение тем реализовано через Context:

```typescript
import { useTheme } from './context/ThemeContext';

const MyComponent = () => {
  const { isDarkMode, toggleTheme } = useTheme();
  
  return (
    <Button onClick={toggleTheme}>
      {isDarkMode ? 'Светлая тема' : 'Темная тема'}
    </Button>
  );
};
```

## 🚀 Развертывание

### Сборка для продакшена
```bash
npm run build
```

### Интеграция с FastAPI
React UI автоматически интегрируется с FastAPI сервером через `start_react_admin.py`:

1. Собирает React приложение
2. Подключает статические файлы к FastAPI
3. Настраивает маршрутизацию для SPA
4. Запускает сервер на порту 8084

## 🔧 Разработка

### Добавление новой страницы
1. Создайте компонент в `src/pages/`
2. Добавьте маршрут в `App.tsx`
3. Добавьте пункт меню в `Sidebar.tsx`

### Добавление нового API endpoint
1. Добавьте метод в `services/api.ts`
2. Добавьте типы в `types/index.ts`
3. Используйте в компонентах

## 📝 TODO

- [ ] Реализовать все страницы (Content, Users, Analytics, Settings, System)
- [ ] Добавить модальные окна для создания/редактирования
- [ ] Реализовать загрузку файлов
- [ ] Добавить уведомления
- [ ] Реализовать поиск и фильтрацию
- [ ] Добавить тесты
- [ ] Оптимизировать производительность

## 🤝 Вклад в проект

1. Fork проекта
2. Создайте feature branch
3. Commit изменения
4. Push в branch
5. Создайте Pull Request

## 📄 Лицензия

MIT License
