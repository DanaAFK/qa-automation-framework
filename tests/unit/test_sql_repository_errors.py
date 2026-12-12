import pytest
from sqlalchemy.exc import IntegrityError

from app.repository import (
    DuplicateUserError,
    OrderNotFoundError,
    SqlAlchemyOrderRepository,
    SqlAlchemyUserRepository,
)
from app.schemas import UserCreate
from framework.data_factory import user_payload

pytestmark = pytest.mark.unit


class FakeSession:
    def __init__(self, commit_error: Exception | None = None, row: object | None = None) -> None:
        self.commit_error = commit_error
        self.row = row
        self.rolled_back = False

    def __enter__(self) -> "FakeSession":
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def scalar(self, *args: object, **kwargs: object) -> None:
        return None

    def add(self, row: object) -> None:
        pass

    def commit(self) -> None:
        if self.commit_error is not None:
            raise self.commit_error

    def rollback(self) -> None:
        self.rolled_back = True

    def refresh(self, row: object) -> None:
        pass

    def get(self, model: object, identifier: int) -> object | None:
        return self.row


class FakeSessionFactory:
    def __init__(self, session: FakeSession) -> None:
        self.session = session

    def __call__(self) -> FakeSession:
        return self.session


def test_user_repository_maps_integrity_error() -> None:
    session = FakeSession(commit_error=IntegrityError("INSERT", {}, Exception("duplicate")))
    repository = SqlAlchemyUserRepository(FakeSessionFactory(session))

    with pytest.raises(DuplicateUserError):
        repository.create(UserCreate(**user_payload()))

    assert session.rolled_back is True


def test_order_repository_mark_payment_unknown_order() -> None:
    session = FakeSession(row=None)
    repository = SqlAlchemyOrderRepository(FakeSessionFactory(session))

    with pytest.raises(OrderNotFoundError):
        repository.mark_payment(999_999, "paid", "txn-1")
