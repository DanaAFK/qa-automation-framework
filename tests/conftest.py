import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repository import repository


@pytest.fixture(autouse=True)
def clean_repository() -> None:
    """Keep tests independent: every test starts and finishes with empty storage."""

    repository.reset()
    yield
    repository.reset()


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
