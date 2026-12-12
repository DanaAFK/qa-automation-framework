import pytest

from app.repository import DuplicateUserError, InMemoryUserRepository, UserNotFoundError
from app.schemas import UserCreate
from framework.data_factory import user_payload

pytestmark = pytest.mark.unit


@pytest.fixture
def repository() -> InMemoryUserRepository:
    return InMemoryUserRepository()


def test_create_and_read(repository: InMemoryUserRepository) -> None:
    payload = UserCreate(**user_payload())

    user = repository.create(payload)

    assert repository.get(user.id) == user
    assert repository.list() == [user]


def test_duplicate_username(repository: InMemoryUserRepository) -> None:
    payload = UserCreate(**user_payload())
    repository.create(payload)

    with pytest.raises(DuplicateUserError):
        repository.create(UserCreate(**user_payload(username=payload.username)))


def test_duplicate_email(repository: InMemoryUserRepository) -> None:
    payload = UserCreate(**user_payload())
    repository.create(payload)

    with pytest.raises(DuplicateUserError):
        repository.create(UserCreate(**user_payload(email=payload.email)))


def test_delete(repository: InMemoryUserRepository) -> None:
    user = repository.create(UserCreate(**user_payload()))

    repository.delete(user.id)

    assert repository.get(user.id) is None


def test_delete_unknown_user(repository: InMemoryUserRepository) -> None:
    with pytest.raises(UserNotFoundError):
        repository.delete(999_999)


def test_reset_clears_storage(repository: InMemoryUserRepository) -> None:
    repository.create(UserCreate(**user_payload()))

    repository.reset()

    assert repository.list() == []
