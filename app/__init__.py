"""FastAPI application factory."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.system import APP_VERSION
from app.config import get_settings
from app.extensions import init_db, verify_db_connection
from app.utils.logger import get_logger, teardown_logging
from app.utils.logging_config import init_logging_from_config


def create_app(config_name: str | None = None) -> FastAPI:
    """
    Create and configure FastAPI application.

    Args:
        config_name: Configuration name (development, production, testing).
                    If None, uses ENV environment variable.

    Returns:
        Configured FastAPI application instance.
    """
    # Load configuration
    if config_name:
        from app.config import config_by_name

        settings = config_by_name[config_name]()
    else:
        settings = get_settings()

    # Initialize logging system (MUST be done first)
    init_logging_from_config(settings)

    logger = get_logger(__name__)

    logger.info(
        "application_starting",
        env=config_name or "default",
        debug=settings.DEBUG,
        log_level=settings.LOG_LEVEL,
        log_format=settings.LOG_FORMAT,
        log_backends=settings.LOG_BACKENDS,
    )

    # Initialize database engine and capture a reference for the lifespan closure.
    # init_db() sets the module-level `engine` global; we capture it immediately
    # so the lifespan shutdown doesn't need to re-import the module.
    init_db(settings)
    from app.extensions import engine as _engine

    logger.info(
        "database_initialized",
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        """Manage application startup and shutdown."""
        # Verify DB connectivity before accepting requests.
        await verify_db_connection()
        logger.info("application_started")
        yield
        # Dispose engine on shutdown; _engine was captured at startup above.
        await _engine.dispose()
        # Log before stopping the queue — teardown_logging() stops the background
        # thread so any log emitted after it would be dropped.
        logger.info("application_shutdown_complete")
        teardown_logging()

    app = FastAPI(
        title="FastAPI Boilerplate API",
        version=APP_VERSION,
        description="FastAPI boilerplate with layered architecture and async SQLAlchemy",
        docs_url=settings.DOCS_URL,
        redoc_url=settings.REDOC_URL,
        openapi_url=settings.OPENAPI_URL,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    logger.info("fastapi_app_created", version=APP_VERSION, docs_url=settings.DOCS_URL)

    # Store settings in app state for access elsewhere (e.g. run.py, request handlers).
    app.state.settings = settings

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    logger.info("cors_configured", origins=settings.cors_origins_list)

    # Register error handlers
    from app.api.error_handlers import register_error_handlers

    register_error_handlers(app)
    logger.info("error_handlers_registered")

    # Register API routes
    from app.api import register_routes

    register_routes(app)
    logger.info("api_routes_registered", prefix="/api")

    # Register system routes (health check, root)
    from app.api.system import router as system_router

    app.include_router(system_router)
    logger.info("system_routes_registered")

    # Middleware is applied in reverse registration order (last registered = outermost).
    # LoggingMiddleware is added last so it wraps all other middleware and routes,
    # giving it first sight of every request and last sight of every response.
    from app.api.middleware.logging_middleware import LoggingMiddleware

    app.add_middleware(LoggingMiddleware)
    logger.info("logging_middleware_registered")

    logger.info("application_initialized", version=APP_VERSION)

    return app
