# QA Automation Framework: Pytest + Playwright + FastAPI + PostgreSQL + RabbitMQ

[![CI](https://github.com/DanaAFK/qa-automation-framework/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/DanaAFK/qa-automation-framework/actions/workflows/ci.yml)
[![Allure report](https://img.shields.io/badge/Allure-live%20report-orange)](https://DanaAFK.github.io/qa-automation-framework/)
[![Python](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

> All six planned sprints are complete. The first GitHub Actions run will
> validate the remote pipeline and publish the Allure report.
> See the [roadmap](docs/ROADMAP.md).

A portfolio QA automation project built around a small but realistic service under test.
It is not a collection of tests against public demo sites. It runs its own FastAPI service
with PostgreSQL, RabbitMQ and a mocked payment provider, then verifies it at several layers.

The goal is to demonstrate the skills an SDET uses in a real product team:
framing test strategy, building maintainable fixtures, verifying data and events,
isolating external dependencies, running everything in Docker, and publishing evidence in CI.

## Screenshot

![Orders UI](docs/assets/orders-ui.png)

[Watch the short UI demo](docs/assets/orders-ui-demo.webm)

## What this project demonstrates

- Layered test architecture: API, contract, database, message broker and UI
- A service under test that is versioned together with its tests
- Deterministic test data through Faker factories and unique identifiers
- External payment provider isolation through WireMock, including failure injection
- Database assertions through SQLAlchemy, not only HTTP responses
- Asynchronous event assertions through RabbitMQ
- Playwright UI tests with Page Object Model
- Allure reports with steps, attachments and a public GitHub Pages link
- GitHub Actions pipeline: lint, tests, coverage artifacts, report deployment
- Optional email report with test, smoke and Allure links
- Docker Compose for a reproducible local environment
- Engineering hygiene: pinned dependencies, ruff, pytest markers, PR template

## Architecture

```mermaid
flowchart LR
    subgraph Test["Test framework"]
        UI["Playwright UI tests"]
        API["API and contract tests"]
        DB["Database checks"]
        MQ["Event checks"]
        PY["pytest + Allure"]
    end

    subgraph SUT["Service under test"]
        FA["FastAPI application"]
        PG[("PostgreSQL")]
        RMQ[("RabbitMQ")]
    end

    WM["WireMock payment provider"]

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
    CI --> Pages["GitHub Pages: Allure report"]
```

## Test layers

| Layer | What it verifies | Tool | Status |
|---|---|---|---|
| API | Status codes, payloads, validation, business rules | pytest + httpx | Done (in-memory + PostgreSQL) |
| Contract | Payment provider request and response contract | WireMock | Done |
| Database | Persisted state, constraints, transactions | SQLAlchemy + PostgreSQL | Done |
| Messaging | Published events and consumer side effects | RabbitMQ | Done |
| UI | Critical user journey in a browser | Playwright | Done |
| E2E | Order lifecycle across API, DB, broker and UI | Composed fixtures | Planned |

## Order lifecycle

```text
POST /api/v1/orders
        |
        +--> orders row in PostgreSQL
        |
        +--> order.created event on the orders exchange
        |
        +--> notifications consumer
        |
        +--> notifications row (idempotent by event_id)

POST /api/v1/orders/{id}/pay
        |
        +--> WireMock payment provider (success, declined, 503, timeout)
        |
        +--> orders.payment_status and transaction_id
```

The API validates that the user exists, stores the order and publishes
`order.created`. The consumer handles the event at least once and uses unique
indexes to make repeated delivery safe.

## Tech stack

| Area | Technology | Why it is here |
|---|---|---|
| Language | Python 3.12 | Common language for QA automation and backend services |
| Test runner | pytest | Fixtures, parametrization, markers, rich ecosystem |
| API client | httpx | One client for both in-process and real HTTP tests |
| Service under test | FastAPI | Fast, typed, produces OpenAPI for contract checks |
| Database | PostgreSQL | Real SQL behaviour, constraints and transactions |
| Broker | RabbitMQ | Real asynchronous events instead of sleep-based checks |
| External stub | WireMock | Deterministic payment responses and failure scenarios |
| Test data | Faker | Realistic data plus unique values for parallel runs |
| UI | Playwright | Reliable auto-waiting and trace artifacts |
| Reporting | Allure | Steps, attachments, history and a public report |
| CI/CD | GitHub Actions | Lint, tests, artifacts and Pages deployment |
| Containers | Docker Compose | Reproducible local and CI infrastructure |
| Quality | ruff, pytest-cov | Fast linting, formatting and coverage signal |

## Quick start

### Requirements

- Python 3.12
- Docker Desktop or Colima (for PostgreSQL, RabbitMQ, WireMock and the API)
- Git

### Local virtual environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

### Run the tests

```bash
pytest
```

Tests use in-memory storage by default. This keeps the fast feedback loop independent
from infrastructure.

To run the same suite against PostgreSQL, use the local `pgserver` fallback:

```bash
pip install pgserver
make test-db
```

`make test-db` creates a clean `qa_test` database, applies Alembic migrations and
runs the full suite, including database checks. CI uses the official PostgreSQL
service container instead.

To include the RabbitMQ integration tests locally:

```bash
brew install rabbitmq
rabbitmq-server -detached
make test-all
```

`make test-all` uses `guest` / `guest` on `localhost:5672` and also starts the
local PostgreSQL fallback.

To include the WireMock contract tests, start WireMock and use `test-full`:

```bash
java -jar wiremock-standalone-3.9.1.jar \
  --port 8080 --root-dir infra/wiremock
make test-full
```

`test-full` runs the suite against PostgreSQL, RabbitMQ and WireMock at the same
time. WireMock scenarios are also loaded by tests through the Admin API, so the
CI service does not depend on a mounted directory.

To run the browser tests:

```bash
python -m playwright install chromium
pytest -m ui
```

Playwright starts a local Uvicorn server with in-memory storage, so UI tests do
not need PostgreSQL, RabbitMQ or WireMock. The tests use the Page Object in
`pages/orders_page.py` and `data-testid` locators.

Useful selections:

```bash
pytest -m smoke
pytest -m api
pytest --cov=app --cov=framework --cov-report=term-missing
```

### Run the full stack

```bash
cp .env.example .env
docker compose up --build -d
curl http://localhost:8000/health
```

The `migrate` service applies Alembic migrations once, then the API and the
notifications consumer start.

Run the full containerised smoke flow:

```bash
make smoke
```

If you use Colima instead of Docker Desktop:

```bash
brew install colima
colima start
```

Services:

- API: http://localhost:8000/docs
- UI: http://localhost:8000/ui
- Consumer: notifications worker, no public port
- WireMock: http://localhost:8080/__admin
- RabbitMQ management: http://localhost:15672 (qa / qa)
- PostgreSQL: localhost:5432 (qa / qa)

### Allure report locally

```bash
brew install allure
make allure
```

## CI pipeline

```text
push / pull request
        |
        +--> lint: ruff + shellcheck + hadolint + README links
        |
        +--> test matrix 3.11 / 3.12:
        |    pytest + coverage gate 90% + allure-results
        |
        |    PostgreSQL 16 + RabbitMQ 3.13 + WireMock 3.9 services
        |    Playwright Chromium
        |    alembic upgrade head + check
        |
        +--> containers: docker compose config + docker build (GHA cache)
        |
        +--> smoke: docker compose up + scripts/smoke.py
        |
        +--> publish: Allure report with history to gh-pages (main only)
        |
        +--> notify: optional email report (SMTP secrets)
```

The report is published to:

```text
https://DanaAFK.github.io/qa-automation-framework/
```

## Project structure

```text
qa-automation-framework/
├── app/                  # FastAPI service under test
│   ├── api/              # HTTP routes
│   ├── config.py         # environment settings
│   ├── consumer.py       # order.created consumer
│   ├── db.py             # SQLAlchemy engine and session factory
│   ├── dependencies.py   # repository and publisher dependencies
│   ├── events.py         # order.created event model
│   ├── messaging.py      # in-memory and RabbitMQ publishers
│   ├── models.py         # users, orders and notifications ORM models
│   ├── payments.py       # WireMock and in-memory payment clients
│   ├── repository.py     # in-memory and PostgreSQL repositories
│   ├── schemas.py        # request and response models
│   ├── templates/        # Jinja templates for the orders page
│   └── ui.py             # server-rendered orders page
├── framework/            # reusable test helpers
│   ├── api_client.py
│   └── data_factory.py
├── pages/
│   └── orders_page.py    # Playwright Page Object
├── tests/
│   ├── api/              # API and validation tests
│   ├── contract/         # WireMock payment contract tests
│   ├── db/               # database checks
│   ├── mq/               # publisher and consumer checks
│   ├── ui/               # Playwright and in-process UI tests
│   └── conftest.py
├── alembic.ini
├── migrations/           # database schema migrations
├── infra/
│   └── wiremock/         # payment provider stubs
├── scripts/
│   ├── bootstrap_github.sh
│   ├── capture_ui.py
│   ├── check_docs_links.py
│   ├── configure_github.py
│   ├── smoke.py
│   └── test_with_local_pg.py
├── docs/                 # analysis, roadmap, git and PyCharm guides
├── CHANGELOG.md
├── .github/workflows/    # CI pipeline
├── docker-compose.yml
├── Dockerfile
├── Makefile
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Testing principles

- A test owns its data and cleans up after itself.
- Tests never depend on execution order.
- External services are stubbed, not hoped to be available.
- Asynchronous behaviour is polled with a timeout, never with `sleep`.
- Assertions check business meaning, not only status codes.
- A failing test must explain what broke without reading the source.
- Flaky tests are bugs in the test or the environment, not something to retry silently.

## Trade-offs and limitations

- WireMock is a test double, not a real payment provider. It proves contract
  handling and failure behaviour, not PCI compliance.
- The notifications consumer is a single process. A production system would
  benefit from an outbox table and a dedicated idempotency store.
- The UI is intentionally minimal. It exists to exercise browser automation,
  not to be a full product frontend.
- The in-memory repositories are a fast local fallback, not a production mode.
- The RabbitMQ publisher opens a connection per publish. This is simple and
  reliable for a lab, but a long-lived connection would be better under load.

## What I learned

- A green test can still assert the wrong behaviour. Read the requirement,
  not only the status code.
- Database constraints are part of the test oracle, not just an implementation detail.
- Async tests need a timeout and a business-level assertion, never `sleep`.
- Test infrastructure has its own failure modes. The Playwright and asyncio
  event loop conflict was a real debugging exercise.
- CI is part of the product. Services, migrations, artifacts and report history
  must be designed, not bolted on.

## Roadmap

| Sprint | Scope | Status |
|---|---|---|
| 0 | Foundation, FastAPI skeleton, pytest, CI, Allure pipeline | Done |
| 1 | PostgreSQL, migrations, DB assertions | Done |
| 2 | RabbitMQ events and consumer verification | Done |
| 3 | WireMock payment contract and failure injection | Done |
| 4 | Playwright UI and Page Object Model | Done |
| 5 | Dockerised test run, CI hardening, coverage gate | Done |
| 6 | Portfolio polish, README, badges, release | Done |

Detailed tasks and acceptance criteria: [docs/ROADMAP.md](docs/ROADMAP.md).

## Documentation

- [Upstream analysis and project rationale](docs/ANALYSIS.md)
- [Roadmap and sprint plan](docs/ROADMAP.md)
- [Git and pull request workflow](docs/GIT_WORKFLOW.md)
- [PyCharm setup](docs/PYCHARM_SETUP.md)
- [Changelog](CHANGELOG.md)
- [Interview stories](docs/INTERVIEW_STORIES.md)
- [Portfolio snippets for GitHub, LinkedIn and CV](docs/PORTFOLIO_SNIPPETS.md)
- [Learning guide: project structure, tests, debugging and CI/CD](docs/LEARNING_GUIDE.md)

## Attribution

The initial idea and the first learning baseline came from
[Pragya-19/QA-Automation-Framework-Pytest-Playwright-API-UI-CI](https://github.com/Pragya-19/QA-Automation-Framework-Pytest-Playwright-API-UI-CI).
This repository is a full rewrite with a different scope: an owned service under test,
real infrastructure, database and event verification, external service mocking,
and a stricter CI and reporting setup.

## Author

**Dana** - QA Automation Engineer

- GitHub: [DanaAFK](https://github.com/DanaAFK)
- LinkedIn: add your profile link

## License

[MIT](LICENSE)
