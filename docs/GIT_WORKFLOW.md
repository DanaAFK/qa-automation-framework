# Git, ветки, pull request и CI: пошаговый гайд

Этот документ объясняет не только команды, но и смысл каждого шага.
Читайте его сверху вниз один раз, потом используйте как шпаргалку.

## 0. Что уже сделано

Мы не форкнули upstream и не оставили его историю как свою. Мы сделали так:

1. Клонировали upstream в `~/Projects/QA-Automation-Framework-Pytest-Playwright-API-UI-CI`.
2. Создали новый чистый репозиторий `~/Projects/qa-automation-framework`.
3. Перенесли только идеи и структуру, код написали заново.
4. Добавили upstream как remote `upstream` для справки.

Почему так:

- история коммитов в портфолио должна показывать вашу работу;
- чужие коммиты в вашем графике вклада выглядят странно;
- в README есть ссылка на автора исходной идеи, этика соблюдена;
- вы всё равно можете смотреть upstream через `git fetch upstream`.

Альтернатива - GitHub Fork. Форк тоже нормален, но тогда в истории остаются
коммиты автора, а в профиле появляется пометка "forked from". Для портфолио
чистый репозиторий выглядит сильнее.

## 1. Модель git в двух словах

```text
Рабочая папка          Staging area           Локальный репозиторий        GitHub
    файлы       ->      git add        ->        git commit          ->    git push
```

- **Рабочая папка**: то, что вы редактируете в PyCharm.
- **Staging area**: набор изменений, которые войдут в следующий коммит.
- **Коммит**: снимок проекта с сообщением и автором.
- **Ветка**: подвижный указатель на коммит. Это не копия папки.
- **Remote**: удалённая копия репозитория, обычно `origin`.
- **origin/main**: ваша локальная копия состояния `main` на GitHub.

Главное правило: коммит локальный, пока вы не сделали `push`.

## 2. Создать репозиторий на GitHub

1. Откройте https://github.com/new.
2. Repository name: `qa-automation-framework`.
3. Visibility: `Public` (для портфолио).
4. **Не** ставьте галочки README, .gitignore и license. Они у нас уже есть.
5. Нажмите `Create repository`.

GitHub покажет команды. Не копируйте их слепо, используйте шаг 3.

## 3. Подключить локальный репозиторий к GitHub

Проверьте, что вы в нужной папке:

```bash
cd ~/Projects/qa-automation-framework
pwd
```

Проверьте identity. Имя и email должны совпадать с GitHub, иначе коммиты
не привяжутся к профилю:

```bash
git config --global user.name
git config --global user.email
```

Если нужно изменить:

```bash
git config --global user.name "Dana"
git config --global user.email "your-github-email@example.com"
```

Добавьте remote:

```bash
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/qa-automation-framework.git
git remote add upstream https://github.com/Pragya-19/QA-Automation-Framework-Pytest-Playwright-API-UI-CI.git
git remote -v
```

`origin` - ваш репозиторий, куда вы пушите. `upstream` - исходный проект,
только для чтения и сравнения.

Первый push:

```bash
git push -u origin main
git push -u origin develop
```

`-u` связывает локальную ветку с удалённой. После этого достаточно `git push`
и `git pull` без аргументов.

Если не хотите вводить команды вручную, используйте подготовленный скрипт:

```bash
make github USERNAME=YOUR_GITHUB_USERNAME
```

Он проверит чистоту рабочей папки, настроит `origin` и запушит `main` и `develop`.
Репозиторий на GitHub нужно создать заранее, пустым.

### Аутентификация

GitHub не принимает пароль от аккаунта в HTTPS. Варианты:

**Вариант A, PyCharm.** `Settings -> Version Control -> GitHub -> Add account`.
PyCharm проведёт OAuth и будет использовать токен.

**Вариант B, SSH.**

```bash
cat ~/.ssh/id_rsa.pub
```

Скопируйте ключ в https://github.com/settings/keys -> `New SSH key`.
Проверка:

```bash
ssh -T git@github.com
```

Ожидаемый ответ: `Hi <username>! You've successfully authenticated`.
После этого можно использовать SSH remote:

```bash
git remote set-url origin git@github.com:YOUR_GITHUB_USERNAME/qa-automation-framework.git
```

