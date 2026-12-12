from types import SimpleNamespace

from app.dependencies import get_event_publisher, get_order_repository, get_user_repository
from app.messaging import in_memory_publisher
from app.repository import (
    SqlAlchemyOrderRepository,
    SqlAlchemyUserRepository,
    order_repository,
    repository,
)


def _request(**state):
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(**state)))


def test_dependency_uses_in_memory_without_database() -> None:
    assert get_user_repository(_request(session_factory=None)) is repository


def test_dependency_uses_database_when_configured() -> None:
    session_factory = object()

    user_repository = get_user_repository(_request(session_factory=session_factory))

    assert isinstance(user_repository, SqlAlchemyUserRepository)


def test_order_dependency_uses_in_memory_without_database() -> None:
    assert get_order_repository(_request(session_factory=None)) is order_repository


def test_order_dependency_uses_database_when_configured() -> None:
    order_repo = get_order_repository(_request(session_factory=object()))

    assert isinstance(order_repo, SqlAlchemyOrderRepository)


def test_event_publisher_defaults_to_in_memory() -> None:
    assert get_event_publisher(_request()) is in_memory_publisher


def test_event_publisher_uses_app_state() -> None:
    publisher = object()

    assert get_event_publisher(_request(event_publisher=publisher)) is publisher
