from typing import Annotated

from fastapi import Depends, Request

from app.messaging import EventPublisher, in_memory_publisher
from app.payments import PaymentClient, in_memory_payment_client
from app.repository import (
    OrderRepository,
    SqlAlchemyOrderRepository,
    SqlAlchemyUserRepository,
    UserRepository,
    order_repository,
    repository,
)


def get_user_repository(request: Request) -> UserRepository:
    """Return the database repository when configured, otherwise in-memory."""
    session_factory = getattr(request.app.state, "session_factory", None)
    if session_factory is None:
        return repository
    return SqlAlchemyUserRepository(session_factory)


def get_order_repository(request: Request) -> OrderRepository:
    session_factory = getattr(request.app.state, "session_factory", None)
    if session_factory is None:
        return order_repository
    return SqlAlchemyOrderRepository(session_factory)


def get_event_publisher(request: Request) -> EventPublisher:
    return getattr(request.app.state, "event_publisher", in_memory_publisher)


def get_payment_client(request: Request) -> PaymentClient:
    return getattr(request.app.state, "payment_client", in_memory_payment_client)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
OrderRepositoryDep = Annotated[OrderRepository, Depends(get_order_repository)]
EventPublisherDep = Annotated[EventPublisher, Depends(get_event_publisher)]
PaymentClientDep = Annotated[PaymentClient, Depends(get_payment_client)]