**Вариант C, GitHub CLI.**

```bash
brew install gh
gh auth login
```

Выбирайте HTTPS, вход через браузер. Затем:

```bash
gh auth status
```

## 4. Ветки

Мы используем упрощённый Git Flow:

```text
main       защищённая, только релизы, всегда зелёная
  |
  +-- develop   интеграционная ветка
        |
        +-- feature/sprint-1-postgres
        +-- feature/sprint-2-rabbitmq
        +-- fix/duplicate-email
        +-- docs/readme-polish
```

Правила:

- `main` не трогаем напрямую.
- `develop` собирает готовые задачи.
- Каждая задача в своей ветке от `develop`.
- Ветка живёт до мержа PR, потом удаляется.
- Название ветки: `feature/<короткое-имя>`, `fix/<баг>`, `docs/<тема>`, `chore/<работа>`.

Создать `develop` и первую рабочую ветку:

```bash
git switch main
git switch -c develop
git push -u origin develop

git switch -c feature/sprint-0-foundation
```

`git switch` безопаснее `git checkout` для переключения веток.

## 5. Ежедневный цикл

### Шаг 1. Обновить develop

```bash
git switch develop
git pull origin develop
```

Зачем: чтобы ваша новая ветка началась с актуального кода, а не с устаревшего.

### Шаг 2. Создать ветку под задачу

```bash
git switch -c feature/sprint-1-postgres
```

### Шаг 3. Работать и проверять

```bash
make lint
make test
```

### Шаг 4. Посмотреть, что изменилось

```bash
git status
git diff
```

`git status` показывает новые, изменённые и удалённые файлы.
`git diff` показывает построчные изменения ещё до коммита.

### Шаг 5. Добавить в staging

```bash
git add app/repository.py tests/db/test_users_db.py
```

Или всё:

```bash
git add .
```

Перед `git add .` всегда смотрите `git status`, чтобы не добавить `.env`,
`allure-results` или `.venv`.

### Шаг 6. Коммит

```bash
git commit -m "feat(db): add PostgreSQL user repository"
```

Формат сообщения (Conventional Commits):

```text
<type>(<scope>): <краткое описание>

<опционально: почему изменение нужно>
```

Типы:

- `feat`: новая функциональность;
- `fix`: исправление;
- `test`: только тесты;
- `docs`: документация;
- `refactor`: код без изменения поведения;
- `chore`: зависимости, конфиги, CI;
- `ci`: пайплайн.

Примеры:

```text
feat(api): add orders endpoint
test(db): verify unique email constraint
fix(mq): purge unique queue after test
ci: cache pip dependencies
```

Почему это важно: по истории можно понять, что произошло, без чтения диффа.
Рекрутер тоже смотрит на историю.

### Шаг 7. Push

Первый раз:

```bash
git push -u origin feature/sprint-1-postgres
```

Дальше:

```bash
git push
```

### Шаг 8. Открыть pull request

GitHub покажет ссылку `Create a pull request` в терминале или в веб-интерфейсе.

Параметры PR:

- base: `develop`;
- compare: `feature/sprint-1-postgres`;
- title: как у коммита;
- description: заполнить по шаблону.

## 6. Pull request

PR это не формальность. Это место, где объясняется решение.

Хороший PR:

1. Делает одну вещь.
2. Имеет понятный title.
3. Отвечает на вопросы: что, зачем, как проверено.
4. Не содержит секретов и случайных файлов.
5. Имеет зелёный CI.

Что произойдёт после открытия:

1. GitHub Actions запустит `Lint` и `Tests`.
2. В PR появится блок checks.
3. Если красно, смотрите `Details`, исправляйте, коммитьте и пушьте.
4. PR обновится автоматически.

Типичные причины красного CI:

- `ruff format --check` не проходит: запустите `make format`;
- тест упал: запустите `pytest -vv` локально;
- версия зависимости не установилась: проверьте `requirements*.txt`;
- на GitHub не включены Actions: `Settings -> Actions -> General`.

## 7. Ревью и мерж

В соло-проекте ревью делает вы сами. Это нормально, если есть дисциплина:

1. Откройте вкладку `Files changed`.
2. Пройдитесь по каждому файлу.
3. Проверьте, нет ли отладочного кода, `print`, `sleep`, захардкоженных данных.
4. Проверьте, что новый тест действительно падает при поломке поведения.
5. Оставьте комментарий к собственному PR, если хотите зафиксировать решение.

