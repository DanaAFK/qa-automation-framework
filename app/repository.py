from datetime import UTC, datetime
from threading import Lock
from typing import Protocol

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.models import OrderModel, UserModel
from app.schemas import OrderCreate, OrderRead, UserCreate, UserRead


class DuplicateUserError(Exception):
    """Raised when username or email is already registered."""


class UserNotFoundError(Exception):
    """Raised when a requested user does not exist."""


class OrderNotFoundError(Exception):
    """Raised when a requested order does not exist."""


class UserRepository(Protocol):
    def list(self) -> list[UserRead]: ...

    def get(self, user_id: int) -> UserRead | None: ...

    def create(self, payload: UserCreate) -> UserRead: ...

    def delete(self, user_id: int) -> None: ...


class InMemoryUserRepository:
    """Fast storage for unit tests and local runs without infrastructure."""

    def __init__(self) -> None:
        self._lock = Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._users: dict[int, UserRead] = {}
            self._next_id = 1

    def list(self) -> list[UserRead]:
        with self._lock:
            return list(self._users.values())

    def get(self, user_id: int) -> UserRead | None:
        with self._lock:
            return self._users.get(user_id)

    def create(self, payload: UserCreate) -> UserRead:
        with self._lock:
            if any(
                user.username == payload.username or user.email == payload.email
                for user in self._users.values()
            ):
                raise DuplicateUserError

            user = UserRead(
                id=self._next_id,
                created_at=datetime.now(UTC),
                **payload.model_dump(),
            )
            self._users[user.id] = user
            self._next_id += 1
            return user

    def delete(self, user_id: int) -> None:
        with self._lock:
            if user_id not in self._users:
                raise UserNotFoundError
            del self._users[user_id]


class SqlAlchemyUserRepository:
    """PostgreSQL-backed repository.

    The unique indexes are the final guard against duplicates. The explicit
    select is a fast path, and IntegrityError covers concurrent inserts.
    """

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list(self) -> list[UserRead]:
        with self._session_factory() as session:
            rows = session.scalars(select(UserModel).order_by(UserModel.id)).all()
            return [UserRead.model_validate(row) for row in rows]

    def get(self, user_id: int) -> UserRead | None:
        with self._session_factory() as session:
            row = session.get(UserModel, user_id)
            return UserRead.model_validate(row) if row is not None else None

    def create(self, payload: UserCreate) -> UserRead:
        with self._session_factory() as session:
            duplicate = session.scalar(
                select(UserModel).where(
                    or_(
                        UserModel.username == payload.username,
                        UserModel.email == payload.email,
                    )
                )
            )
            if duplicate is not None:
                raise DuplicateUserError

            row = UserModel(name=payload.name, username=payload.username, email=payload.email)
            session.add(row)
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise DuplicateUserError from exc

            session.refresh(row)
            return UserRead.model_validate(row)

    def delete(self, user_id: int) -> None:
        with self._session_factory() as session:
            row = session.get(UserModel, user_id)
            if row is None:
                raise UserNotFoundError
            session.delete(row)
            session.commit()


class OrderRepository(Protocol):
    def list(self) -> list[OrderRead]: ...

    def get(self, order_id: int) -> OrderRead | None: ...

    def create(self, payload: OrderCreate) -> OrderRead: ...

    def mark_payment(
        self,
        order_id: int,
        payment_status: str,
        transaction_id: str | None,
    ) -> OrderRead: ...


class InMemoryOrderRepository:
    def __init__(self) -> None:
        self._lock = Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._orders: dict[int, OrderRead] = {}
            self._next_id = 1

    def list(self) -> list[OrderRead]:
        with self._lock:
            return list(self._orders.values())

    def get(self, order_id: int) -> OrderRead | None:
        with self._lock:
            return self._orders.get(order_id)

    def create(self, payload: OrderCreate) -> OrderRead:
        with self._lock:
            order = OrderRead(
                id=self._next_id,
                status="created",
                created_at=datetime.now(UTC),
                **payload.model_dump(),
            )
            self._orders[order.id] = order
            self._next_id += 1
            return order

    def mark_payment(
        self,
        order_id: int,
        payment_status: str,
        transaction_id: str | None,
    ) -> OrderRead:
        with self._lock:
            order = self._orders.get(order_id)
            if order is None:
                raise OrderNotFoundError
            updated = order.model_copy(
                update={
                    "payment_status": payment_status,
                    "transaction_id": transaction_id,
                }
            )
            self._orders[order_id] = updated
            return updated


class SqlAlchemyOrderRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list(self) -> list[OrderRead]:
        with self._session_factory() as session:
            rows = session.scalars(select(OrderModel).order_by(OrderModel.id)).all()
            return [OrderRead.model_validate(row) for row in rows]

    def get(self, order_id: int) -> OrderRead | None:
        with self._session_factory() as session:
            row = session.get(OrderModel, order_id)
            return OrderRead.model_validate(row) if row is not None else None

    def create(self, payload: OrderCreate) -> OrderRead:
        with self._session_factory() as session:
            row = OrderModel(
                user_id=payload.user_id,
                amount=payload.amount,
                currency=payload.currency,
                status="created",
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return OrderRead.model_validate(row)

    def mark_payment(
        self,
        order_id: int,
        payment_status: str,
        transaction_id: str | None,
    ) -> OrderRead:
        with self._session_factory() as session:
            row = session.get(OrderModel, order_id)
            if row is None:
                raise OrderNotFoundError
            row.payment_status = payment_status
            row.transaction_id = transaction_id
            session.commit()
            session.refresh(row)
            return OrderRead.model_validate(row)


repository = InMemoryUserRepository()
order_repository = InMemoryOrderRepository()
