from fastapi import FastAPI

from app.api import health, users
from app.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Service under test for the QA automation portfolio project.",
    )
    application.include_router(health.router)
    application.include_router(users.router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
