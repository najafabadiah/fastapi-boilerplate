"""Database engine and session factory initialization using async SQLAlchemy.

Note: The DeclarativeBase (Base) lives in app.models.base to keep model
definitions co-located. Only infrastructure (engine, session factory) lives here.
"""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.utils.logger import get_logger

logger = get_logger(__name__)


# Module-level references, initialized by init_db()
engine: AsyncEngine | None = None
async_session_factory: async_sessionmaker[AsyncSession] | None = None


def init_db(settings) -> None:
    """
    Initialize the async engine and session factory from application settings.

    Must be called once during app startup (in create_app) before any
    database access occurs.

    Idempotent: if the engine is already initialized (e.g. because uvicorn
    re-imports the app module when resolving a "module:app" string reference),
    the call is a no-op. This is safe because module globals are process-scoped
    and both imports share the same Python process and the same engine instance.

    Args:
        settings: Application settings containing DATABASE_URL and pool config.

    Raises:
        ValueError: If DATABASE_URL is empty.
    """
    global engine, async_session_factory

    if engine is not None:
        logger.debug("database_already_initialized_skipping")
        return

    if not settings.DATABASE_URL:
        raise ValueError(
            "DATABASE_URL is not configured. " "Set it in .env or environment variables."
        )

    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.SQLALCHEMY_ECHO,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        pool_timeout=settings.DATABASE_POOL_TIMEOUT,
        pool_recycle=settings.DATABASE_POOL_RECYCLE,
        pool_pre_ping=True,
    )

    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        # Disable autoflush so repositories flush explicitly and the UoW
        # remains the sole authority over when data hits the database.
        autoflush=False,
    )

    logger.info(
        "database_engine_created",
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
    )


async def verify_db_connection() -> None:
    """
    Verify database connectivity by executing a simple query.

    Raises:
        RuntimeError: If the database engine has not been initialized.
        Exception: If the database connection fails (auth error, unreachable, etc.).
    """
    if engine is None:
        raise RuntimeError("Database engine not initialized. Call init_db() first.")

    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))

    logger.info("database_connection_verified")


async def get_db_session():
    """
    FastAPI dependency that yields a raw AsyncSession.

    Transaction management (commit/rollback) is the sole responsibility of the
    Unit of Work. On exit, SQLAlchemy's session context manager closes the session
    and rolls back any uncommitted work automatically.

    Yields:
        AsyncSession for the current request.

    Raises:
        RuntimeError: If the session factory has not been initialized.
    """
    if async_session_factory is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    async with async_session_factory() as session:
        yield session
