# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] - 2026-12-12

### Added

- Portfolio release with six completed sprints.
- 90 tests across API, database, RabbitMQ, WireMock contracts and Playwright UI.
- 96% coverage of `app` and `framework`.
- Docker Compose stack: migrate, API, notifications consumer, PostgreSQL,
  RabbitMQ and WireMock.
- Full Compose stack validated locally: migrations, API health, WireMock
  success/declined payments and consumer notifications.
- CI matrix for Python 3.11 and 3.12 with a 90% coverage gate.
- Docker smoke job that boots the full stack and runs an end-to-end scenario.
- Allure report with history, Playwright traces and screenshots on failure.
- README link checker, CHANGELOG, UI screenshot, short demo video and interview stories.

### Fixed

- `make configure-github` now replaces both placeholder variants and rejects
  placeholder or malformed usernames.
- `make github` validates the username, checks that the repository exists and
  prints authentication guidance instead of a raw `git push` error.
- Optional GitHub Actions email report job: skipped without SMTP secrets,
  otherwise sends test, smoke and Allure links after the pipeline.
- Added `docs/LEARNING_GUIDE.md`: a Russian step-by-step guide to the project,
  tests, debugging, CI/CD, email reports and git workflow.

## [0.6.0] - 2026-12-12

### Added

- CI matrix for Python 3.11 and 3.12.
- Coverage gate at 90%.
- Docker Compose smoke job and `scripts/smoke.py`.
- Allure history and trend preservation.
- README relative-link checker.
- Docker layer caching through GitHub Actions cache.

## [0.5.0] - 2026-12-12

### Added

- Server-rendered orders page with create and pay forms.
- Playwright Page Object `pages/orders_page.py`.
- Four browser tests with auto-wait and `expect`.
- In-process UI tests for fast feedback.
- Playwright traces and screenshots on failure.
- Async helper that survives sync Playwright's event loop.

## [0.4.0] - 2026-12-12

### Added

- Payment client backed by WireMock with success, declined, 503 and timeout scenarios.
- `POST /api/v1/orders/{id}/pay`.
- `payment_status` and `transaction_id` persisted on orders.
- Contract tests verifying headers, request body and provider failures.

## [0.3.0] - 2026-12-12

### Added

- Orders model, API and migration.
- `order.created` event published to RabbitMQ.
- Notifications consumer with idempotent handling.
- MQ tests for publisher, consumer, duplicate delivery and duplicate orders.

## [0.2.0] - 2026-12-12

### Added

- PostgreSQL storage through SQLAlchemy.
- Alembic migrations and `alembic check`.
- Database tests for persistence, constraints, cascade and deletion.
- Local PostgreSQL fallback through `pgserver` and `make test-db`.

## [0.1.0] - 2026-12-12

### Added

- Clean repository with `main`, `develop` and feature branches.
- FastAPI service with health and users endpoints.
- pytest fixtures, Faker data factory, Allure annotations and markers.
- ruff, coverage and CI with lint, tests and Allure publishing.
- Docker Compose for API, PostgreSQL, RabbitMQ and WireMock.
- Analysis, roadmap, git workflow and PyCharm guides.
