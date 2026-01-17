# 📤 Инструкция по публикации в GitHub

## Шаги для публикации проекта "Info Bot Telegram CSM"

### 1. Создание репозитория на GitHub

1. Войдите в ваш GitHub аккаунт
2. Нажмите "New repository" (или перейдите по ссылке: https://github.com/new)
3. Заполните данные:
   - **Repository name**: `Info-Bot-Telegram-CSM`
   - **Description**: `Модульный инфо-бот для Telegram с админ панелью на React`
   - **Visibility**: Public или Private (на ваше усмотрение)
   - **НЕ** добавляйте README, .gitignore или лицензию (они уже есть)

### 2. Подготовка локального репозитория

```bash
# Проверка статуса Git
git status

# Проверка что .env не добавлен
git check-ignore .env

# Проверка что база данных исключена
git check-ignore info_bot.db

# Добавление всех файлов
git add .

# Проверка что будет закоммичено (убедитесь что нет секретов)
git status
```

### 3. Первый коммит

```bash
git commit -m "feat: готово к продакшену - установщик, документация, поддержка PostgreSQL"
```

### 4. Подключение к GitHub и публикация

```bash
# Добавление remote репозитория (замените YOUR_USERNAME на ваш GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/Info-Bot-Telegram-CSM.git

# Переименование ветки в main (если нужно)
git branch -M main

# Публикация в GitHub
git push -u origin main
```

### 5. Проверка публикации

1. Откройте ваш репозиторий на GitHub
2. Убедитесь, что все файлы загружены
3. Проверьте, что `.env` и `info_bot.db` **НЕ** видны в репозитории
4. Проверьте, что `react-admin/node_modules/` и `react-admin/build/` исключены

### 6. Обновление ссылок в документации

После публикации обновите ссылки в:
- `README.md` - замените `your-username` на ваш GitHub username
- `INSTALLATION_GUIDE.md` - замените `your-username` на ваш GitHub username

## ✅ Чек-лист перед публикацией

- [ ] `.env` файл НЕ добавлен в Git
- [ ] `info_bot.db` и другие базы данных исключены
- [ ] `react-admin/node_modules/` исключен
- [ ] `react-admin/build/` исключен
- [ ] Все секретные ключи удалены из кода
- [ ] `env.example` не содержит реальных токенов/паролей
- [ ] `install.py` создан и работает
- [ ] `INSTALLATION_GUIDE.md` создан
- [ ] `README.md` обновлен с инструкциями
- [ ] `.gitignore` проверен и обновлен

## 🔒 Безопасность

**ВАЖНО**: Перед публикацией убедитесь, что:

1. ❌ Нет реальных токенов ботов в коде
2. ❌ Нет реальных паролей в коде
3. ❌ Нет реальных Telegram ID в коде
4. ❌ Нет `.env` файла в репозитории
5. ✅ Все секреты хранятся только в `.env` (который исключен из Git)

## 📝 После публикации

После успешной публикации:

1. Обновите ссылки в документации на ваш реальный репозиторий
2. Создайте Release (опционально):
   ```bash
   git tag -a v1.0.0 -m "Первая версия Info Bot Telegram CSM"
   git push origin v1.0.0
   ```
3. Добавьте описание проекта на странице репозитория
4. Настройте GitHub Pages (если нужно) для документации

## 🚀 Готово!

Теперь любой может установить ваш проект:

```bash
git clone https://github.com/YOUR_USERNAME/Info-Bot-Telegram-CSM.git
cd Info-Bot-Telegram-CSM
python3 install.py
```

---

**Успешной публикации! 🎉**
