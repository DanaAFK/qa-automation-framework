from datetime import UTC, datetime
from threading import Lock

from app.schemas import UserCreate, UserRead


class DuplicateUserError(Exception):
    """Raised when username or email is already registered."""


class UserNotFoundError(Exception):
    """Raised when a requested user does not exist."""


class InMemoryUserRepository:
    """Temporary storage.

    It keeps the first vertical slice runnable without infrastructure.
    Sprint 1 replaces it with a PostgreSQL implementation behind the same
    interface, so tests and API handlers do not need to change.
    """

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


repository = InMemoryUserRepository()
