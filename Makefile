PYTHON ?= .venv/bin/python
PIP ?= .venv/bin/pip
PYTEST_ARGS ?=

.PHONY: install test lint format cov ci allure up down clean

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
