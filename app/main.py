from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health, orders, users
from app.config import get_settings
from app.db import build_engine, build_session_factory
from app.messaging import RabbitMQEventPublisher, in_memory_publisher
from app.payments import HttpPaymentClient, in_memory_payment_client
from app.ui import router as ui_router


@asynccontextmanager
async def lifespan(application: FastAPI):
    settings = get_settings()
    engine = None
    session_factory = None

    if settings.database_url:
        engine = build_engine(settings.database_url)
        session_factory = build_session_factory(engine)

    application.state.engine = engine
    application.state.session_factory = session_factory
    application.state.event_publisher = (
        RabbitMQEventPublisher(settings.rabbitmq_url)
        if settings.rabbitmq_url
        else in_memory_publisher
    )
    application.state.payment_client = (
        HttpPaymentClient(settings.wiremock_url, timeout=0.5)
        if settings.wiremock_url
        else in_memory_payment_client
    )
    yield

    if engine is not None:
        engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="Service under test for the QA automation portfolio project.",
        lifespan=lifespan,
    )
    application.include_router(health.router)
    application.include_router(users.router, prefix=settings.api_v1_prefix)
    application.include_router(orders.router, prefix=settings.api_v1_prefix)
    application.include_router(ui_router)
    return application


app = create_app()
