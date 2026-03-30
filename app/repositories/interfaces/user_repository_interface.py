"""User repository interface."""

from abc import abstractmethod
from uuid import UUID

from app.models.user import User
from app.repositories.interfaces.base_repository_interface import IBaseRepository


class IUserRepository(IBaseRepository[User]):
    """
    User repository interface defining user-specific data access methods.

    Extends the base repository with user-specific queries.
    """

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None:
        """
        Retrieve a user by email address.

        Args:
            email: The user's email address.

        Returns:
            The user if found, `None` otherwise.
        """
        pass

    @abstractmethod
    async def get_by_auth_uid(self, auth_uid: str) -> User | None:
        """
        Retrieve a user by external auth provider UID.

        Args:
            auth_uid: The external auth provider user ID.

        Returns:
            The user if found, `None` otherwise.
        """
        pass

    @abstractmethod
    async def email_exists(self, email: str) -> bool:
        """
        Check if an email is already registered.

        Args:
            email: The email address to check.

        Returns:
            `True` if email exists, `False` otherwise.
        """
        pass

    @abstractmethod
    async def get_active_users(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        """
        Retrieve all active users with pagination.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.

        Returns:
            Tuple of (list of active users, total count).
        """
        pass

    @abstractmethod
    async def search_users(
        self,
        search_term: str,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        """
        Search users by email, full name, or username.

        Args:
            search_term: The search term to match against.
            page: Page number (1-indexed).
            page_size: Number of items per page.

        Returns:
            Tuple of (list of matching users, total count).
        """
        pass

    @abstractmethod
    async def get_users_by_status(
        self,
        status: str,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        """
        Retrieve users by status with pagination.

        Args:
            status: The user status to filter by (active, suspended, deactivated).
            page: Page number (1-indexed).
            page_size: Number of items per page.

        Returns:
            Tuple of (list of users with given status, total count).
        """
        pass

    @abstractmethod
    async def update_last_login(self, user_id: UUID) -> bool:
        """
        Update the last login timestamp for a user.

        Args:
            user_id: The UUID of the user.

        Returns:
            `True` if updated successfully, `False` otherwise.
        """
        pass
