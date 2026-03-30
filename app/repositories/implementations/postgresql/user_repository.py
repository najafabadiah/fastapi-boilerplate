"""PostgreSQL implementation of User repository."""

from typing import Any
from uuid import UUID

from sqlalchemy import exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.interfaces.user_repository_interface import IUserRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)


class UserRepositoryPostgreSQL(IUserRepository):
    """PostgreSQL implementation of the User repository."""

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize the repository with an async session.

        Args:
            session: The SQLAlchemy AsyncSession for database operations.
        """
        self.session = session

    async def create(self, entity: User) -> User:
        """
        Create a new user.

        Args:
            entity: The user entity to create.

        Returns:
            The created user with populated ID and timestamps.

        Raises:
            IntegrityError: If email or auth_uid already exists.

        """
        logger.debug(
            "user_repository_create_started",
            email=entity.email,
            auth_uid=entity.auth_uid,
        )

        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)

        logger.info(
            "user_repository_created_successfully",
            user_id=str(entity.id),
            email=entity.email,
        )

        return entity

    async def get_by_id(self, entity_id: UUID) -> User | None:
        """
        Retrieve a user by ID.

        Args:
            entity_id: The UUID of the user.

        Returns:
            The user if found and not soft-deleted, `None` otherwise.
        """
        stmt = select(User).where(User.id == entity_id, User.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_all(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        filters: dict[str, Any] | None = None,
        sort_by: str | None = None,
        sort_order: str = "asc",
    ) -> tuple[list[User], int]:
        """
        Retrieve all users with pagination and filtering.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            filters: Dictionary of field-value pairs to filter by.
            sort_by: Field name to sort by.
            sort_order: Sort order ('asc' or 'desc').

        Returns:
            Tuple of (list of users, total count).
        """
        conditions = [User.deleted_at.is_(None)]

        # Apply filters
        if filters:
            for field, value in filters.items():
                if hasattr(User, field):
                    conditions.append(getattr(User, field) == value)

        # Get total count (reuses same conditions)
        count_stmt = select(func.count(User.id)).where(*conditions)
        total = await self.session.scalar(count_stmt)

        # Build main query
        stmt = select(User).where(*conditions)

        # Apply sorting
        if sort_by and hasattr(User, sort_by):
            order_column = getattr(User, sort_by)
            if sort_order.lower() == "desc":
                stmt = stmt.order_by(order_column.desc())
            else:
                stmt = stmt.order_by(order_column.asc())
        else:
            stmt = stmt.order_by(User.created_at.desc())

        # Apply pagination
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        users = list(result.scalars().all())

        return users, total or 0

    async def update(self, entity: User) -> User:
        """
        Update an existing user.

        Args:
            entity: The user entity with modified fields.

        Returns:
            The updated user.

        Raises:
            IntegrityError: If email already exists for another user.
        """
        await self.session.flush()
        await self.session.refresh(entity)
        logger.info("user_updated", user_id=str(entity.id))
        return entity

    async def delete(self, entity_id: UUID) -> bool:
        """
        Permanently delete a user.

        Args:
            entity_id: The UUID of the user to delete.

        Returns:
            `True` if deleted successfully, `False` otherwise.
        """
        stmt = select(User).where(User.id == entity_id)
        result = await self.session.execute(stmt)
        user = result.scalars().first()
        if user:
            await self.session.delete(user)
            await self.session.flush()
            logger.info("user_deleted", user_id=str(entity_id))
            return True
        return False

    async def soft_delete(self, entity_id: UUID) -> bool:
        """
        Soft delete a user (set deleted_at timestamp).

        Args:
            entity_id: The UUID of the user to soft delete.

        Returns:
            `True` if soft deleted successfully, `False` otherwise.
        """
        user = await self.get_by_id(entity_id)
        if user:
            user.soft_delete()
            await self.session.flush()
            logger.info("user_soft_deleted", user_id=str(entity_id))
            return True
        return False

    async def restore(self, entity_id: UUID) -> bool:
        """
        Restore a soft-deleted user.

        Args:
            entity_id: The UUID of the user to restore.

        Returns:
            `True` if restored successfully, `False` otherwise.
        """
        stmt = select(User).where(User.id == entity_id)
        result = await self.session.execute(stmt)
        user = result.scalars().first()
        if user and user.is_deleted:
            user.restore()
            await self.session.flush()
            logger.info("user_restored", user_id=str(entity_id))
            return True
        return False

    async def exists(self, entity_id: UUID) -> bool:
        """
        Check if a user exists.

        Args:
            entity_id: The UUID of the user.

        Returns:
            `True` if user exists and not soft-deleted, `False` otherwise.
        """
        stmt = select(exists().where(User.id == entity_id, User.deleted_at.is_(None)))
        return bool(await self.session.scalar(stmt))

    async def count(self, filters: dict[str, Any] | None = None) -> int:
        """
        Count users matching the given filters.

        Args:
            filters: Dictionary of field-value pairs to filter by.

        Returns:
            Count of matching users.
        """
        stmt = select(func.count(User.id)).where(User.deleted_at.is_(None))

        if filters:
            for field, value in filters.items():
                if hasattr(User, field):
                    stmt = stmt.where(getattr(User, field) == value)

        return await self.session.scalar(stmt) or 0

    async def get_by_email(self, email: str) -> User | None:
        """
        Retrieve a user by email address.

        Args:
            email: The user's email address.

        Returns:
            The user if found and not soft-deleted, `None` otherwise.
        """
        stmt = select(User).where(User.email == email, User.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_auth_uid(self, auth_uid: str) -> User | None:
        """
        Retrieve a user by external auth provider UID.

        Args:
            auth_uid: The external auth provider user ID.

        Returns:
            The user if found and not soft-deleted, `None` otherwise.
        """
        stmt = select(User).where(User.auth_uid == auth_uid, User.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def email_exists(self, email: str) -> bool:
        """
        Check if an email is already registered.

        Args:
            email: The email address to check.

        Returns:
            `True` if email exists (including soft-deleted users), `False` otherwise.
        """
        stmt = select(exists().where(User.email == email))
        return bool(await self.session.scalar(stmt))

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
        return await self.get_users_by_status("active", page=page, page_size=page_size)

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
        search_pattern = f"%{search_term}%"
        stmt = select(User).where(
            User.deleted_at.is_(None),
            or_(
                User.email.ilike(search_pattern),
                User.full_name.ilike(search_pattern),
                User.username.ilike(search_pattern),
            ),
        )

        count_stmt = select(func.count(User.id)).where(
            User.deleted_at.is_(None),
            or_(
                User.email.ilike(search_pattern),
                User.full_name.ilike(search_pattern),
                User.username.ilike(search_pattern),
            ),
        )
        total = await self.session.scalar(count_stmt)

        offset = (page - 1) * page_size
        stmt = stmt.order_by(User.created_at.desc()).offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        users = list(result.scalars().all())

        return users, total or 0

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
        stmt = select(User).where(User.status == status, User.deleted_at.is_(None))

        count_stmt = select(func.count(User.id)).where(
            User.status == status, User.deleted_at.is_(None)
        )
        total = await self.session.scalar(count_stmt)

        offset = (page - 1) * page_size
        stmt = stmt.order_by(User.created_at.desc()).offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        users = list(result.scalars().all())

        return users, total or 0

    async def update_last_login(self, user_id: UUID) -> bool:
        """
        Update the last login timestamp for a user.

        Args:
            user_id: The UUID of the user.

        Returns:
            `True` if updated successfully, `False` otherwise.
        """
        user = await self.get_by_id(user_id)
        if user:
            user.update_last_login()
            await self.session.flush()
            logger.info("user_last_login_updated", user_id=str(user_id))
            return True
        return False
