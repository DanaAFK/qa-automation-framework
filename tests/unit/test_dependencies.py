from types import SimpleNamespace

from app.dependencies import get_user_repository
from app.repository import SqlAlchemyUserRepository, repository


def _request(session_factory):
    return SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(session_factory=session_factory))
    )


def test_dependency_uses_in_memory_without_database() -> None:
    assert get_user_repository(_request(None)) is repository


def test_dependency_uses_database_when_configured() -> None:
    session_factory = object()

    user_repository = get_user_repository(_request(session_factory))

    assert isinstance(user_repository, SqlAlchemyUserRepository)