Мерж:

- `Squash and merge` для feature PR. Один PR превращается в один чистый коммит в `develop`.
- `Create a merge commit` для релизного PR `develop -> main`, чтобы сохранить историю.
- `Rebase and merge` не используем, чтобы не переписывать историю без необходимости.

После мержа:

```bash
git switch develop
git pull origin develop
git branch -d feature/sprint-1-postgres
git remote prune origin
```

`git branch -d` удаляет локальную ветку. `git remote prune origin` убирает
локальные ссылки на уже удалённые удалённые ветки.

## 8. Релиз

Когда `develop` стабилен:

```bash
git switch develop
git pull origin develop
git switch -c release/v1.0.0
git push -u origin release/v1.0.0
```

Откройте PR `release/v1.0.0 -> main`. После мержа:

```bash
git switch main
git pull origin main
git tag -a v1.0.0 -m "First portfolio release"
git push origin v1.0.0
```

Тег это версия, на которую можно сослаться в резюме и в README.

Затем синхронизируйте `develop` с `main`:

```bash
git switch develop
git merge main
git push
```

## 9. Защита main

`Settings -> Branches -> Add branch protection rule`.

Для `main`:

- Branch name pattern: `main`.
- Require a pull request before merging: включить.
- Require approvals: 1, если появится напарник. Для соло можно 0.
- Require status checks to pass: `Lint`, `Tests (Python 3.11)`,
  `Tests (Python 3.12)`, `Validate containers`, `Docker smoke`.
- Require branches to be up to date: включить.
- Do not allow bypassing: включить, если не мешает.

Почему: нельзя случайно запушить сломанный код напрямую в релизную ветку.
Даже если вы работаете один, это тренирует правильную привычку.

Статусы `Lint` и `Tests` появятся в списке после первого запуска CI.

## 10. Конфликты

Конфликт возникает, когда две ветки изменили одни и те же строки.

Сценарий:

```bash
git switch feature/sprint-1-postgres
git fetch origin
git merge origin/develop
```

Git покажет:

```text
CONFLICT (content): Merge conflict in app/repository.py
```

В файле появятся маркеры:

```text
<<<<<<< HEAD
ваш вариант
=======
вариант из develop
>>>>>>> origin/develop
```

Что делать:

1. Открыть файл в PyCharm.
2. PyCharm покажет диалог `Merge Conflicts`.
3. Выбрать `Accept Yours`, `Accept Theirs` или отредактировать вручную.
4. Удалить маркеры.
5. Запустить тесты.
6. `git add app/repository.py`.
7. `git commit`.
8. `git push`.

Если стало страшно:

```bash
git merge --abort
```

Это вернёт состояние до merge.

Почему не `rebase` в общей ветке: rebase переписывает коммиты и ломает историю
у тех, кто уже забрал ветку. В соло-проекте можно, но лучше не привыкать.

## 11. PyCharm: рабочий процесс

Подробная настройка в [PYCHARM_SETUP.md](PYCHARM_SETUP.md). Кратко:

- Открыть папку проекта.
- Выбрать интерпретатор `.venv/bin/python`.
- `tests` пометить как Test Sources Root, `app` и `framework` как Sources Root.
- Git-панель: `Commit`, `Push`, `Log`, `Branches`.
- Создание ветки: правый клик по `develop` -> `New Branch from 'develop'`.
- Коммит: `Cmd+K`, проверить diff, написать сообщение, `Commit`.
- Push: `Cmd+Shift+K`.
- PR: `Git -> GitHub -> Create Pull Request` или ссылка из push-уведомления.

## 12. GitHub Actions и GitHub Pages

### Включить Actions

В новом репозитории: вкладка `Actions` -> `I understand my workflows, go ahead and enable them`.

### Разрешить запись в gh-pages

`Settings -> Actions -> General -> Workflow permissions`:

- выбрать `Read and write permissions`;
- сохранить.

Это нужно, потому что job `allure-report` публикует отчёт в ветку `gh-pages`.

### Включить Pages

`Settings -> Pages -> Build and deployment`:

- Source: `Deploy from a branch`;
- Branch: `gh-pages`, folder `/ (root)`;
- Save.

