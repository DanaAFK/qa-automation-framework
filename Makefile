PYTHON ?= .venv/bin/python
PIP ?= .venv/bin/pip
PYTEST_ARGS ?=
USERNAME ?=
REPOSITORY ?= qa-automation-framework

.PHONY: install test lint format cov ci allure up down clean github

install:
	python3.12 -m venv .venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-dev.txt

test:
	$(PYTHON) -m pytest $(PYTEST_ARGS)

lint:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .

format:
	.venv/bin/ruff check --fix .
	.venv/bin/ruff format .

cov:
	$(PYTHON) -m pytest --cov=app --cov=framework --cov-report=term-missing $(PYTEST_ARGS)

ci: lint test

github:
	@test -n "$(USERNAME)" || (echo "Usage: make github USERNAME=<github-username>"; exit 1)
	./scripts/bootstrap_github.sh "$(USERNAME)" "$(REPOSITORY)"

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
