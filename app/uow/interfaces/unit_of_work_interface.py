"""Unit of Work interface for managing async transactions across multiple repositories."""

from abc import ABC, abstractmethod
from types import TracebackType
from typing import TYPE_CHECKING, Optional, Type

if TYPE_CHECKING:
    from app.repositories.interfaces.user_repository_interface import IUserRepository


class IUnitOfWork(ABC):
    """
    Interface for Unit of Work pattern with async support.

    The Unit of Work pattern manages database transactions across multiple repositories,
    ensuring atomic operations for complex workflows. It is the sole commit authority
    in the application.

    Repositories are accessed as properties and lazily instantiated by the implementation.
    Services and controllers access repositories exclusively through the UoW.

    Usage:
        async with uow:
            user = await uow.users.get_by_id(user_id)
            # Multiple repository operations...
            # Auto-commits on context exit
    """

    users: "IUserRepository"

    @abstractmethod
    async def __aenter__(self) -> "IUnitOfWork":
        """
        Enter async transaction context.

        Returns:
            Self for context manager usage.
        """
        ...

    @abstractmethod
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
        ...

    @abstractmethod
    async def commit(self) -> None:
        """
        Commit the current transaction.

        Persists all changes made within this UoW to the database.
        """
        ...

    @abstractmethod
    async def rollback(self) -> None:
        """
        Rollback the current transaction.

        Discards all changes made within this UoW.
        """
        ...
