import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import sessionmaker

from app.messaging import in_memory_publisher
from app.models import NotificationModel, OrderModel, UserModel
from app.repository import order_repository, repository
from framework.api_client import OrdersApi, UsersApi

# Tests run against in-memory storage unless a real database is provided.
# CI and `make test-db` set TEST_DATABASE_URL.
os.environ.setdefault("DATABASE_URL", os.environ.get("TEST_DATABASE_URL", ""))
os.environ.setdefault("RABBITMQ_URL", os.environ.get("TEST_RABBITMQ_URL", ""))

from app.main import app  # noqa: E402


def _clear_database(session_factory: sessionmaker) -> None:
    with session_factory() as session:
        session.execute(delete(NotificationModel))
        session.execute(delete(OrderModel))
        session.execute(delete(UserModel))
        session.commit()


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_state(client: TestClient) -> None:
    """Every test starts and finishes with empty storage, memory or database."""
    session_factory = getattr(client.app.state, "session_factory", None)
    if session_factory is None:
        repository.reset()
        order_repository.reset()
        in_memory_publisher.reset()
    else:
        _clear_database(session_factory)

    yield

    if session_factory is None:
        repository.reset()
        order_repository.reset()
        in_memory_publisher.reset()
    else:
        _clear_database(session_factory)


@pytest.fixture
def users_api(client: TestClient) -> UsersApi:
    return UsersApi(client)


@pytest.fixture
def orders_api(client: TestClient) -> OrdersApi:
    return OrdersApi(client)
