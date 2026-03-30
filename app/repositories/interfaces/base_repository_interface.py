"""Base repository interface for async CRUD operations."""

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar
from uuid import UUID

# Generic type for model
T = TypeVar("T")


class IBaseRepository(ABC, Generic[T]):
    """
    Generic base repository interface defining async CRUD operations.

    All repository interfaces should inherit from this interface.
    """

    @abstractmethod
    async def create(self, entity: T) -> T:
        """
        Create a new entity.

        Args:
            entity: The entity to create.

        Returns:
            The created entity with populated ID and timestamps.
        """
        pass

    @abstractmethod
    async def get_by_id(self, entity_id: UUID) -> T | None:
        """
        Retrieve an entity by its ID.

        Args:
            entity_id: The UUID of the entity.

        Returns:
            The entity if found, `None` otherwise.
        """
        pass

    @abstractmethod
    async def get_all(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        filters: dict[str, Any] | None = None,
        sort_by: str | None = None,
        sort_order: str = "asc",
    ) -> tuple[list[T], int]:
        """
        Retrieve all entities with pagination and filtering.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            filters: Dictionary of field-value pairs to filter by.
            sort_by: Field name to sort by.
            sort_order: Sort order ('asc' or 'desc').

        Returns:
            Tuple of (list of entities, total count).
        """
        pass

    @abstractmethod
    async def update(self, entity: T) -> T:
        """
        Update an existing entity.

        Args:
            entity: The entity to update with modified fields.

        Returns:
            The updated entity.
        """
        pass

    @abstractmethod
    async def delete(self, entity_id: UUID) -> bool:
        """
        Permanently delete an entity.

        Args:
            entity_id: The UUID of the entity to delete.

        Returns:
            `True` if deleted successfully, `False` otherwise.
        """
        pass

    @abstractmethod
    async def soft_delete(self, entity_id: UUID) -> bool:
        """
        Soft delete an entity (set deleted_at timestamp).

        Args:
            entity_id: The UUID of the entity to soft delete.

        Returns:
            `True` if soft deleted successfully, `False` otherwise.
        """
        pass

    @abstractmethod
    async def restore(self, entity_id: UUID) -> bool:
        """
        Restore a soft-deleted entity.

        Args:
            entity_id: The UUID of the entity to restore.

        Returns:
            `True` if restored successfully, `False` otherwise.
        """
        pass

    @abstractmethod
    async def exists(self, entity_id: UUID) -> bool:
        """
        Check if an entity exists.

        Args:
            entity_id: The UUID of the entity.

        Returns:
            `True` if entity exists, `False` otherwise.
        """
        pass

    @abstractmethod
    async def count(self, filters: dict[str, Any] | None = None) -> int:
        """
        Count entities matching the given filters.

        Args:
            filters: Dictionary of field-value pairs to filter by.

        Returns:
            Count of matching entities.
        """
        pass
