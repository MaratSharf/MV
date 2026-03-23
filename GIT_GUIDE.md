# Инструкция по работе с Git

## Настройка Git (первый запуск)

### 1. Установка имени и email
```bash
git config --global user.name "Ваше Имя"
git config --global user.email "your.email@example.com"
```

### 2. Проверка настроек
```bash
git config --list
```

### 3. Настройка окончания строк (для Windows)
```bash
git config --global core.autocrlf true
```

---

## Начало работы с репозиторием

### Инициализация нового репозитория
```bash
cd C:\proj\python\tvrus_openCV
git init
```

### Клонирование существующего
```bash
git clone https://gitverse.ru/vdtnch/MV.git
```

---

## Основные команды

### Проверка статуса
```bash
git status
```
Показывает изменённые, новые и удалённые файлы.

### Добавление файлов в индекс
```bash
# Добавить конкретный файл
git add line_tracker.py

# Добавить все файлы
git add .

# Добавить все файлы с расширением
git add *.py
```

### Создание коммита
```bash
# Коммит с сообщением
git commit -m "Добавлена новая функция детекции"

# Коммит с подробным описанием
git commit -m "Заголовок" -m "Подробное описание изменений"
```

### Просмотр истории коммитов
```bash
# Краткая история
git log --oneline

# Подробная история
git log

# История с графом веток
git log --oneline --graph --all
```

---

## Работа с ветками

### Просмотр веток
```bash
# Текущая ветка
git branch

# Все ветки (локальные + удалённые)
git branch -a
```

### Создание и переключение
```bash
# Создать новую ветку
git branch feature-name

# Переключиться на ветку
git checkout feature-name

# Создать и переключиться (одной командой)
git checkout -b feature-name
```

### Слияние веток
```bash
# Переключиться на master
git checkout master

# Влить изменения из feature-ветки
git merge feature-name
```

### Удаление ветки
```bash
# Удалить локальную ветку
git branch -d feature-name

# Удалить удалённую ветку
git push origin --delete feature-name
```

---

## Работа с удалённым репозиторием

### Добавление remote
```bash
git remote add origin https://gitverse.ru/vdtnch/MV.git
```

### Просмотр remote
```bash
git remote -v
```

### Отправка изменений (push)
```bash
# Отправить текущую ветку
git push -u origin master

# Отправить конкретную ветку
git push origin feature-name

# Принудительная отправка (осторожно!)
git push -f origin master
```

### Получение изменений (pull)
```bash
# Скачать и слить изменения
git pull origin master

# Только скачать (без слияния)
git fetch origin
```

---

## Отмена изменений

### Отмена изменений в рабочем каталоге
```bash
# Отменить изменения в файле
git checkout -- filename.py

# Отменить все изменения
git checkout .
```

### Удаление из индекса (перед коммитом)
```bash
# Убрать файл из индекса
git reset HEAD filename.py

# Убрать все файлы из индекса
git reset HEAD
```

### Изменение последнего коммита
```bash
# Изменить сообщение коммита
git commit --amend -m "Новое сообщение"

# Добавить забытые файлы в последний коммит
git add .
git commit --amend --no-edit
```

### Откат к предыдущему коммиту
```bash
# Мягкий сброс (изменения остаются)
git reset --soft HEAD~1

# Жёсткий сброс (все изменения теряются)
git reset --hard HEAD~1

# Сброс к конкретному коммиту
git reset --hard abc1234
```

---

## .gitignore

### Создание файла .gitignore
Файл `.gitignore` указывает Git, какие файлы игнорировать.

### Пример для Python-проекта
```gitignore
# Byte-compiled / optimized / DLL files
__pycache__/
*.py[cod]
*$py.class

# C extensions
*.so

# Дистрибуция / упаковка
dist/
build/
*.egg-info/

# Виртуальное окружение
venv/
env/
.env/

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Логи
logs/*.log

# Большие файлы
video/*.mp4
video/*.avi
*.exe
```

### Как игнорировать уже отслеживаемые файлы
```bash
# Удалить из индекса, но оставить в рабочей папке
git rm --cached video/*.mp4
git commit -m "Удалить большие файлы из репозитория"
```

---

## Полезные команды

### Просмотр различий (diff)
```bash
# Изменения в рабочем каталоге
git diff

# Изменения в индексе
git diff --cached

# Сравнение двух коммитов
git diff abc1234 def5678
```

### Просмотр содержимого коммита
```bash
git show abc1234
```

### Временное сохранение изменений (stash)
```bash
# Сохранить изменения
git stash

# Применить последние сохранённые
git stash pop

# Показать список stash
git stash list
```

### Поиск по истории
```bash
# Найти коммиты по сообщению
git log --grep="баг"

# Найти изменения в файле
git log -p -- filename.py
```

---

## Типичные сценарии

### Сценарий 1: Начало работы над новой функцией
```bash
# Создать ветку
git checkout -b feature/new-detector

# Работа над кодом...

# Добавить и закоммитить
git add .
git commit -m "Добавлен новый детектор"

# Отправить на сервер
git push -u origin feature/new-detector
```

### Сценарий 2: Обновление из remote
```bash
# Переключиться на master
git checkout master

# Получить изменения
git pull origin master
```

### Сценарий 3: Решение конфликтов слияния
```bash
# При конфликте после git pull:
# 1. Открыть файлы с конфликтами
# 2. Вручную исправить конфликты
# 3. Добавить исправленные файлы
git add .
# 4. Закоммитить
git commit -m "Разрешён конфликт слияния"
```

### Сценарий 4: Отправка существующего проекта
```bash
cd C:\proj\python\tvrus_openCV
git init
git add .
git commit -m "Initial commit"
git branch -M master
git remote add origin https://gitverse.ru/vdtnch/MV.git
git push -u origin master
```

---

## Лучшие практики

### 1. Частые коммиты
Делайте небольшие коммиты с понятными сообщениями.

### 2. Информативные сообщения
```bash
# ❌ Плохо
git commit -m "fix"

# ✅ Хорошо
git commit -m "Исправлена ошибка детекции при низком контрасте"
```

### 3. Ветки для новых функций
```bash
# ✅ Правильно
git checkout -b feature/roi-selector
git checkout -b bugfix/threshold-error
git checkout -b docs/update-readme
```

### 4. .gitignore до первого коммита
Создайте `.gitignore` перед первым `git add`.

### 5. Pull перед Push
Всегда делайте `git pull` перед `git push`.

---

## Горячие клавиши (bash alias)

Добавьте в `~/.bashrc` или `~/.gitconfig`:

```bash
# Короткие команды
git config --global alias.co checkout
git config --global alias.br branch
git config --global alias.ci commit
git config --global alias.st status
git config --global alias.unstage 'reset HEAD --'
git config --global alias.last 'log -1 HEAD'
```

Использование:
```bash
git st      # вместо git status
git co -b   # вместо git checkout -b
```

---

## Решение проблем

### Git не видит изменения
```bash
# Проверить статус
git status

# Проверить .gitignore
git check-ignore -v filename.py
```

### Ошибка: "refused to merge unrelated histories"
```bash
git pull origin master --allow-unrelated-histories
```

### Ошибка: "SSL certificate problem"
```bash
git config --global http.sslVerify false
```

### Сброс пароля Git
```bash
# Windows
control userpasswords2
# или
credential-manager erase

# Linux
git credential reject
```

---

## Ресурсы

- [Официальная документация Git](https://git-scm.com/doc)
- [Интерактивный учебник Git](https://learngitbranching.js.org/)
- [Шпаргалка по Git](https://education.github.com/git-cheat-sheet-education.pdf)
