from typing import Annotated

from fastapi import Depends, Request

from app.repository import SqlAlchemyUserRepository, UserRepository, repository


def get_user_repository(request: Request) -> UserRepository:
    """Return the database repository when configured, otherwise in-memory."""
    session_factory = getattr(request.app.state, "session_factory", None)
    if session_factory is None:
        return repository
    return SqlAlchemyUserRepository(session_factory)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
