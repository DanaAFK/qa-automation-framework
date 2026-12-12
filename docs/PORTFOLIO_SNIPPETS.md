# Portfolio snippets

Готовые формулировки для GitHub, LinkedIn и резюме. Замените ссылки-плейсхолдеры
после первого push.

## GitHub repository description

```text
QA Automation Lab: pytest + Playwright + FastAPI + PostgreSQL + RabbitMQ +
WireMock + Allure. 90 tests, 96% coverage, Docker Compose, CI matrix and
live Allure report.
```

## GitHub topics

```text
qa qa-automation sdet test-automation pytest playwright fastapi postgresql
rabbitmq wiremock allure docker github-actions python api-testing e2e-testing
```

## LinkedIn post, English

```text
I built a full-stack QA automation lab to practise the work an SDET does
beyond writing assertions.

What is inside:
- FastAPI service with users, orders and payments
- PostgreSQL with SQLAlchemy and Alembic migrations
- RabbitMQ event order.created and an idempotent notifications consumer
- WireMock payment provider with success, declined, 503 and timeout scenarios
- Playwright UI tests with Page Object Model
- 90 tests, 96% coverage, Docker Compose, GitHub Actions matrix and Allure

What I focused on:
- tests own their data and never depend on execution order
- asynchronous checks use timeouts, never sleep
- database constraints are part of the test oracle
- external providers are stubbed, not hoped to be available
- failures produce traces, screenshots and request/response evidence

The project also includes a written analysis of why the original learning
repository could not support database or message-broker checks, and what I
changed instead.

Repository: [GitHub repo]
Allure report: [Allure report]

Feedback and code review are welcome.
```

## LinkedIn post, short Russian

```text
Собрала пет-проект уровня SDET: FastAPI + PostgreSQL + RabbitMQ + WireMock +
Playwright + Allure. 90 тестов, покрытие 96%, Docker Compose, CI matrix
и публичный Allure-отчёт.

Внутри не только API-тесты: проверки БД, события в RabbitMQ, идемпотентность
consumer, контракты платежного провайдера, UI через Page Object и Docker smoke.

Ссылки: [GitHub repo] и [Allure report].
```

## CV bullets, English

- Built a layered QA automation framework for an owned FastAPI service using
  pytest, PostgreSQL, RabbitMQ, WireMock and Playwright.
- Designed 90 API, database, messaging, contract and UI tests with 96% coverage
  and a 90% coverage gate in CI.
- Verified asynchronous `order.created` events without sleep, including
  duplicate delivery and duplicate order handling.
- Isolated a payment provider with WireMock and covered success, decline,
  503 and timeout scenarios.
- Containerised the full stack with Docker Compose and added a CI smoke job
  that boots migrations, API, consumer and all dependencies.
- Published Allure results with history to GitHub Pages and kept Playwright
  traces and screenshots on failure.
- Documented the test strategy, trade-offs and three interview-ready debugging
  stories.

## 30-second pitch

```text
This is a QA automation lab, not a collection of tests against a demo API.
I own the service under test, so I can verify PostgreSQL state, RabbitMQ
events, payment-provider contracts and the UI. The suite has 90 tests and
96% coverage. Everything runs in Docker Compose and in a GitHub Actions
matrix, and the Allure report is published to GitHub Pages.
```

## Two-minute demo script

1. Open the README and show the architecture diagram.
2. Explain the test pyramid: many API tests, a middle layer of DB, MQ and
   contract checks, few UI tests.
3. Open `/ui`, create an order, pay it with `success`, then show a declined
   payment.
4. Open the Allure report and show steps, request/response attachments and
   the failure artifacts.
5. Show the CI pipeline: lint, Python 3.11/3.12 matrix, Docker smoke and
   Allure history.
6. Close with trade-offs: WireMock is not a real PSP, the consumer is a single
   process, and the UI is intentionally minimal.

## GitHub checklist after push

- [ ] Set the repository description and topics from this file.
- [ ] Upload `docs/assets/orders-ui.png` as the social preview.
- [ ] Enable Actions with read/write permissions.
- [ ] Enable Pages from the `gh-pages` branch.
- [ ] Protect `main` with `Lint`, both `Tests` matrix jobs, `Validate containers`
  and `Docker smoke`.
- [ ] Pin the repository on the GitHub profile.
- [ ] Add the repository and Allure report to the LinkedIn Featured section.
