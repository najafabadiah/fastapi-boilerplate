"""Async PostgreSQL implementation of Unit of Work pattern."""

from types import TracebackType
from typing import Any, Optional, Type

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.interfaces.user_repository_interface import IUserRepository
from app.uow.interfaces.unit_of_work_interface import IUnitOfWork
from app.utils.logger import get_logger

logger = get_logger(__name__)


class UnitOfWorkPostgreSQL(IUnitOfWork):
    """
    Async PostgreSQL implementation of Unit of Work pattern.

    The UoW is the sole commit authority — it commits the session on success
    and rolls it back on failure.

    Repositories are lazily instantiated on first access and stored in
    ``_repo_cache`` for the lifetime of the request. A plain dict is used
    instead of ``functools.cached_property`` so the cache is explicit and can
    be invalidated programmatically if needed in future.
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize UnitOfWork with injected async session.

        Args:
            session: AsyncSession from FastAPI dependency injection.
        """
        self.session = session
        self._transaction_active = False
        self._repo_cache: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Repository accessors — lazy, cached for the request lifetime
    # ------------------------------------------------------------------

    @property
    def users(self) -> IUserRepository:
        """Return the user repository, creating it on first access."""
        if "users" not in self._repo_cache:
            from app.repositories.implementations.postgresql.user_repository import (
                UserRepositoryPostgreSQL,
            )

            self._repo_cache["users"] = UserRepositoryPostgreSQL(self.session)
        return self._repo_cache["users"]

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    async def __aenter__(self) -> "UnitOfWorkPostgreSQL":
        """
        Enter async transaction context.

        Returns:
            Self for context manager usage.

        Raises:
            RuntimeError: If a transaction is already active.
        """
        if self._transaction_active:
            raise RuntimeError(
                "UnitOfWork is already in an active transaction. "
                "Nested UoW contexts are not supported."
            )
        self._transaction_active = True
        logger.debug("unit_of_work_transaction_started")
        return self

    async def __aexit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> None:
        """
        Exit async transaction context.

        Commits the session if no exception occurred, otherwise rolls back.

        Args:
            exc_type: Exception type if error occurred.
            exc_val: Exception value if error occurred.
            exc_tb: Exception traceback if error occurred.
        """
        try:
            if exc_type is not None:
                logger.warning(
                    "unit_of_work_transaction_rolled_back",
                    exception_type=exc_type.__name__ if exc_type else None,
                    exception_message=str(exc_val) if exc_val else None,
                )
                await self.rollback()
            else:
                logger.debug("unit_of_work_transaction_committed")
                await self.commit()
        except Exception as cleanup_err:
            if exc_val is not None and cleanup_err.__context__ is None:
                cleanup_err.__context__ = exc_val
            raise cleanup_err
        finally:
            self._transaction_active = False

    # ------------------------------------------------------------------
    # Transaction management — UoW is the sole commit authority
    # ------------------------------------------------------------------

    async def commit(self) -> None:
        """
        Commit the session transaction.

        Persists all changes made within this UoW. On failure, rolls back
        before re-raising.

        Raises:
            RuntimeError: If no transaction is active.
        """
        if not self._transaction_active:
            raise RuntimeError(
                "Cannot commit: no active transaction. "
                "Use 'async with uow:' context manager to start a transaction."
            )
        try:
            await self.session.commit()
            logger.debug("unit_of_work_commit_successful")
        except Exception as e:
            logger.error(
                "unit_of_work_commit_failed",
                error=str(e),
                error_type=type(e).__name__,
                exc_info=True,
            )
            await self.rollback()
            raise

    async def rollback(self) -> None:
        """
        Roll back the session transaction.

        Discards all changes made within this UoW.

        Raises:
            RuntimeError: If no transaction is active.
        """
        if not self._transaction_active:
            raise RuntimeError(
                "Cannot rollback: no active transaction. "
                "Use 'async with uow:' context manager to start a transaction."
            )
        try:
            await self.session.rollback()
            logger.debug("unit_of_work_rollback_successful")
        except Exception as e:
            logger.error(
                "unit_of_work_rollback_failed",
                error=str(e),
                error_type=type(e).__name__,
                exc_info=True,
            )
            raise

