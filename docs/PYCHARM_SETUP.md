# Настройка PyCharm CE

Проверено на PyCharm CE и macOS. Версии меню могут немного отличаться.

## 1. Открыть проект

`File -> Open` -> выбрать папку:

```text
/Users/jobanyjrot/Projects/qa-automation-framework
```

Не открывайте отдельно папку `tests` или `app`. PyCharm должен видеть корень,
где лежат `pyproject.toml` и `.venv`.

## 2. Выбрать интерпретатор

`PyCharm -> Settings -> Project: qa-automation-framework -> Python Interpreter`.

Нажмите `Add Interpreter -> Add Local Interpreter -> Existing`.

Укажите:

```text
/Users/jobanyjrot/Projects/qa-automation-framework/.venv/bin/python
```

Если venv ещё нет, создайте его в терминале:

```bash
cd ~/Projects/qa-automation-framework
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

После выбора интерпретатора PyCharm увидит установленные пакеты.

## 3. Пометить корни

`Settings -> Project Structure`:

- `app` -> `Sources`;
- `framework` -> `Sources`;
- `tests` -> `Tests`.

Это нужно, чтобы импорты `from app...` и `from framework...` работали
и PyCharm правильно находил тесты.

## 4. Проверить pytest

`Settings -> Tools -> Python Integrated Tools`:

- Default test runner: `pytest`.

Создайте Run Configuration:

`Run -> Edit Configurations -> + -> Python tests -> pytest`.

Параметры:

```text
Target: Script path
Path: /Users/jobanyjrot/Projects/qa-automation-framework/tests
Working directory: /Users/jobanyjrot/Projects/qa-automation-framework
Interpreter: .venv/bin/python
```

Запуск: зелёный треугольник или `Ctrl+Shift+R`.

Точка останова: клик слева от номера строки, затем `Debug`.

## 5. Терминал

`View -> Tool Windows -> Terminal`. PyCharm автоматически активирует `.venv`,
если интерпретатор выбран правильно. Проверьте:

```bash
which python
python --version
pytest -q
```

Ожидается путь внутри `.venv` и Python 3.12.

## 6. Git

`Settings -> Version Control -> Git`:

- Path to Git executable: `/usr/bin/git` (или `which git`).
- Test: должно быть `Git version ...`.

`Settings -> Version Control -> GitHub`:

- `Add account` -> `Log In via GitHub`.
- После входа PyCharm сможет создавать PR и пушить без токена вручную.

## 7. Основные операции с Git

`View -> Tool Windows -> Git` или `Cmd+9`.

Вкладки:

- `Commit`: staged changes, сообщение, diff.
- `Log`: история коммитов и веток.
- `Branches`: список веток.
- `Console`: git-команды.

### Создать ветку

В правом нижнем углу нажать на текущую ветку (`develop`) ->
`New Branch from 'develop'` -> имя `feature/sprint-1-postgres`.

Или в терминале:

```bash
git switch develop
git pull
git switch -c feature/sprint-1-postgres
```

### Закоммитить

1. `Cmd+K`.
2. Проверить список файлов.
3. Снять галочки с `.env`, `allure-results`, `.venv`.
4. Написать сообщение.
5. `Commit` или `Commit and Push`.

### Запушить

`Cmd+Shift+K` или `Git -> Push`.

### Создать PR

`Git -> GitHub -> Create Pull Request`.

Base: `develop`, compare: ваша ветка. Заполнить описание.

## 8. Разрешение конфликтов

При merge или pull PyCharm покажет окно `Merge Conflicts`.

1. Выберите файл.
2. Нажмите `Merge`.
3. В трёхпанельном редакторе выберите `Accept Left`, `Accept Right`
   или отредактируйте центр.
4. `Apply`.
5. Запустите тесты.
6. `git add` и `git commit`.

Кнопка `Abort` вернёт состояние до merge.

## 9. Docker

Установите Docker Desktop:

```bash
brew install --cask docker
```

Или используйте Colima:

```bash
brew install colima
colima start
```

Запустите Docker Desktop и дождитесь статуса `Running`.

В PyCharm: `Settings -> Build, Execution, Deployment -> Docker` ->
`+` -> `Docker for Mac` -> `Apply`.

`View -> Tool Windows -> Services` покажет контейнеры.

Или из терминала:

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f api
docker compose down -v
```

## 10. База данных

`View -> Tool Windows -> Database` -> `+` -> `Data Source -> PostgreSQL`.

Параметры:

```text
Host: localhost
Port: 5432
Database: qa
User: qa
Password: qa
```

Скачайте драйвер по подсказке PyCharm. Это удобно для проверки данных,
которые создали тесты.

### 10.1. DB-тесты без Docker

Если Docker ещё не установлен, используйте локальный PostgreSQL через `pgserver`:

```bash
pip install pgserver
make test-db
```

Скрипт создаёт чистую базу `qa_test`, применяет миграции Alembic и запускает
весь набор тестов, включая `tests/db`.

### 10.2. MQ-тесты без Docker

```bash
brew install rabbitmq
rabbitmq-server -detached
make test-all
```

`make test-all` поднимает локальный PostgreSQL через `pgserver`, использует
RabbitMQ на `localhost:5672` и запускает API, DB и MQ тесты.

Для контрактных тестов с WireMock:

```bash
java -jar wiremock-standalone-3.9.1.jar --port 8080 --root-dir infra/wiremock
make test-full
```

### 10.3. UI-тесты

```bash
python -m playwright install chromium
pytest -m ui
```

Playwright запускает локальный Uvicorn-сервер с in-memory хранилищем.
Для отладки можно запустить `pytest -m ui --headed`.

## 11. Allure

Отдельного встроенного просмотрщика нет. Используйте терминал:

```bash
brew install allure
make allure
```

Или:

```bash
pytest --alluredir=allure-results
allure serve allure-results
```

## 12. Полезные настройки

- `Settings -> Editor -> General -> Save Files`: включить автосохранение.
- `Settings -> Tools -> Actions on Save`: `Reformat code`, `Optimize imports`.
- `Settings -> Editor -> Code Style -> Python`: line length 100.
- `Settings -> Editor -> Inspections -> Python`: включить проверки.
- `Settings -> Advanced Settings -> Version Control`: показывать diff перед коммитом.

## 13. Чек-лист первого запуска

- [ ] Проект открыт из корня.
- [ ] Интерпретатор `.venv/bin/python`.
- [ ] `pytest -q` проходит.
- [ ] `ruff check .` проходит.
- [ ] Git identity совпадает с GitHub.
- [ ] GitHub-аккаунт подключён.
- [ ] Ветка `develop` создана.
- [ ] Docker Desktop установлен.
- [ ] Actions и Pages включены на GitHub.