Ветка `gh-pages` появится после первого успешного запуска job `Publish Allure report`
на `main`. С `develop` отчёт не публикуется, чтобы не перезаписывать стабильную версию.

URL отчёта:

```text
https://YOUR_GITHUB_USERNAME.github.io/qa-automation-framework/
```

Если 404:

1. Проверьте, что job `allure-report` зелёный.
2. Проверьте, что ветка `gh-pages` существует.
3. Проверьте Pages settings.
4. Подождите 1-2 минуты, GitHub Pages обновляется не мгновенно.

## 13. Allure локально

Установить CLI:

```bash
brew install allure
```

Сгенерировать результаты и открыть отчёт:

```bash
make allure
```

Или вручную:

```bash
pytest --alluredir=allure-results
allure serve allure-results
```

`allure serve` поднимает локальный сервер и открывает браузер.
`allure generate allure-results -o allure-report --clean` создаёт статический HTML.

## 14. Частые проблемы

| Симптом | Причина | Решение |
|---|---|---|
| `remote origin already exists` | remote уже добавлен | `git remote set-url origin <url>` |
| `src refspec main does not match any` | нет коммитов в ветке | сделать коммит |
| `Authentication failed` | пароль вместо токена | PyCharm OAuth, PAT или SSH |
| `Updates were rejected` | удалённая ветка ушла вперёд | `git pull --rebase origin develop` |
| CI падает на `ruff format` | код не отформатирован | `make format`, затем коммит |
| Allure 404 | Pages не настроены | шаг 12 |
| `gh-pages` не создаётся | нет прав `contents: write` | шаг 12 |
| Тест проходит локально, падает в CI | другая среда или порядок | смотреть логи, убрать зависимость от окружения |
| В коммит попал `.env` | `git add .` без проверки | удалить из индекса и переписать историю, если секрет реальный |

Если секрет уже запушен, недостаточно удалить файл новым коммитом.
Нужно отозвать ключ и очистить историю через `git filter-repo` или BFG.
Лучше не доводить до этого.

## 15. Шпаргалка

```bash
# состояние
git status
git log --oneline --graph --decorate --all
git diff
git diff --staged

# ветки
git branch
git switch develop
git switch -c feature/my-task
git branch -d feature/my-task

# синхронизация
git fetch origin
git pull origin develop
git push -u origin feature/my-task

# коммит
git add <files>
git commit -m "feat(scope): message"

# отмена
git restore <file>              # убрать изменения в рабочей папке
git restore --staged <file>     # убрать из staging
git commit --amend              # исправить последний незапушенный коммит
git revert <sha>                # безопасная отмена запушенного коммита

# конфликты
git merge origin/develop
git merge --abort
```

## 16. Что делать прямо сейчас

1. Создать репозиторий на GitHub.
2. Подставить username в README:

   ```bash
   make configure-github USERNAME=YOUR_GITHUB_USERNAME
   git add README.md
   git commit -m "docs: configure github username"
   git switch main
   git merge develop -m "release: configure github username"
   git switch develop
   ```

   > Не копируйте `YOUR_GITHUB_USERNAME` буквально: это плейсхолдер.
   > Для этого проекта команда выглядит так:
   > `make configure-github USERNAME=DanaAFK`.
   > Скрипт проверяет формат username и отклоняет плейсхолдеры.

3. Подключить `origin` и запушить:

   ```bash
   make github USERNAME=YOUR_GITHUB_USERNAME
   git push --tags
   ```

   > Репозиторий должен уже существовать и быть пустым. Если `make github`
   > пишет `repository not found`, создайте его на
   > <https://github.com/new> без README, .gitignore и license.
   > Если push просит пароль, используйте вход через PyCharm
   > (`Git -> GitHub -> Log In`) или `gh auth login`: обычный пароль
   > GitHub для HTTPS не подходит.

4. Включить Actions и Pages по шагу 12.
5. Защитить `main` статусами `Lint`, `Tests (Python 3.11)`,
   `Tests (Python 3.12)`, `Validate containers`, `Docker smoke`.
6. Открыть проект в PyCharm по [PYCHARM_SETUP.md](PYCHARM_SETUP.md).
7. Проверить первый зелёный pipeline и опубликовать ссылку в LinkedIn.
