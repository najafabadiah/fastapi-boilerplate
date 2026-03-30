"""User controller for orchestrating user operations."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.api.schemas.user_schema import UserResponse
from app.domain.dtos.user_dto import CreateUserDTO, UpdateUserDTO, UserFilterDTO
from app.services.user_service import UserService
from app.uow.interfaces.unit_of_work_interface import IUnitOfWork
from app.utils.logger import get_logger

logger = get_logger(__name__)


class UserController:
    """Controller for user-related operations."""

    def __init__(self, user_service: UserService, uow: IUnitOfWork) -> None:
        """
        Initialize user controller.

        Args:
            user_service: User service instance.
            uow: Unit of Work for transaction management.
        """
        self.user_service = user_service
        self.uow = uow

    async def create_user(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Create a new user.

        Args:
            data: Pre-validated user creation data.

        Returns:
            API response with created user data.
        """
        logger.info("user_creation_request_received", has_email=bool(data.get("email")))

        dto = CreateUserDTO(**data)
        async with self.uow:
            user = await self.user_service.create_user(dto)

        result = {
            "success": True,
            "data": UserResponse.model_validate(user).model_dump(mode="json"),
            "meta": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

        logger.info(
            "user_creation_request_successful",
            user_id=str(user.id),
            email=user.email,
        )

        return result

    async def get_user(self, user_id: UUID) -> dict[str, Any]:
        """
        Get user by ID.

        Args:
            user_id: User UUID.

        Returns:
            API response with user data.
        """
        user = await self.user_service.get_user_by_id(user_id)

        return {
            "success": True,
            "data": UserResponse.model_validate(user).model_dump(mode="json"),
            "meta": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

    async def list_users(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        sort_order: str = "asc",
    ) -> dict[str, Any]:
        """
        List users with pagination and filtering.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            status: Filter by user status.
            search: Search term.
            sort_by: Field to sort by.
            sort_order: Sort order.

        Returns:
            API response with user list and pagination info.
        """
        logger.info(
            "user_list_request_received",
            page=page,
            page_size=page_size,
        )

        dto = UserFilterDTO(
            page=page,
            page_size=page_size,
            status=status,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        users, total = await self.user_service.list_users(dto)

        total_pages = (total + page_size - 1) // page_size

        return {
            "success": True,
            "data": [
                UserResponse.model_validate(user).model_dump(mode="json") for user in users
            ],
            "pagination": {
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1,
            },
            "meta": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

    async def update_user(self, user_id: UUID, data: dict[str, Any]) -> dict[str, Any]:
        """
        Update user information.

        Args:
            user_id: User UUID.
            data: Pre-validated user update data.

        Returns:
            API response with updated user data.
        """
        dto = UpdateUserDTO(**data)
        async with self.uow:
            user = await self.user_service.update_user(user_id, dto)

        return {
            "success": True,
            "data": UserResponse.model_validate(user).model_dump(mode="json"),
            "meta": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

    async def update_user_status(self, user_id: UUID, status: str) -> dict[str, Any]:
        """
        Update user status.

        Args:
            user_id: User UUID.
            status: New status value.

        Returns:
            API response with updated user data.
        """
        async with self.uow:
            user = await self.user_service.update_user_status(user_id, status)

        return {
            "success": True,
            "data": UserResponse.model_validate(user).model_dump(mode="json"),
            "meta": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

    async def delete_user(self, user_id: UUID, *, hard_delete: bool = False) -> dict[str, Any]:
        """
        Delete a user.

        Args:
            user_id: User UUID.
            hard_delete: If `True`, permanently delete. If `False`, soft delete.

        Returns:
            API response confirming deletion.
        """
        async with self.uow:
            await self.user_service.delete_user(user_id, hard_delete=hard_delete)

        return {
            "success": True,
            "data": {
                "message": "User deleted successfully",
                "user_id": str(user_id),
            },
            "meta": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }
