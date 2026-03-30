"""User service containing business logic for user operations."""

from uuid import UUID

from app.domain.dtos.user_dto import CreateUserDTO, UpdateUserDTO, UserFilterDTO
from app.domain.enums import UserStatus
from app.domain.exceptions import (
    BusinessRuleViolationError,
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
)
from app.models.user import User
from app.uow.interfaces.unit_of_work_interface import IUnitOfWork
from app.utils.logger import get_logger

logger = get_logger(__name__)


class UserService:
    """Service layer for user business logic."""

    def __init__(self, uow: IUnitOfWork) -> None:
        """
        Initialize user service.

        Args:
            uow: Unit of Work providing access to repositories.
        """
        self.uow = uow

    async def create_user(self, dto: CreateUserDTO) -> User:
        """
        Create a new user.

        Args:
            dto: User creation data.

        Returns:
            The created user.

        Raises:
            `ResourceAlreadyExistsError`: If email or auth_uid already exists.
            `BusinessRuleViolationError`: If required fields are missing or invalid.
        """
        logger.info(
            "user_creation_started",
            email=dto.email,
            has_full_name=dto.full_name is not None,
        )

        # Validate required fields
        if not dto.auth_uid or not dto.email:
            msg = "Auth UID and email are required"
            logger.warning(
                "user_creation_validation_failed",
                error="missing_required_fields",
                has_auth_uid=bool(dto.auth_uid),
                has_email=bool(dto.email),
            )
            raise BusinessRuleViolationError(msg, code="MISSING_REQUIRED_FIELDS")

        # Check if email already exists
        if await self.uow.users.email_exists(dto.email):
            msg = f"Email {dto.email} is already registered"
            logger.warning(
                "user_creation_conflict",
                conflict_type="email_exists",
                email=dto.email,
            )
            raise ResourceAlreadyExistsError(msg, code="EMAIL_ALREADY_EXISTS")

        # Check if auth_uid already exists
        if await self.uow.users.get_by_auth_uid(dto.auth_uid):
            msg = f"Auth UID {dto.auth_uid} is already registered"
            logger.warning(
                "user_creation_conflict",
                conflict_type="auth_uid_exists",
            )
            raise ResourceAlreadyExistsError(msg, code="AUTH_UID_ALREADY_EXISTS")

        try:
            # Create user entity
            user = User(
                auth_uid=dto.auth_uid,
                email=dto.email,
                full_name=dto.full_name,
                phone_number=dto.phone_number,
                username=dto.username,
                status=UserStatus.ACTIVE.value,
            )

            # Persist to database
            created_user = await self.uow.users.create(user)

            logger.info(
                "user_created_successfully",
                user_id=str(created_user.id),
                email=created_user.email,
                status=created_user.status,
            )

            return created_user

        except Exception as e:
            logger.error(
                "user_creation_failed",
                email=dto.email,
                error=str(e),
                error_type=type(e).__name__,
                exc_info=True,
            )
            raise

    async def get_user_by_id(self, user_id: UUID) -> User:
        """
        Retrieve a user by ID.

        Args:
            user_id: The UUID of the user.

        Returns:
            The user entity.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        user = await self.uow.users.get_by_id(user_id)
        if not user:
            msg = f"User with ID {user_id} not found"
            raise ResourceNotFoundError(msg, code="USER_NOT_FOUND")

        return user

    async def get_user_by_email(self, email: str) -> User:
        """
        Retrieve a user by email.

        Args:
            email: The user's email address.

        Returns:
            The user entity.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        user = await self.uow.users.get_by_email(email)
        if not user:
            msg = f"User with email {email} not found"
            raise ResourceNotFoundError(msg, code="USER_NOT_FOUND")

        return user

    async def get_user_by_auth_uid(self, auth_uid: str) -> User:
        """
        Retrieve a user by external auth provider UID.

        Args:
            auth_uid: The external auth provider user ID.

        Returns:
            The user entity.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        user = await self.uow.users.get_by_auth_uid(auth_uid)
        if not user:
            msg = f"User with auth UID {auth_uid} not found"
            raise ResourceNotFoundError(msg, code="USER_NOT_FOUND")

        return user

    async def list_users(self, dto: UserFilterDTO) -> tuple[list[User], int]:
        """
        List users with pagination and filtering.

        Args:
            dto: Filter and pagination parameters.

        Returns:
            Tuple of (list of users, total count).
        """
        # Search users
        if dto.search:
            return await self.uow.users.search_users(
                dto.search,
                page=dto.page,
                page_size=dto.page_size,
            )

        # Filter by status
        if dto.status:
            return await self.uow.users.get_users_by_status(
                dto.status,
                page=dto.page,
                page_size=dto.page_size,
            )

        # Get all users
        return await self.uow.users.get_all(
            page=dto.page,
            page_size=dto.page_size,
            sort_by=dto.sort_by,
            sort_order=dto.sort_order,
        )

    async def update_user(self, user_id: UUID, dto: UpdateUserDTO) -> User:
        """
        Update user information.

        Args:
            user_id: The UUID of the user.
            dto: Fields to update.

        Returns:
            The updated user.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        logger.info(
            "user_update_started",
            user_id=str(user_id),
            fields_to_update=[
                k for k, v in {
                    "full_name": dto.full_name,
                    "phone_number": dto.phone_number,
                    "username": dto.username,
                    "avatar_url": dto.avatar_url,
                    "preferences": dto.preferences,
                }.items() if v is not None
            ],
        )

        try:
            user = await self.get_user_by_id(user_id)

            # Update fields if provided
            if dto.full_name is not None:
                user.full_name = dto.full_name
            if dto.phone_number is not None:
                user.phone_number = dto.phone_number
            if dto.username is not None:
                user.username = dto.username
            if dto.avatar_url is not None:
                user.avatar_url = dto.avatar_url
            if dto.preferences is not None:
                user.preferences = dto.preferences

            # Persist changes
            updated_user = await self.uow.users.update(user)

            logger.info(
                "user_updated_successfully",
                user_id=str(user_id),
                email=updated_user.email,
            )

            return updated_user

        except Exception as e:
            logger.error(
                "user_update_failed",
                user_id=str(user_id),
                error=str(e),
                error_type=type(e).__name__,
                exc_info=True,
            )
            raise

    async def update_user_status(self, user_id: UUID, status: str) -> User:
        """
        Update user status.

        Args:
            user_id: The UUID of the user.
            status: New status (active, suspended, deactivated).

        Returns:
            The updated user.

        Raises:
            `ResourceNotFoundError`: If user is not found.
            `BusinessRuleViolationError`: If status is invalid.
        """
        # Validate status using enum
        if not UserStatus.is_valid(status):
            valid_statuses = UserStatus.get_all_values()
            msg = f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            raise BusinessRuleViolationError(msg, code="INVALID_STATUS")

        user = await self.get_user_by_id(user_id)
        user.status = status

        updated_user = await self.uow.users.update(user)
        logger.info(
            "user_status_updated",
            user_id=str(user_id),
            new_status=status,
            action="user.status_update",
            status="success",
        )

        return updated_user

    async def activate_user(self, user_id: UUID) -> User:
        """
        Activate a user account.

        Args:
            user_id: The UUID of the user.

        Returns:
            The activated user.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        return await self.update_user_status(user_id, UserStatus.ACTIVE.value)

    async def suspend_user(self, user_id: UUID) -> User:
        """
        Suspend a user account.

        Args:
            user_id: The UUID of the user.

        Returns:
            The suspended user.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        return await self.update_user_status(user_id, UserStatus.SUSPENDED.value)

    async def deactivate_user(self, user_id: UUID) -> User:
        """
        Deactivate a user account.

        Args:
            user_id: The UUID of the user.

        Returns:
            The deactivated user.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        return await self.update_user_status(user_id, UserStatus.DEACTIVATED.value)

    async def delete_user(self, user_id: UUID, *, hard_delete: bool = False) -> bool:
        """
        Delete a user (soft delete by default).

        Args:
            user_id: The UUID of the user to delete.
            hard_delete: If `True`, permanently delete. If `False`, soft delete.

        Returns:
            `True` if deleted successfully.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        logger.info(
            "user_deletion_started",
            user_id=str(user_id),
            hard_delete=hard_delete,
        )

        try:
            # Verify user exists
            user = await self.get_user_by_id(user_id)

            if hard_delete:
                success = await self.uow.users.delete(user_id)
                logger.info(
                    "user_deleted_successfully",
                    user_id=str(user_id),
                    deletion_type="hard",
                    email=user.email,
                )
            else:
                success = await self.uow.users.soft_delete(user_id)
                logger.info(
                    "user_deleted_successfully",
                    user_id=str(user_id),
                    deletion_type="soft",
                    email=user.email,
                )

            return success

        except Exception as e:
            logger.error(
                "user_deletion_failed",
                user_id=str(user_id),
                hard_delete=hard_delete,
                error=str(e),
                error_type=type(e).__name__,
                exc_info=True,
            )
            raise

    async def restore_user(self, user_id: UUID) -> bool:
        """
        Restore a soft-deleted user.

        Args:
            user_id: The UUID of the user to restore.

        Returns:
            `True` if restored successfully, `False` otherwise.
        """
        success = await self.uow.users.restore(user_id)
        if success:
            logger.info("user_restored", user_id=str(user_id))
        return success

    async def update_last_login(self, user_id: UUID) -> bool:
        """
        Update the last login timestamp for a user.

        Args:
            user_id: The UUID of the user.

        Returns:
            `True` if updated successfully.

        Raises:
            `ResourceNotFoundError`: If user is not found.
        """
        # Verify user exists
        await self.get_user_by_id(user_id)

        success = await self.uow.users.update_last_login(user_id)
        return success
