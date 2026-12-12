from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, overridable through environment variables or `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "QA Automation Lab API"
    environment: str = "local"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://qa:qa@localhost:5432/qa"
    rabbitmq_url: str = "amqp://qa:qa@localhost:5672/"
    wiremock_url: str = "http://localhost:8080"


@lru_cache
def get_settings() -> Settings:
    return Settings()
