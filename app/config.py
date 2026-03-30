"""Application configuration using Pydantic Settings."""

import os
from typing import Any

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Base application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    DEBUG: bool = False
    TESTING: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database (async: postgresql+asyncpg://)
    DATABASE_URL: str = ""
    SQLALCHEMY_ECHO: bool = False
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_MAX_CONNECTIONS: int = 50

    # Repository Implementation
    REPOSITORY_IMPLEMENTATION: str = "postgresql"

    # Email (SendGrid)
    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "noreply@example.com"
    SENDGRID_FROM_NAME: str = "FastAPI Boilerplate"

    # SMS (Twilio)
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""

    # CORS (stored as comma-separated string to avoid pydantic-settings JSON parsing)
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8080"

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """
        Validate DATABASE_URL uses the asyncpg async driver.

        Empty string is allowed (init_db() will raise at startup if the URL is
        missing when a database operation is attempted). Any non-empty value must
        use the postgresql+asyncpg:// scheme required by async SQLAlchemy.
        """
        if not v:
            return v

        if v.startswith("postgresql+asyncpg://"):
            return v

        # Produce specific, actionable messages for the most common mistakes.
        if v.startswith(("postgresql://", "postgres://")):
            scheme = v.split("://")[0]
            raise ValueError(
                f"DATABASE_URL uses scheme '{scheme}://' which is the sync driver. "
                "Replace it with 'postgresql+asyncpg://' for async SQLAlchemy."
            )

        if v.startswith("postgresql+"):
            driver = v.split("://")[0]  # e.g. "postgresql+psycopg2"
            raise ValueError(
                f"DATABASE_URL uses '{driver}' but this application requires "
                "the asyncpg driver. Use 'postgresql+asyncpg://'."
            )

        raise ValueError(
            "DATABASE_URL must start with 'postgresql+asyncpg://'. "
            f"Got unsupported scheme: '{v.split('://')[0]}://'"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a list."""
        if not self.CORS_ORIGINS:
            return []
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_BACKENDS: str = "console"
    LOG_FILE_PATH: str = "logs/app.log"
    LOG_ENABLE_ASYNC: bool = True

    # Security (stored as comma-separated string to avoid pydantic-settings JSON parsing)
    ALLOWED_HOSTS: str = "localhost,127.0.0.1"

    @property
    def allowed_hosts_list(self) -> list[str]:
        """Return allowed hosts as a list."""
        if not self.ALLOWED_HOSTS:
            return []
        return [host.strip() for host in self.ALLOWED_HOSTS.split(",")]

    # OpenAPI / Swagger docs (disable in production)
    DOCS_URL: str | None = "/docs"
    REDOC_URL: str | None = "/redoc"
    OPENAPI_URL: str | None = "/openapi.json"

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100 per hour"

    # Monitoring
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090

    @property
    def sync_database_url(self) -> str:
        """
        Return synchronous database URL for Alembic migrations.

        Replaces asyncpg with psycopg2.
        """
        return self.DATABASE_URL.replace("+asyncpg", "")


class DevelopmentSettings(Settings):
    """Development environment configuration."""

    DEBUG: bool = True
    SQLALCHEMY_ECHO: bool = True
    LOG_LEVEL: str = "DEBUG"
    LOG_FORMAT: str = "console"
    LOG_BACKENDS: str = "console"


class ProductionSettings(Settings):
    """Production environment configuration."""

    DEBUG: bool = False
    TESTING: bool = False
    SQLALCHEMY_ECHO: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_BACKENDS: str = "console"
    DOCS_URL: str | None = None
    REDOC_URL: str | None = None
    OPENAPI_URL: str | None = None

    @model_validator(mode="after")
    def validate_secret_key(self) -> "ProductionSettings":
        """Reject the insecure default SECRET_KEY in production."""
        if self.SECRET_KEY == "dev-secret-key-change-in-production":
            raise ValueError(
                "SECRET_KEY must be overridden in production. "
                "Set a strong, random value in environment variables or Secret Manager."
            )
        return self


class TestingSettings(Settings):
    """Testing environment configuration."""

    TESTING: bool = True
    DATABASE_URL: str = "postgresql+asyncpg://postgres:admin@localhost:5432/boilerplate_test"
    SQLALCHEMY_ECHO: bool = False


config_by_name: dict[str, type[Settings]] = {
    "development": DevelopmentSettings,
    "production": ProductionSettings,
    "testing": TestingSettings,
}


def get_settings() -> Settings:
    """
    Get configuration based on ENV environment variable.

    Returns:
        Settings object for the current environment.
    """
    env = os.getenv("ENV", "development")
    settings_class = config_by_name.get(env, DevelopmentSettings)
    return settings_class()
