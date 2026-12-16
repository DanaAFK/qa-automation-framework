# Обучающее руководство по проекту QA Automation Lab

Версия: 1.0.0  
Репозиторий: <https://github.com/DanaAFK/qa-automation-framework>  
Allure-отчёт: <https://DanaAFK.github.io/qa-automation-framework/>

Этот документ объясняет проект от идеи до работающего CI/CD. Его можно читать
подряд или использовать как справочник. Главная цель не просто показать команды,
а объяснить, почему проект устроен именно так и как проверить каждое решение
самостоятельно.

## Содержание

1. [О проекте в одном абзаце](#1-о-проекте-в-одном-абзаце)
2. [Что реализовано и что нужно тестировать](#2-что-реализовано-и-что-нужно-тестировать)
3. [Клонирование и первое знакомство](#3-клонирование-и-первое-знакомство)
4. [Архитектура и почему такая структура](#4-архитектура-и-почему-такая-структура)
5. [Почему тесты расположены именно так](#5-почему-тесты-расположены-именно-так)
6. [Каждый файл проекта кратко](#6-каждый-файл-проекта-кратко)
7. [Как запускать проект локально](#7-как-запускать-проект-локально)
8. [Как устроены тесты](#8-как-устроены-тесты)
9. [Отладка тестов и инфраструктуры](#9-отладка-тестов-и-инфраструктуры)
10. [CI/CD: как работает пайплайн](#10-cicd-как-работает-пайплайн)
11. [Как настроить CI/CD с нуля](#11-как-настроить-cicd-с-нуля)
12. [Email-отчёт о тестах](#12-email-отчёт-о-тестах)
13. [Git-процесс и ветки](#13-git-процесс-и-ветки)
14. [Тонкости, грабли и чек-лист](#14-тонкости-грабли-и-чек-лист)
15. [Глоссарий](#15-глоссарий)

---

## 1. О проекте в одном абзаце

QA Automation Lab - это учебный пет-проект, в котором есть собственный сервис
под тестированием (SUT, service under test) и полноценный тестовый фреймворк
вокруг него. Сервис написан на FastAPI, хранит данные в PostgreSQL, публикует
события в RabbitMQ, вызывает платёжного провайдера через WireMock и имеет
минимальный веб-интерфейс. Тесты проверяют API, базу данных, очередь,
платёжный контракт и UI. Всё запускается локально через pytest и Docker Compose,
а в GitHub Actions выполняются линтеры, матрица Python 3.11/3.12, Docker smoke
и публикация Allure-отчёта на GitHub Pages.

Проект вырос из анализа чужого учебного репозитория. Исходный репозиторий
содержал 6 тестов против публичных демо-сайтов. Там нельзя было проверить
базу данных, очередь или ошибки платёжного провайдера, потому что эти сервисы
не принадлежали автору. Поэтому был сделан отдельный проект со своим сервисом
и собственной инфраструктурой. Подробный разбор есть в [ANALYSIS.md](ANALYSIS.md).

Коротко о цифрах:

- 6 спринтов, теги от `v0.1.0` до `v1.0.0`;
- 90 тестов;
- покрытие `app` и `framework` около 96 процентов;
- порог покрытия в CI: 90 процентов;
- матрица Python 3.11 и 3.12;
- PostgreSQL 16, RabbitMQ 3.13, WireMock 3.9, Playwright, Allure;
- GitHub Actions jobs: lint, tests, containers, smoke, Allure publish, email report.

## 2. Что реализовано и что нужно тестировать

### 2.1. Бизнес-сценарий

Сервис моделирует небольшой поток заказов:

1. Пользователь регистрируется через API.
2. Пользователь создаёт заказ.
3. Сервис сохраняет заказ в PostgreSQL.
4. Сервис публикует событие `order.created` в RabbitMQ.
5. Consumer читает событие и создаёт уведомление в таблице `notifications`.
6. Заказ можно оплатить через `POST /api/v1/orders/{id}/pay`.
7. Платёжный клиент отправляет запрос в WireMock с заголовком `X-Scenario`.
8. WireMock возвращает успех, отказ, 503 или задержку.
9. Сервис сохраняет `payment_status` и `transaction_id`.
10. UI `/ui` показывает заказы и позволяет создать заказ и оплатить его.

### 2.2. Что именно проверяем

| Область | Что проверяем | Почему это важно |
|---|---|---|
| Health | `GET /health` возвращает 200 и статус `ok` | Быстрая проверка доступности сервиса |
| Users API | Создание, чтение, список, удаление, `Location` | Основной CRUD и контракт ответа |
| Валидация | 422 на плохие поля, 409 на дубликаты, 404 на отсутствующих | Негативные сценарии не менее важны позитивных |
| Orders API | Создание заказа, проверка пользователя, событие, список, чтение | Бизнес-правила заказа |
| Payments API | success, declined, error, timeout, 404, 409 | Деградация внешнего провайдера и идемпотентность |
| PostgreSQL | Строки в таблицах, уникальные индексы, каскадное удаление | HTTP-ответ не доказывает, что данные сохранены правильно |
| RabbitMQ | Событие доходит до очереди с нужным payload | Асинхронная часть системы |
| Consumer | Уведомление создаётся один раз, повторы игнорируются | Идемпотентность при повторной доставке |
| WireMock | Заголовок, тело запроса, коды 200/402/503, таймаут | Контракт с внешним провайдером |
| UI | Создание заказа, оплата, отказ, ошибка | Критический пользовательский путь |
| OpenAPI | Наличие публичных путей и схема `UserCreate` | Контракт документации |

### 2.3. Что требуется от тестировщика в этом проекте

Тестировщик должен уметь:

- читать код сервиса и понимать, где находятся бизнес-правила;
- выбирать уровень проверки: unit, API, DB, MQ, contract или UI;
- изолировать тестовые данные;
- проверять не только статус-код, но и состояние системы;
- работать с асинхронностью через таймауты, а не через `sleep`;
- запускать тесты локально и в CI;
- читать отчёт Allure и артефакты падения;
- объяснить, почему тест зеленый и что именно он доказал.

## 3. Клонирование и первое знакомство

### 3.1. Клонировать репозиторий

```bash
git clone https://github.com/DanaAFK/qa-automation-framework.git
cd qa-automation-framework
git fetch --tags
git switch develop
```

Почему `develop`, а не `main`:

- `main` содержит только релизные состояния;
- `develop` является основной веткой разработки;
- `feature/*` это ветки отдельных спринтов;
- теги `v0.1.0` ... `v1.0.0` отмечают завершённые этапы.

Проверить ветки и теги:

```bash
git branch -a
git tag
git log --oneline --decorate --graph --all -20
```

### 3.2. Если проект уже есть локально

В PyCharm откройте именно корень проекта:

```text
File -> Open -> /Users/jobanyjrot/Projects/qa-automation-framework
```

Не открывайте отдельно `tests` или `app`. В корне лежат `pyproject.toml`,
`.git` и `.venv`. Подробная настройка PyCharm есть в
[PYCHARM_SETUP.md](PYCHARM_SETUP.md).

### 3.3. В каком порядке читать проект

Рекомендуемый порядок:

1. [README](../README.md): общая картина и быстрый старт.
2. [ANALYSIS.md](ANALYSIS.md): зачем понадобился собственный сервис.
3. [ROADMAP.md](ROADMAP.md): как проект рос по спринтам.
4. `app/main.py`: точка входа и выбор хранилища, очереди и платёжного клиента.
5. `app/api/users.py`, `app/api/orders.py`: HTTP-контракт.
6. `app/repository.py`, `app/models.py`: хранение и ограничения.
7. `app/messaging.py`, `app/events.py`, `app/consumer.py`: RabbitMQ.
8. `app/payments.py`: платёжный клиент.
9. `app/ui.py`, `app/templates/orders.html`: UI.
10. `tests/conftest.py`: как тесты готовят окружение.
11. `tests/` по уровням: unit, api, db, mq, contract, ui.
12. `.github/workflows/ci.yml`: как всё запускается в CI.

Полезный приём: читать тесты как спецификацию. Название теста, шаги Allure
и утверждения часто объясняют требование быстрее, чем код реализации.

## 4. Архитектура и почему такая структура

### 4.1. Схема

```mermaid
flowchart LR
    subgraph Test["Тестовый фреймворк"]
        UI["Playwright UI"]
        API["API и contract тесты"]
        DB["Проверки БД"]
        MQ["Проверки RabbitMQ"]
        PY["pytest + Allure"]
    end

    subgraph SUT["Сервис под тестированием"]
        FA["FastAPI"]
        PG[("PostgreSQL")]
        RMQ[("RabbitMQ")]
    end

    WM["WireMock: платёжный провайдер"]

    UI --> FA
    API --> FA
    FA --> PG
    FA --> RMQ
    FA --> WM
    DB -. "SQL" .-> PG
    MQ -. "consume" .-> RMQ
    UI --> PY
    API --> PY
    DB --> PY
    MQ --> PY
    PY --> CI["GitHub Actions"]
    CI --> Pages["GitHub Pages: Allure"]
```

### 4.2. Почему сервис находится в том же репозитории

Это учебный стенд, а не тесты против чужого сайта. Свой сервис нужен, чтобы:

- проверять строки в PostgreSQL, а не только HTTP-ответ;
- проверять события в RabbitMQ;
- управлять ошибками платёжного провайдера;
- очищать данные между тестами;
- запускать всё локально и в CI без зависимости от чужого демо-сайта.

В реальной команде сервис и тесты могут жить в разных репозиториях. Здесь они
объединены намеренно: так проще увидеть связь между требованием, реализацией
и проверкой.

### 4.3. Почему папки разделены именно так

| Папка | Роль | Почему отдельно |
|---|---|---|
| `app/` | Сервис под тестированием | Код продукта не смешивается с тестовым кодом |
| `framework/` | Переиспользуемые тестовые помощники | API-клиент и фабрика данных не привязаны к конкретному тесту |
| `pages/` | Page Object для UI | Локаторы и действия браузера отделены от сценариев |
| `tests/` | Тесты по уровням | Легко запускать нужный слой через маркеры |
| `infra/` | WireMock-стабы | Внешний контракт хранится отдельно от кода сервиса |
| `migrations/` | Alembic-миграции | История схемы БД версионируется вместе с кодом |
| `scripts/` | Вспомогательные скрипты | Smoke, скриншоты, локальная БД, GitHub bootstrap |
| `docs/` | Документация | Анализ, roadmap, git, PyCharm, интервью, обучение |
| `.github/` | CI и шаблоны | Пайплайн и PR-процесс рядом с кодом |

Ключевая идея: тест не должен знать, как устроен HTTP-клиент или браузер.
Тест выражает намерение: "создай пользователя", "создай заказ", "оплати".
Детали спрятаны в `framework/api_client.py` и `pages/orders_page.py`.

### 4.4. Почему внутри `app/` такие файлы

| Файл | Ответственность |
|---|---|
| `main.py` | Создаёт FastAPI, подключает роутеры и выбирает адаптеры |
| `config.py` | Читает настройки из переменных окружения и `.env` |
| `db.py` | SQLAlchemy engine, session factory, Base |
| `models.py` | ORM-модели `users`, `orders`, `notifications` |
| `schemas.py` | Pydantic-схемы запросов и ответов |
| `repository.py` | In-memory и SQLAlchemy реализации хранилищ |
| `dependencies.py` | FastAPI Depends: какой репозиторий, publisher и payment client использовать |
| `events.py` | Модель события `order.created` |
| `messaging.py` | In-memory и RabbitMQ publisher |
| `consumer.py` | Обработчик событий и idempotent-запись уведомлений |
| `payments.py` | In-memory и HTTP-клиент платёжного провайдера |
| `api/*.py` | Тонкие HTTP-роутеры |
| `ui.py` | Серверный рендеринг страницы заказов |

Такое разделение упрощает подмену инфраструктуры. Если `DATABASE_URL` пустой,
сервис использует in-memory репозиторий. Если задан, тот же API работает
с PostgreSQL. Тесты могут проверять один и тот же контракт в разных режимах.

## 5. Почему тесты расположены именно так

### 5.1. Порядок папок не является порядком выполнения

В `tests/` лежат папки:

```text
tests/
├── api/
├── contract/
├── db/
├── mq/
├── ui/
└── unit/
```

Pytest по умолчанию собирает файлы в алфавитном порядке, но это не значит,
что тесты должны зависеть от порядка. Наши тесты независимы:

- autouse-фикстура `clean_state` очищает состояние до и после каждого теста;
- фабрика данных генерирует уникальные username и email;
- тесты не передают данные из одного теста в другой;
- suite проверялся в случайном порядке через `pytest-randomly`.

Поэтому "порядок файлов" это порядок для человека, а не для раннера.

### 5.2. Логика слоёв: от дешёвых к дорогим

Если смотреть на стоимость и изоляцию, слои идут так:

1. `unit`: чистые функции и in-memory адаптеры, без сети и БД, самые быстрые.
2. `api`: HTTP-контракт через `TestClient`, без реальной инфраструктуры по умолчанию.
3. `db`: реальный PostgreSQL, проверка строк и ограничений.
4. `mq`: RabbitMQ, проверка публикации и consumer.
5. `contract`: WireMock, проверка внешнего HTTP-контракта.
6. `ui`: Playwright и браузер, самые медленные и дорогие.

В CI все слои запускаются в одном pytest, но с реальными сервисами. Локально
часть слоёв автоматически пропускается, если не заданы переменные окружения.

### 5.3. Почему внутри `tests/api` такие файлы

| Файл | Группа | Почему отдельно |
|---|---|---|
| `test_health.py` | Smoke | Один быстрый тест доступности |
| `test_openapi.py` | Contract/API | Проверка документации и схемы |
| `test_users.py` | Users, позитив | CRUD happy path |
| `test_users_negative.py` | Users, негатив | 409, 422, 404 и границы полей |
| `test_orders.py` | Orders | Создание, список, чтение, событие |
| `test_payments.py` | Payments | Платёжные сценарии и ошибки |

Позитивные и негативные тесты пользователей разнесены, чтобы файл не превращался
в свалку и чтобы можно было быстро запускать нужную группу. Это не техническое
требование pytest, а выбор в пользу читаемости.

### 5.4. Почему `tests/ui` разделён на два файла

- `test_ui_endpoints.py` проверяет HTML-формы через `TestClient`. Это быстро,
  без браузера, ловит ошибки серверной логики и редиректов.
- `test_orders_ui.py` проверяет реальный браузер через Playwright. Это медленнее,
  но доказывает, что пользователь действительно может создать заказ и оплатить.

Такое разделение даёт быструю обратную связь и при этом оставляет настоящий
браузерный слой для критического пути.

### 5.5. Почему есть `tests/unit`, хотя есть API-тесты

Unit-тесты проверяют то, что через API проверить дорого или неудобно:

- in-memory репозитории и их ошибки;
- in-memory publisher и payment client;
- выбор зависимости по наличию `session_factory`;
- маппинг `IntegrityError` в `DuplicateUserError`;
- уникальность фабрики данных на 1000 payload.

Это быстрые тесты, которые помогают локализовать ошибку до запуска инфраструктуры.

## 6. Каждый файл проекта кратко

### 6.1. Корень репозитория и конфигурация

| Файл | Назначение |
|---|---|
| `README.md` | Главная страница проекта: описание, схема, стек, быстрый старт, CI, структура, trade-offs |
| `CHANGELOG.md` | История изменений по версиям в формате Keep a Changelog |
| `LICENSE` | Лицензия MIT |
| `Makefile` | Короткие команды: `make test`, `make test-full`, `make lint`, `make allure`, `make up`, `make smoke`, `make github` |
| `pyproject.toml` | Настройки pytest, coverage, ruff, маркеры, Python path |
| `requirements.txt` | Зафиксированные runtime-зависимости сервиса |
| `requirements-dev.txt` | Runtime-зависимости плюс pytest, Playwright, Faker, Allure, ruff |
| `Dockerfile` | Образ API: Python 3.12 slim, непривилегированный UID 10001, healthcheck |
| `docker-compose.yml` | PostgreSQL, RabbitMQ, WireMock, migrate, API, consumer |
| `alembic.ini` | Конфигурация Alembic |
| `.env.example` | Пример переменных окружения |
| `.gitignore` | Игнорирует `.venv`, `.idea`, `.env`, артефакты тестов |
| `.dockerignore` | Не тащит в образ тесты, документацию, `.venv`, `.git` |
| `.editorconfig` | Единые отступы, кодировка, переводы строк |
| `.gitattributes` | Нормализация текстовых файлов и пометка бинарных |
| `.github/workflows/ci.yml` | Основной CI/CD pipeline |
| `.github/dependabot.yml` | Еженедельные PR на обновление pip- и GitHub Actions-зависимостей |
| `.github/pull_request_template.md` | Шаблон PR: что изменилось, зачем, как проверено, чек-лист |

### 6.2. Миграции и база данных

| Файл | Назначение |
|---|---|
| `migrations/env.py` | Подключает модели к Alembic и берёт `DATABASE_URL` из окружения |
| `migrations/script.py.mako` | Шаблон для новых миграций Alembic |
| `migrations/versions/0001_create_users.py` | Таблица `users` и уникальные индексы username/email |
| `migrations/versions/0002_create_orders.py` | Таблицы `orders` и `notifications`, внешние ключи, каскады |
| `migrations/versions/0003_add_order_payments.py` | Поля `payment_status` и `transaction_id` в `orders` |

Почему миграции отдельно: схема базы данных должна быть версионируемой.
В CI выполняется `alembic upgrade head` и `alembic check`, чтобы новые модели
не расходились с миграциями.

### 6.3. Приложение `app/`

| Файл | Назначение |
|---|---|
| `app/__init__.py` | Делает `app` Python-пакетом |
| `app/main.py` | Создаёт FastAPI, lifespan, подключает health, users, orders, UI; выбирает in-memory или реальные адаптеры |
| `app/config.py` | Pydantic Settings, `lru_cache`, читает `.env` и переменные окружения |
| `app/db.py` | `Base`, `build_engine`, `build_session_factory` |
| `app/models.py` | ORM-модели `UserModel`, `OrderModel`, `NotificationModel` |
| `app/schemas.py` | Pydantic-схемы `UserCreate`, `UserRead`, `OrderCreate`, `OrderRead`, `OrderPayRequest` |
| `app/repository.py` | Протоколы и реализации репозиториев, ошибки `DuplicateUserError`, `UserNotFoundError`, `OrderNotFoundError` |
| `app/dependencies.py` | Функции зависимостей FastAPI и типы `UserRepositoryDep`, `OrderRepositoryDep`, `EventPublisherDep`, `PaymentClientDep` |
| `app/events.py` | Модель `OrderCreatedEvent` с `event_id`, `event_type`, полями заказа и временем |
| `app/messaging.py` | `EventPublisher`, `InMemoryEventPublisher`, `RabbitMQEventPublisher`, exchange `orders`, routing key `order.created` |
| `app/consumer.py` | `handle_order_created` и бесконечный consumer, идемпотентность через уникальные индексы |
| `app/payments.py` | `PaymentClient`, `HttpPaymentClient`, `InMemoryPaymentClient`, `PaymentProviderError` |
| `app/ui.py` | Роуты `/ui`, `/ui/orders`, `/ui/orders/{id}/pay`, рендер Jinja |
| `app/api/__init__.py` | Делает `app.api` пакетом |
| `app/api/health.py` | `GET /health` |
| `app/api/users.py` | CRUD пользователей и обработка ошибок |
| `app/api/orders.py` | Создание, чтение, список заказов и оплата |
| `app/templates/orders.html` | HTML-страница с формой создания, таблицей заказов и формой оплаты |

### 6.4. Тестовый фреймворк и Page Object

| Файл | Назначение |
|---|---|
| `framework/__init__.py` | Делает `framework` пакетом |
| `framework/api_client.py` | `UsersApi` и `OrdersApi`: тонкие обёртки над HTTP-методами |
| `framework/data_factory.py` | `user_payload` и `order_payload`, Faker плюс уникальный UUID-суффикс |
| `pages/__init__.py` | Делает `pages` пакетом |
| `pages/orders_page.py` | Page Object: локаторы по `data-testid`, методы `open`, `create_order`, `row`, `status`, `pay` |

Почему API-клиент и Page Object не лежат в тестах: они переиспользуются
несколькими файлами и меняются по своим причинам. Тест меняется, когда
меняется сценарий, Page Object меняется, когда меняется вёрстка.

### 6.5. Тесты

| Файл | Назначение |
|---|---|
| `tests/__init__.py` | Делает `tests` пакетом |
| `tests/conftest.py` | Общие фикстуры: `client`, `wiremock_mappings`, `clean_state`, `users_api`, `orders_api`; настройка env до импорта `app.main` |
| `tests/async_utils.py` | `run_async`: запускает корутину в отдельном потоке, чтобы не конфликтовать с event loop Playwright |
| `tests/api/test_health.py` | Smoke-проверка `/health` |
| `tests/api/test_openapi.py` | Проверка публичных путей и схемы `UserCreate` |
| `tests/api/test_users.py` | Позитивный CRUD пользователей |
| `tests/api/test_users_negative.py` | Дубликаты, невалидные поля, 404 |
| `tests/api/test_orders.py` | Создание заказа, событие, валидация, чтение, список |
| `tests/api/test_payments.py` | success, declined, error, timeout, 404, 409 |
| `tests/db/test_users_db.py` | Строка пользователя в PostgreSQL, уникальный email, удаление, порядок |
| `tests/db/test_orders_db.py` | Строка заказа, каскад, пустые notifications, сохранение оплаты |
| `tests/mq/test_rabbitmq.py` | Публикация события и чтение из временной очереди |
| `tests/mq/test_consumer.py` | Consumer создаёт уведомление, повтор event_id и повтор order_id игнорируются |
| `tests/contract/test_payment_client.py` | Контракт с WireMock: success, declined, 503, 404, timeout, журнал запросов |
| `tests/ui/test_orders_ui.py` | 4 браузерных сценария Playwright |
| `tests/ui/test_ui_endpoints.py` | 8 быстрых тестов HTML-форм через TestClient |
| `tests/ui/conftest.py` | `live_server`, `seeded_user`, `orders_page` для UI |
| `tests/unit/test_data_factory.py` | Уникальность 1000 payload и override-параметры |
| `tests/unit/test_dependencies.py` | Выбор in-memory или SQLAlchemy зависимости |
| `tests/unit/test_in_memory_repository.py` | In-memory пользователи |
| `tests/unit/test_in_memory_order_repository.py` | In-memory заказы и оплата |
| `tests/unit/test_in_memory_publisher.py` | In-memory publisher и reset |
| `tests/unit/test_in_memory_payment_client.py` | In-memory платёжные сценарии |
| `tests/unit/test_sql_repository_errors.py` | Маппинг `IntegrityError` и `OrderNotFoundError` через fake session |

Подробное описание тестов находится в [разделе 8](#8-как-устроены-тесты).

### 6.6. Инфраструктура WireMock

| Файл | Назначение |
|---|---|
| `infra/wiremock/mappings/payment-success.json` | `X-Scenario: success` возвращает 200 и `authorized` |
| `infra/wiremock/mappings/payment-declined.json` | `X-Scenario: declined` возвращает 402 и `declined` |
| `infra/wiremock/mappings/payment-error.json` | `X-Scenario: error` возвращает 503 |
| `infra/wiremock/mappings/payment-timeout.json` | `X-Scenario: timeout` отвечает 200 с задержкой 1000 мс |

В тестах маппинги загружаются через Admin API в фикстуре `wiremock_mappings`.
Это значит, что CI не зависит от монтирования папки в контейнер.

### 6.7. Скрипты

| Файл | Назначение |
|---|---|
| `scripts/smoke.py` | E2E smoke для Docker Compose: пользователь, два заказа, success и declined |
| `scripts/test_with_local_pg.py` | Поднимает локальный PostgreSQL через `pgserver`, создаёт `qa_test`, применяет миграции и запускает pytest |
| `scripts/check_docs_links.py` | Проверяет относительные ссылки в README, CHANGELOG и `docs/*.md` |
| `scripts/bootstrap_github.sh` | Проверяет username и существование репозитория, настраивает `origin`, пушит `main` и `develop` |
| `scripts/configure_github.py` | Подставляет GitHub username в README, проверяет формат и отклоняет заглушки |
| `scripts/capture_ui.py` | Запускает сервер, создаёт демо-данные и сохраняет `docs/assets/orders-ui.png` |
| `scripts/record_ui_demo.py` | Записывает короткое видео UI через Playwright в `docs/assets/orders-ui-demo.webm` |

### 6.8. Документация

| Файл | Назначение |
|---|---|
| `docs/ANALYSIS.md` | Разбор upstream-проекта и обоснование собственного стенда |
| `docs/ROADMAP.md` | План спринтов и критерии готовности |
| `docs/GIT_WORKFLOW.md` | Подробный гайд по веткам, PR, merge, CI |
| `docs/PYCHARM_SETUP.md` | Настройка PyCharm CE, интерпретатора, Git, Docker, БД |
| `docs/INTERVIEW_STORIES.md` | Три истории для собеседования в формате STAR |
| `docs/PORTFOLIO_SNIPPETS.md` | Тексты для GitHub, LinkedIn, CV и демо |
| `docs/LEARNING_GUIDE.md` | Этот обучающий документ |
| `docs/assets/orders-ui.png` | Скриншот UI для README и social preview |
| `docs/assets/orders-ui-demo.webm` | Короткое видео демонстрации UI |

## 7. Как запускать проект локально

### 7.1. Подготовка окружения

```bash
cd ~/Projects/qa-automation-framework
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-dev.txt
python -m playwright install chromium
```

Проверка:

```bash
python --version
pytest --version
ruff --version
```

В проекте уже есть `.venv` с Python 3.12.8. Если он существует, создавать новый
не нужно, достаточно выбрать его в PyCharm.

### 7.2. Быстрый запуск без инфраструктуры

```bash
pytest -q
```

Что происходит по умолчанию:

- `DATABASE_URL` пустой, значит используется in-memory репозиторий;
- `RABBITMQ_URL` пустой, значит используется in-memory publisher;
- `WIREMOCK_URL` пустой, значит используется in-memory payment client;
- DB-тесты, RabbitMQ-тесты и contract-тесты пропускаются через `skipif`;
- API, unit, UI-формы и Playwright-тесты работают.

Это быстрый цикл обратной связи. Он не требует Docker, PostgreSQL или RabbitMQ.

### 7.3. Запуск с реальным PostgreSQL без Docker

```bash
pip install pgserver
make test-db
```

`make test-db` запускает `scripts/test_with_local_pg.py`. Скрипт:

1. поднимает локальный PostgreSQL в `~/.cache/qa-pgserver`;
2. удаляет и создаёт базу `qa_test`;
3. выставляет `DATABASE_URL` на неё;
4. выполняет `alembic upgrade head`;
5. запускает pytest.

После этого DB-тесты уже не пропускаются. Это удобный fallback, если Docker
не установлен.

### 7.4. Запуск с RabbitMQ

```bash
brew install rabbitmq
rabbitmq-server -detached
make test-all
```

`make test-all` использует:

- локальный PostgreSQL через `pgserver`;
- RabbitMQ на `amqp://guest:guest@localhost:5672/`.

MQ-тесты publisher и consumer будут выполнены. Contract-тесты пока пропустятся,
если WireMock не запущен.

### 7.5. Полный запуск с WireMock

Вариант без Docker:

```bash
java -jar wiremock-standalone-3.9.1.jar \
  --port 8080 --root-dir infra/wiremock
```

В другом терминале:

```bash
make test-full
```

`make test-full` запускает PostgreSQL через `pgserver`, RabbitMQ на `guest/guest`
и WireMock на `localhost:8080`. В этом режиме выполняются все 90 тестов.

Вариант с Docker Compose:

```bash
docker compose up -d postgres rabbitmq wiremock
export DATABASE_URL=postgresql+psycopg://qa:qa@localhost:5432/qa
export RABBITMQ_URL=amqp://qa:qa@localhost:5672/
export WIREMOCK_URL=http://localhost:8080
alembic upgrade head
pytest -q
```

Обратите внимание: в Docker Compose RabbitMQ использует `qa/qa`, а `make test-full`
ожидает `guest/guest`. Это разные способы запуска, не смешивайте переменные.

### 7.6. Полезные команды Makefile

| Команда | Что делает |
|---|---|
| `make install` | Создаёт `.venv` и ставит зависимости |
| `make test` | `pytest` без дополнительных env |
| `make test-db` | PostgreSQL через `pgserver` |
| `make test-all` | PostgreSQL через `pgserver` плюс RabbitMQ |
| `make test-full` | PostgreSQL, RabbitMQ и WireMock |
| `make lint` | `ruff check .` и `ruff format --check .` |
| `make format` | Автоисправление ruff |
| `make cov` | pytest с покрытием |
| `make allure` | pytest с `allure-results`, затем `allure serve` |
| `make up` | `docker compose up --build -d` |
| `make down` | `docker compose down -v` |
| `make smoke` | Compose up, smoke.py, compose down |
| `make migrate` | `alembic upgrade head` |
| `make screenshot` | Скриншот UI |
| `make demo` | Видео UI |
| `make github` | Bootstrap GitHub remote и push |
| `make configure-github` | Подстановка username в README |

### 7.7. Запуск полного стека в Docker

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
curl http://localhost:8000/health
```

Сервисы:

- API: <http://localhost:8000/docs>
- UI: <http://localhost:8000/ui>
- WireMock Admin: <http://localhost:8080/__admin>
- RabbitMQ Management: <http://localhost:15672>, логин `qa`, пароль `qa`
- PostgreSQL: `localhost:5432`, логин `qa`, пароль `qa`, база `qa`

Важно: сервис `migrate` выполняет `alembic upgrade head` и завершается. API и
consumer стартуют только после успешного завершения migrate и healthcheck
PostgreSQL и RabbitMQ.

### 7.8. Allure локально

```bash
make allure
```

Или вручную:

```bash
pytest --alluredir=allure-results
allure serve allure-results
```

`make allure` запускает тесты и открывает отчёт. В Allure видны шаги, вложения
и статусы. Для публичного отчёта используется GitHub Pages.

### 7.9. Выборочный запуск тестов

```bash
pytest -m smoke
pytest -m api
pytest -m unit
pytest -m db
pytest -m mq
pytest -m contract
pytest -m ui
pytest -m regression
pytest -m "api and not regression"
pytest -k "payment and success"
pytest tests/api/test_users.py -q
```

Маркеры описаны в `pyproject.toml`. `--strict-markers` не даёт опечатке в маркере
пройти незаметно.

## 8. Как устроены тесты

### 8.1. Общие фикстуры

`tests/conftest.py` выполняет несколько важных действий:

1. До импорта `app.main` выставляет переменные окружения:
   - `DATABASE_URL` берётся из `TEST_DATABASE_URL`, если она задана;
   - `RABBITMQ_URL` из `TEST_RABBITMQ_URL`;
   - `WIREMOCK_URL` из `TEST_WIREMOCK_URL`.
2. Создаёт `TestClient` для FastAPI.
3. Загружает WireMock-маппинги через Admin API.
4. Очищает состояние до и после каждого теста.
5. Отдаёт фикстуры `users_api` и `orders_api`.

Почему env выставляются до импорта: `app.config.get_settings` кешируется через
`lru_cache`, а `app.main` создаёт приложение и читает настройки при импорте.
Если выставить env после импорта, приложение может остаться в in-memory режиме.

Фикстура `clean_state` работает так:

- если `client.app.state.session_factory` отсутствует, вызывается `reset()`
  у in-memory репозиториев, publisher и payment client;
- если session_factory есть, таблицы очищаются в порядке
  `notifications`, `orders`, `users`, чтобы не нарушить внешние ключи.

Это делает тесты независимыми от порядка.

### 8.2. API-тесты

`tests/api/test_health.py`:

- проверяет `GET /health`, статус 200, `status == "ok"`, имя сервиса.

`tests/api/test_openapi.py`:

- проверяет наличие публичных путей в `/openapi.json`;
- проверяет, что схема `UserCreate` требует `name`, `username`, `email`,
  а у email формат `email`.

`tests/api/test_users.py`:

- создание пользователя: 201, поля ответа, `Location`;
- чтение по id;
- пустой список;
- список после создания двух пользователей;
- удаление: 204, затем 404.

`tests/api/test_users_negative.py`:

- дубликат username: 409;
- дубликат email: 409;
- невалидный email: 422, параметризация;
- отсутствующее обязательное поле: 422;
- невалидный username: 422, параметризация;
- слишком длинное имя: 422;
- неизвестный пользователь: 404;
- удаление неизвестного пользователя: 404.

`tests/api/test_orders.py`:

- создание заказа: 201, поля, `Location`;
- если publisher in-memory, проверяется, что событие опубликовано;
- создание заказа для неизвестного пользователя: 404;
- отклонённый заказ не публикует событие;
- amount 0 и -1: 422;
- чтение заказа;
- неизвестный заказ: 404;
- список заказов в порядке вставки.

`tests/api/test_payments.py`:

- success: 200, `payment_status == "paid"`, есть `transaction_id`;
- declined: 200, `payment_status == "declined"`, есть `transaction_id`;
- error: 502, в БД `payment_status == "failed"`, `transaction_id is None`;
- timeout: 502, `payment_status == "failed"`;
- оплата неизвестного заказа: 404;
- повторная оплата уже оплаченного заказа: 409.

Важно: в CI с `WIREMOCK_URL` API-тесты оплаты используют реальный HTTP-клиент
и WireMock. Локально без `WIREMOCK_URL` используется in-memory клиент.

### 8.3. DB-тесты

`tests/db/test_users_db.py`:

- созданный через API пользователь есть в таблице `users`;
- уникальный индекс не даёт вставить дубликат email, ожидается `IntegrityError`;
- удаление через API удаляет строку;
- пользователи читаются в порядке id.

`tests/db/test_orders_db.py`:

- созданный заказ есть в таблице `orders` с правильными полями;
- удаление пользователя каскадно удаляет его заказы;
- таблица `notifications` изначально пуста;
- успешная оплата сохраняет `payment_status` и `transaction_id` в строке заказа.

Эти тесты помечены `skipif(not get_settings().database_url, ...)`. Если база
не настроена, они пропускаются, а не падают.

### 8.4. MQ-тесты

`tests/mq/test_rabbitmq.py`:

- создаёт временную exclusive-очередь и привязывает её к exchange `orders`
  по routing key `order.created`;
- публикует событие через `RabbitMQEventPublisher`;
- ждёт сообщение через `queue.get(timeout=10, fail=False)`;
- проверяет, что payload совпадает.

`tests/mq/test_consumer.py`:

- вызывает `handle_order_created` напрямую с реальной session factory;
- проверяет, что создаётся ровно одно уведомление;
- повторный вызов с тем же `event_id` возвращает `False` и не создаёт дубликат;
- новое событие для того же `order_id` тоже игнорируется благодаря уникальному
  ограничению на `order_id`.

Почему consumer-тест требует только `DATABASE_URL`, а не `RABBITMQ_URL`:
он проверяет обработчик события, а не транспорт. Транспорт проверяет
`test_rabbitmq.py`.

### 8.5. Contract-тесты

`tests/contract/test_payment_client.py` проверяет `HttpPaymentClient` против
WireMock:

- success: 200, `authorized`, `transaction_id`;
- declined: 402, `declined`, причина `insufficient_funds`;
- error: 503 превращается в `PaymentProviderError`;
- неизвестный сценарий: 404 превращается в `PaymentProviderError`;
- timeout: клиент с таймаутом 0.2 секунды получает ошибку таймаута.

Дополнительно тест success проверяет журнал WireMock:

- заголовок `X-Scenario` равен `success`;
- тело запроса содержит `order_id`, `amount`, `currency`.

Это важно: проверяется не только ответ, но и то, что сервис отправил правильный
запрос. Фикстура `clear_wiremock_journal` очищает журнал перед каждым тестом.

### 8.6. UI-тесты

`tests/ui/test_ui_endpoints.py` проверяет серверные формы без браузера:

- страница `/ui` рендерится;
- создание заказа через форму и редирект 303;
- оплата success через форму;
- ошибка провайдера через форму;
- amount 0 показывает сообщение;
- неизвестный пользователь показывает сообщение;
- неизвестный заказ редиректит с ошибкой;
- повторная оплата редиректит с ошибкой.

`tests/ui/test_orders_ui.py` проверяет браузер:

- создать заказ через UI и увидеть строку со статусом `pending`;
- оплатить success и увидеть `paid`;
- оплатить declined и увидеть `declined`;
- оплатить error, увидеть сообщение и статус `failed`.

`tests/ui/conftest.py`:

- `live_server` поднимает отдельный Uvicorn на свободном порту с пустыми
  `DATABASE_URL`, `RABBITMQ_URL`, `WIREMOCK_URL`, то есть в in-memory режиме;
- `seeded_user` создаёт пользователя через API;
- `orders_page` создаёт Page Object.

Почему UI-тесты не требуют PostgreSQL: они проверяют интерфейс и критический
путь. Данные и инфраструктуру проверяют другие слои.

### 8.7. Unit-тесты

`tests/unit/test_data_factory.py`:

- 1000 пользователей имеют уникальные username и email;
- `order_payload` поддерживает override.

`tests/unit/test_dependencies.py`:

- без session_factory возвращается in-memory репозиторий;
- с session_factory возвращается SQLAlchemy-репозиторий;
- publisher берётся из app.state или in-memory по умолчанию.

`tests/unit/test_in_memory_repository.py`:

- создание, чтение, дубликаты, удаление, reset.

`tests/unit/test_in_memory_order_repository.py`:

- создание, чтение, reset, `mark_payment`, ошибка неизвестного заказа.

`tests/unit/test_in_memory_publisher.py`:

- публикация события и reset.

`tests/unit/test_in_memory_payment_client.py`:

- success, declined, error/timeout, reset.

`tests/unit/test_sql_repository_errors.py`:

- `IntegrityError` при commit превращается в `DuplicateUserError` и вызывает rollback;
- `mark_payment` для отсутствующего заказа выбрасывает `OrderNotFoundError`.

Unit-тесты не поднимают ни БД, ни сеть. Они быстрые и точные.

### 8.8. Маркеры и Allure

Маркеры задаются в `pyproject.toml`:

- `smoke`: критический путь;
- `unit`: изолированные unit-тесты;
- `api`: HTTP API;
- `db`: PostgreSQL;
- `mq`: RabbitMQ;
- `contract`: внешний контракт;
- `ui`: UI и Playwright;
- `regression`: регрессионный набор.

Allure-аннотации:

- `@allure.feature` группирует по компоненту;
- `@allure.story` группирует по сценарию;
- `@allure.title` задаёт понятное имя;
- `with allure.step(...)` показывает шаги в отчёте.

В отчёте видно, какой шаг упал и какие данные использовались. Это ускоряет
разбор падения без чтения исходников.

## 9. Отладка тестов и инфраструктуры

### 9.1. Базовая отладка в PyCharm

1. Поставьте точку останова слева от номера строки.
2. Нажмите `Debug` на тесте или Run Configuration.
3. В окне Debug смотрите:
   - `Frames`: стек вызовов;
   - `Variables`: значения переменных;
   - `Evaluate Expression`: вычислить выражение;
   - `Console`: вывод pytest и приложения.

Полезно дебажить:

- фикстуру `clean_state`, если тест видит чужие данные;
- `get_settings`, если приложение не переключается на реальную БД;
- `HttpPaymentClient.authorize`, если контракт с WireMock не сходится;
- `handle_order_created`, если consumer создаёт дубликаты.

### 9.2. Полезные флаги pytest

```bash
pytest -x                  # остановиться на первом падении
pytest --maxfail=1         # то же, но явно
pytest -vv                 # подробный вывод
pytest -s                  # показать print и логи
pytest -k "payment"        # тесты по подстроке
pytest -m "api and not regression"
pytest --lf                # только последние упавшие
pytest --ff                # сначала упавшие, потом остальные
pytest --pdb               # войти в pdb при падении
pytest --alluredir=allure-results
pytest --cov=app --cov=framework --cov-report=term-missing
```

Порядок отладки:

1. Запустить один тест с `-vv`.
2. Посмотреть, на каком assert упал.
3. Посмотреть фикстуры и данные.
4. Проверить, какой адаптер включён: in-memory или реальный.
5. Проверить логи инфраструктуры.
6. Воспроизвести тот же env, что в CI.

### 9.3. Отладка Playwright

```bash
pytest -m ui --headed
pytest -m ui --slowmo=500
pytest tests/ui/test_orders_ui.py -k success -vv
```

В `pyproject.toml` включены:

```text
--tracing=retain-on-failure
--screenshot=only-on-failure
```

При падении смотрите `test-results/`. Trace можно открыть:

```bash
playwright show-trace test-results/<папка>/trace.zip
```

Trace показывает DOM, скриншоты, сеть и действия. Это главный инструмент
разбора UI-падения.

### 9.4. Отладка async и Playwright

Playwright sync API держит event loop в главном потоке. Если после UI-теста
вызвать `asyncio.run()` в том же потоке, можно получить ошибку
`cannot be called from a running event loop`. Поэтому в `tests/async_utils.py`
есть `run_async`:

```python
with ThreadPoolExecutor(max_workers=1) as executor:
    return executor.submit(asyncio.run, coroutine).result()
```

Корутина выполняется в отдельном потоке со своим event loop. Это позволяет
спокойно сочетать sync Playwright и async `aio_pika`/`httpx` в одном прогоне.

### 9.5. Отладка базы данных

Через Docker:

```bash
docker compose exec postgres psql -U qa -d qa \
  -c "select id, username, email from users;"
docker compose exec postgres psql -U qa -d qa \
  -c "select id, user_id, payment_status, transaction_id from orders;"
docker compose exec postgres psql -U qa -d qa \
  -c "select id, order_id, event_id, message from notifications;"
```

Проверить миграции:

```bash
alembic current
alembic history
alembic check
```

`alembic check` сравнивает модели и миграции. Если модель изменили, а миграцию
не создали, проверка упадёт.

### 9.6. Отладка RabbitMQ

```bash
docker compose logs -f rabbitmq
docker compose logs -f consumer
```

Management UI: <http://localhost:15672>, логин `qa`, пароль `qa`.

Проверьте:

- exchange `orders` существует;
- очередь `notifications` привязана к `order.created`;
- сообщения не застряли в `Ready` или `Unacked`;
- consumer запущен и не падает.

В тестах не используется `sleep`. Ожидание сообщения идёт через
`queue.get(timeout=10, fail=False)`. Если сообщение не пришло, тест падает
по таймауту, а не зависает.

### 9.7. Отладка WireMock

```bash
docker compose logs -f wiremock
curl http://localhost:8080/__admin/mappings
curl http://localhost:8080/__admin/requests
```

Проверьте:

- маппинг с нужным `X-Scenario` загружен;
- запрос действительно пришёл;
- заголовок и тело совпадают;
- для timeout задержка больше таймаута клиента.

Если тесты contract пропущены, проверьте `WIREMOCK_URL`. Если он пустой,
`skipif` пропускает файл целиком.

### 9.8. Отладка Docker Compose

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f migrate
docker compose logs -f consumer
```

Частые причины:

- Docker Desktop или Colima не запущены;
- порт 5432, 5672, 8080 или 8000 занят другим процессом;
- RabbitMQ не успел пройти healthcheck;
- миграция упала и API не стартовал;
- контейнер запущен под непривилегированным пользователем, но файлы доступны.

### 9.9. Как воспроизвести CI локально

CI выставляет:

```text
ENVIRONMENT=ci
DATABASE_URL=postgresql+psycopg://qa:qa@localhost:5432/qa
RABBITMQ_URL=amqp://qa:qa@localhost:5672/
WIREMOCK_URL=http://localhost:8080
```

Локально с Docker:

```bash
docker compose up -d postgres rabbitmq wiremock
DATABASE_URL=postgresql+psycopg://qa:qa@localhost:5432/qa \
RABBITMQ_URL=amqp://qa:qa@localhost:5672/ \
WIREMOCK_URL=http://localhost:8080 \
ENVIRONMENT=ci \
pytest -q
```

Если локально тест проходит, а в CI падает, сравните:

- версию Python;
- переменные окружения;
- наличие сервисов и healthcheck;
- порядок миграций;
- версию браузера Playwright;
- путь к файлам;
- кэш pip или Docker.

## 10. CI/CD: как работает пайплайн

### 10.1. Что такое CI и CD в этом проекте

CI (continuous integration) проверяет каждый push и pull request:

- линтеры;
- тесты на двух версиях Python;
- сборку контейнера;
- Docker smoke.

CD (continuous delivery) здесь означает не деплой самого приложения, а
автоматическую публикацию отчёта Allure на GitHub Pages и отправку email-отчёта.
Сервис не выкатывается в продакшен, это учебный стенд.

### 10.2. Триггеры

`ci.yml` запускается:

- на `push` в `main` и `develop`;
- на `pull_request` в `main` и `develop`;
- вручную через `workflow_dispatch`.

`concurrency` отменяет предыдущий запуск на той же ветке, если пришёл новый.
Это экономит ресурсы и не даёт старому прогону перезаписать новый отчёт.

`permissions: contents: write` нужен, чтобы job `allure-report` мог публиковать
ветку `gh-pages`.

### 10.3. Job `lint`

Что делает:

1. Checkout.
2. Python 3.12.
3. `pip install -r requirements-dev.txt`.
4. `pip check`.
5. `ruff check .`.
6. `ruff format --check .`.
7. `python scripts/check_docs_links.py`.
8. `shellcheck scripts/*.sh`.
9. `hadolint` для Dockerfile.

Почему отдельный job: он самый быстрый. Если формат или линтер сломаны, нет
смысла ждать 20 минут тестов.

### 10.4. Job `test` и матрица

Матрица:

```yaml
python-version: ["3.11", "3.12"]
```

`fail-fast: false` нужен, чтобы обе версии Python дали результат, даже если
одна упала. Это полезно для диагностики.

Service containers:

- `postgres:16-alpine` с healthcheck `pg_isready`;
- `rabbitmq:3.13-management-alpine` с healthcheck `rabbitmq-diagnostics -q ping`;
- `wiremock/wiremock:3.9.1`.

На уровне job сервисы доступны на `localhost` через проброшенные порты.
Поэтому env:

```text
DATABASE_URL=postgresql+psycopg://qa:qa@localhost:5432/qa
RABBITMQ_URL=amqp://qa:qa@localhost:5672/
WIREMOCK_URL=http://localhost:8080
```

Шаги job:

1. Checkout.
2. Setup Python с кэшем pip.
3. Установка зависимостей.
4. `pip check`.
5. `python -m playwright install --with-deps chromium`.
6. `alembic upgrade head`.
7. `alembic check`.
8. `pytest` с:
   - `--alluredir=allure-results`;
   - `--cov=app --cov=framework`;
   - `--cov-report=term-missing`, `--cov-report=xml`;
   - `--cov-fail-under=90`.
9. Upload `allure-results` всегда.
10. Upload `coverage.xml` всегда.
11. Upload `test-results` при падении.

Почему артефакты загружаются с `if: always()`: даже если тесты упали, нужно
посмотреть отчёт и покрытие. Playwright-артефакты загружаются только при
падении, потому что при успехе они не нужны.

### 10.5. Job `containers`

Проверяет:

- `docker compose config --quiet`;
- сборку Docker-образа API через `docker/build-push-action`;
- кэш слоёв через GitHub Actions cache.

Это ловит ошибки в Dockerfile и compose до запуска полного стека.

### 10.6. Job `smoke`

Что делает:

1. `docker compose up --build -d`.
2. Ждёт `http://localhost:8000/health` в цикле до 120 секунд.
3. Запускает `python3 scripts/smoke.py`.
4. При падении печатает `docker compose logs`.
5. Всегда выполняет `docker compose down -v`.

`smoke.py` проверяет реальный сценарий:

- создать пользователя;
- создать заказ;
- оплатить success и получить `paid`;
- создать второй заказ;
- оплатить declined и получить `declined`.

Это доказывает, что контейнеры, миграции, API, WireMock и PostgreSQL работают
вместе.

### 10.7. Job `allure-report`

Условие:

```text
workflow_dispatch или push в main
```

`needs: test` означает, что отчёт публикуется только после успешных тестов.

Шаги:

1. Checkout ветки `gh-pages` в папку `gh-pages`.
   `continue-on-error: true` нужен для первого запуска, когда ветки ещё нет.
2. Скачать артефакт `allure-results-3.12`.
3. Скопировать `gh-pages/history` в `allure-results/history`.
4. Установить Node.js 20.
5. Установить `allure-commandline`.
6. Сгенерировать отчёт в `allure-report`.
7. Опубликовать в `gh-pages` через `peaceiris/actions-gh-pages`.

Почему `history` копируется: Allure использует историю для трендов и
сравнения с предыдущими запусками. Если историю не сохранять, отчёт будет
показывать только последний прогон.

### 10.8. Job `notify`

Отправляет email-отчёт после тестов и smoke. Условие:

- запуск не на pull request;
- job выполняется всегда, даже если тесты упали;
- шаг отправки выполняется только если заданы SMTP-секреты.

Если секреты не настроены, шаг просто пропускается, пайплайн остаётся зелёным.
Подробная настройка описана в [разделе 12](#12-email-отчёт-о-тестах).

### 10.9. Как читать пайплайн

В GitHub:

1. Откройте `Actions`.
2. Выберите `CI`.
3. Откройте нужный запуск.
4. Смотрите jobs слева.
5. Внутри job разверните шаги.
6. Артефакты внизу страницы запуска.
7. Если упал тест, скачайте `allure-results` и `playwright-artifacts`.
8. Если упал smoke, смотрите `docker compose logs` в шаге.

Красный CI нельзя мержить. Зелёный CI это условие для PR.

### 10.10. Как добавить новый тест в CI

Pytest автоматически находит файлы `test_*.py` и функции `test_*`. Если тест
использует существующие сервисы, ничего в CI менять не нужно.

Если нужен новый сервис:

- добавьте его в `services` job `test`;
- добавьте healthcheck;
- добавьте переменную окружения;
- обновите `docker-compose.yml` для локального запуска;
- опишите шаг в этом документе.

Если тест медленный, добавьте маркер и запускайте его отдельно или включите
в `regression`.

## 11. Как настроить CI/CD с нуля

### 11.1. Создать репозиторий

1. Откройте <https://github.com/new>.
2. Имя: `qa-automation-framework`.
3. Видимость: Public.
4. Не добавляйте README, `.gitignore` и license, если пушите существующий проект.
5. Создайте репозиторий.

### 11.2. Настроить remote и запушить

```bash
cd ~/Projects/qa-automation-framework
git remote -v
git remote set-url origin https://github.com/DanaAFK/qa-automation-framework.git
git push -u origin main
git push -u origin develop
git push --tags
```

В проекте есть скрипт:

```bash
make github USERNAME=DanaAFK
```

Он проверяет, что репозиторий существует, и пушит `main` и `develop`.

### 11.3. Включить Actions

1. Откройте репозиторий на GitHub.
2. `Settings -> Actions -> General`.
3. `Workflow permissions`: `Read and write permissions`.
4. Сохраните.

Без `Read and write` job `allure-report` не сможет пушить в `gh-pages`.

### 11.4. Включить GitHub Pages

1. `Settings -> Pages`.
2. `Build and deployment -> Source`: `Deploy from a branch`.
3. Branch: `gh-pages`, folder `/ (root)`.
4. Сохраните.

После первого успешного запуска на `main` отчёт будет доступен:

```text
https://DanaAFK.github.io/qa-automation-framework/
```

### 11.5. Защитить `main`

`Settings -> Branches -> Add branch protection rule`:

- Branch name pattern: `main`;
- Require a pull request before merging;
- Require status checks to pass before merging:
  - `Lint`;
  - `Tests (Python 3.11)`;
  - `Tests (Python 3.12)`;
  - `Validate containers`;
  - `Docker smoke`;
- Require branches to be up to date before merging.

Email job не обязательно делать обязательным: он опциональный и пропускается
без секретов.

### 11.6. Первый запуск

После push:

1. `Actions -> CI`.
2. Проверьте, что все jobs зелёные.
3. Откройте `Allure` ссылку.
4. Проверьте `gh-pages` ветку.
5. Проверьте, что бейджи в README отображаются.

Если CI упал, порядок разбора:

1. `lint`: версия ruff, формат, ссылки, shellcheck, hadolint.
2. `test`: какую версию Python упала, какой шаг, какие сервисы.
3. `containers`: compose config, Dockerfile.
4. `smoke`: логи compose.
5. `allure-report`: права `GITHUB_TOKEN`, наличие артефакта.

## 12. Email-отчёт о тестах

### 12.1. Как это устроено

В `.github/workflows/ci.yml` есть job `Email report`. Он:

- запускается после `test`, `smoke` и `allure-report`;
- выполняется на push в `main`/`develop` и при ручном запуске;
- не выполняется на pull request, чтобы не спамить;
- пропускается, если не заданы SMTP-секреты;
- отправляет письмо через `dawidd6/action-send-mail@v3`;
- использует `continue-on-error: true`, чтобы падение почты не ломало CI.

В письме:

- ветка, событие, коммит, автор;
- результат `test`, `smoke`, `allure-report`;
- ссылка на запуск в Actions;
- ссылка на Allure.

### 12.2. Какие секреты добавить

GitHub: `Settings -> Secrets and variables -> Actions -> New repository secret`.

| Секрет | Пример | Обязателен |
|---|---|---|
| `SMTP_HOST` | `smtp.mail.ru` или `smtp.gmail.com` | Да |
| `SMTP_PORT` | `465` | Да |
| `MAIL_USERNAME` | `chertilas@mail.ru` | Да |
| `MAIL_PASSWORD` | пароль для внешнего приложения | Да |
| `MAIL_TO` | `chertilas@mail.ru` | Да |
| `MAIL_FROM` | email отправителя, можно не задавать | Нет |

Если `MAIL_FROM` не задан, используется `MAIL_USERNAME`.

### 12.3. Пароль для почты

Обычный пароль от почтового аккаунта часто не подходит, особенно при
двухфакторной защите. Нужен пароль для внешнего приложения.

Для Mail.ru:

1. Откройте настройки почты.
2. Найдите раздел безопасности и паролей для внешних приложений.
3. Создайте пароль для SMTP.
4. Скопируйте его в `MAIL_PASSWORD`.

Для Gmail:

1. Включите двухфакторную аутентификацию.
2. Создайте App Password.
3. Используйте его в `MAIL_PASSWORD`.

Не коммитьте пароль в репозиторий и не храните его в `.env` в git.

### 12.4. Порт и secure

В workflow сейчас:

```yaml
secure: true
```

Это соответствует порту `465` с SSL/TLS. Если ваш SMTP работает на `587`
с STARTTLS, укажите в секрете `SMTP_PORT` значение `587` и поменяйте в
workflow:

```yaml
secure: false
```

Проверьте настройки вашего почтового провайдера.

### 12.5. Как проверить

1. Добавьте секреты.
2. Сделайте `push` в `develop` или запустите `CI` вручную.
3. Откройте `Actions -> CI -> последний запуск`.
4. Найдите job `Email report`.
5. Если шаг `Send test report email` пропущен, значит не задан хотя бы один
   из `SMTP_HOST`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`.
6. Если шаг упал, смотрите лог SMTP.
7. Проверьте входящую почту и спам.

GitHub также умеет присылать свои уведомления о падении workflow, но это
отдельная настройка в `Settings -> Notifications`. Job `Email report` нужен
для собственного письма с результатами и ссылками.

## 13. Git-процесс и ветки

### 13.1. Модель веток

Упрощённый Git Flow:

```text
main
  ^
  | release merge + tag
develop
  ^
  | feature branch -> PR -> squash merge
feature/sprint-N-*
```

Правила:

- `main` только релизы;
- `develop` основная разработка;
- `feature/*` одна задача или спринт;
- PR идёт в `develop`;
- релизный PR идёт из `develop` в `main`;
- после релиза ставится тег;
- красный CI не мержим.

### 13.2. Теги

| Тег | Спринт | Что добавлено |
|---|---|---|
| `v0.1.0` ... `v0.1.3` | 0 | FastAPI, users, pytest, Allure, CI, Docker |
| `v0.2.0` | 1 | PostgreSQL, SQLAlchemy, Alembic |
| `v0.3.0` | 2 | Orders, RabbitMQ, consumer |
| `v0.4.0` | 3 | WireMock payments, contract-тесты |
| `v0.5.0` | 4 | UI, Playwright, Page Object |
| `v0.6.0` | 5 | CI matrix, coverage gate, Docker smoke |
| `v1.0.0` | 6 | README, demo, interview stories, релиз |

### 13.3. Типичный цикл

```bash
git switch develop
git pull
git switch -c feature/my-task

# изменения
git add <files>
git commit -m "feat: short description"
git push -u origin feature/my-task
```

Дальше на GitHub:

1. Открыть PR в `develop`.
2. Заполнить шаблон PR.
3. Дождаться зелёного CI.
4. Сделать squash merge.
5. Удалить ветку.

Релиз:

```bash
git switch main
git pull
git merge --no-ff develop -m "release: v1.0.0"
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin main
git push --tags
```

### 13.4. Полезные команды

```bash
git status
git log --oneline --graph --decorate --all
git diff
git diff --staged
git restore <file>
git restore --staged <file>
git commit --amend
git revert <sha>
git fetch --all
git switch develop
git branch -d feature/my-task
```

Подробный гайд с картинками команд и PR-процессом есть в
[GIT_WORKFLOW.md](GIT_WORKFLOW.md).

## 14. Тонкости, грабли и чек-лист

### 14.1. In-memory и реальные сервисы

Главная тонкость проекта: один и тот же сервис умеет работать в двух режимах.

- Если `DATABASE_URL` пустой, используется in-memory репозиторий.
- Если `RABBITMQ_URL` пустой, используется in-memory publisher.
- Если `WIREMOCK_URL` пустой, используется in-memory payment client.

Это удобно для быстрых тестов, но может запутать. Если DB-тесты пропущены,
проверьте `DATABASE_URL`. Если API-тест оплаты не сходил в WireMock, проверьте
`WIREMOCK_URL`: возможно, используется in-memory клиент.

### 14.2. Кеш настроек

`get_settings()` кешируется через `lru_cache`. Если поменять переменную
окружения после первого вызова, приложение может её не увидеть. В тестах env
выставляются до импорта `app.main`. В локальной отладке перезапускайте процесс
или сбрасывайте кеш.

### 14.3. Очистка состояния

In-memory репозитории, publisher и payment client сбрасываются через `reset()`.
В PostgreSQL удаляются строки в порядке:

1. `notifications`;
2. `orders`;
3. `users`.

Если удалить пользователей первыми, внешние ключи не дадут. Если тест видит
данные другого теста, проверьте, что фикстура `clean_state` действительно
выполнилась.

### 14.4. Уникальные данные

Почему `user_payload` добавляет UUID-суффикс: PostgreSQL не очищается между
параллельными запусками так же, как in-memory. Если использовать постоянный
username, тест упадёт на уникальном индексе. Faker даёт реалистичные поля,
UUID даёт уникальность.

### 14.5. Async и Playwright

Не используйте `asyncio.run()` внутри теста, который уже работает с sync
Playwright. Для этого есть `run_async`. Если видите ошибку про event loop,
проверьте, не смешаны ли sync и async API в одном потоке.

### 14.6. Ожидания без sleep

В тестах не должно быть `time.sleep` для ожидания событий. Нужны:

- `queue.get(timeout=...)`;
- `expect(...).to_have_text(...)` в Playwright;
- HTTP-запросы с таймаутом;
- healthcheck-циклы с дедлайном.

`sleep` делает тест медленным и нестабильным. Если событие не пришло за
таймаут, тест должен упасть с понятной ошибкой.

### 14.7. WireMock и контракт

WireMock проверяет не только ответ, но и запрос. Если изменить заголовок
`X-Scenario` или тело, contract-тест упадёт. Это желаемое поведение: контракт
с внешним провайдером должен быть явным.

Маппинги загружаются через Admin API в фикстуре. Если вы добавили новый файл
в `infra/wiremock/mappings`, он подхватится автоматически.

### 14.8. Docker Compose

- `migrate` должен завершиться успешно до старта API и consumer.
- API и consumer зависят от healthcheck PostgreSQL и RabbitMQ.
- `docker compose down -v` удаляет volume с данными. Если нужна чистая база,
  используйте его.
- При конфликте портов остановите локальные PostgreSQL, RabbitMQ или WireMock.

### 14.9. CI и секреты

- `GITHUB_TOKEN` доступен workflow, но его прав должно хватать на push в
  `gh-pages`.
- SMTP-пароль храните только в Secrets.
- Если email-шаг пропущен, секреты не заданы.
- Если Allure не опубликован, проверьте, что job `allure-report` запускался
  на `main` и что `gh-pages` разрешён в Pages.
- Если ветка `gh-pages` отсутствует при первом запуске, `continue-on-error`
  позволяет checkout не упасть.

### 14.10. Частые ошибки

| Ошибка | Причина | Решение |
|---|---|---|
| `repository not found` | Репозиторий не создан или неверный username | Создать репозиторий, проверить `make github USERNAME=...` |
| `Authentication failed` | Нет входа в GitHub | PyCharm GitHub login или `gh auth login` |
| `playwright` не находит браузер | Не установлен Chromium | `python -m playwright install chromium` |
| DB-тесты пропущены | Нет `DATABASE_URL` | Задать env или `make test-db` |
| MQ-тесты пропущены | Нет `RABBITMQ_URL` | Запустить RabbitMQ и задать env |
| Contract-тесты пропущены | Нет `WIREMOCK_URL` | Запустить WireMock на 8080 |
| `Connection refused` к PostgreSQL | Сервис не запущен или порт занят | `docker compose ps`, `docker compose logs postgres` |
| `alembic check` падает | Модели и миграции разошлись | Создать миграцию и применить |
| Coverage ниже 90 | Новый код без тестов | Добавить тесты |
| UI-тест падает в CI | Другой шрифт, размер или тайминг | Смотреть trace и скриншот в артефактах |

### 14.11. Чек-лист первого запуска

- [ ] Репозиторий склонирован, ветка `develop`.
- [ ] Создан `.venv`, установлены `requirements-dev.txt`.
- [ ] Установлен Chromium для Playwright.
- [ ] `pytest -q` проходит без инфраструктуры.
- [ ] `make test-full` проходит с PostgreSQL, RabbitMQ и WireMock.
- [ ] `ruff check .` и `ruff format --check .` проходят.
- [ ] `alembic upgrade head` и `alembic check` проходят.
- [ ] `docker compose up --build -d` поднимает стек.
- [ ] `make smoke` проходит.
- [ ] `make allure` открывает отчёт.
- [ ] GitHub Actions зелёный на `main` и `develop`.
- [ ] Allure опубликован на GitHub Pages.
- [ ] Настроены SMTP-секреты и приходит email.
- [ ] Ветка `main` защищена обязательными проверками.
- [ ] Скриншот и видео в README открываются.

### 14.12. Что можно улучшить дальше

- E2E-сценарий, который проходит весь путь заказ -> оплата -> уведомление.
- Аутентификация и авторизация в API.
- Contract-тесты через схемы OpenAPI и consumer-driven contract.
- Параллельный запуск pytest-xdist.
- Testcontainers вместо ручного compose.
- Отдельный отчёт в Slack или Telegram.
- Метрики времени прохождения тестов.
- Мутационное тестирование для проверки качества тестов.
- Отдельный репозиторий для сервиса и тестов, как в реальной команде.

## 15. Глоссарий

| Термин | Что значит |
|---|---|
| SUT | Service under test, сервис, который тестируем |
| Fixture | Фикстура pytest, подготовка окружения или данных |
| Marker | Метка теста для выборочного запуска |
| Page Object | Класс, который описывает страницу и её действия |
| Contract test | Проверка соглашения с внешним сервисом |
| Idempotency | Повторная операция не создаёт новый результат |
| CI | Continuous Integration, автоматическая проверка изменений |
| CD | Continuous Delivery/Deployment, автоматическая доставка |
| Service container | Контейнер-сервис, который GitHub Actions поднимает рядом с job |
| Matrix | Набор параллельных job с разными параметрами |
| Artifact | Файл или архив, который CI сохраняет после job |
| Secret | Зашифрованная переменная GitHub Actions |
| Allure | Инструмент отчётов с шагами, вложениями и историей |
| WireMock | HTTP-мок с административным API и сценариями |
| Alembic | Инструмент миграций SQLAlchemy |
| Coverage | Доля кода, покрытая тестами |
| Smoke test | Короткая проверка критического пути |

---

Если читать документ впервые, начните с разделов 1, 3, 4 и 7. Затем запустите
`pytest -q` и `make test-full`. После этого разберите раздел 8 и откройте
`.github/workflows/ci.yml` вместе с разделом 10. Email-отчёт и защита ветки
описаны в разделах 11 и 12.
