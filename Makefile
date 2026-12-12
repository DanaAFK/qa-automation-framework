PYTHON ?= .venv/bin/python
PIP ?= .venv/bin/pip
PYTEST_ARGS ?=
USERNAME ?=
REPOSITORY ?= qa-automation-framework

.PHONY: install test test-db test-all test-full lint format cov ci migrate allure smoke screenshot demo up down clean github configure-github

install:
	python3.12 -m venv .venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-dev.txt

test:
	$(PYTHON) -m pytest $(PYTEST_ARGS)

test-db:
	$(PYTHON) scripts/test_with_local_pg.py $(PYTEST_ARGS)

test-all:
	RABBITMQ_URL=amqp://guest:guest@localhost:5672/ \
		$(PYTHON) scripts/test_with_local_pg.py $(PYTEST_ARGS)

test-full:
	RABBITMQ_URL=amqp://guest:guest@localhost:5672/ \
	WIREMOCK_URL=http://localhost:8080 \
		$(PYTHON) scripts/test_with_local_pg.py $(PYTEST_ARGS)

smoke:
	docker compose up --build -d
	$(PYTHON) scripts/smoke.py
	docker compose down -v

screenshot:
	$(PYTHON) scripts/capture_ui.py

demo:
	$(PYTHON) scripts/record_ui_demo.py

lint:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .

format:
	.venv/bin/ruff check --fix .
	.venv/bin/ruff format .

cov:
	$(PYTHON) -m pytest --cov=app --cov=framework --cov-report=term-missing $(PYTEST_ARGS)

ci: lint test

migrate:
	.venv/bin/alembic upgrade head

github:
	@test -n "$(USERNAME)" || (echo "Usage: make github USERNAME=<github-username>"; exit 1)
	./scripts/bootstrap_github.sh "$(USERNAME)" "$(REPOSITORY)"

configure-github:
	@test -n "$(USERNAME)" || (echo "Usage: make configure-github USERNAME=<github-username>"; exit 1)
	$(PYTHON) scripts/configure_github.py "$(USERNAME)"

allure:
	$(PYTHON) -m pytest --alluredir=allure-results $(PYTEST_ARGS)
	allure serve allure-results

up:
	docker compose up --build -d

down:
	docker compose down -v

clean:
	rm -rf .pytest_cache .ruff_cache allure-results allure-report htmlcov .coverage coverage.xml
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
