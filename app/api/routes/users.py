"""User API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.controllers.user_controller import UserController
from app.api.schemas.user_schema import (
    UserCreateRequest,
    UserListQuery,
    UserStatusUpdateRequest,
    UserUpdateRequest,
)
from app.dependencies import get_user_controller

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("")
async def list_users(
    query: UserListQuery = Depends(),
    controller: UserController = Depends(get_user_controller),
) -> dict:
    """List all users with pagination and filtering."""
    return await controller.list_users(
        page=query.page,
        page_size=query.page_size,
        status=query.status,
        search=query.search,
        sort_by=query.sort_by,
        sort_order=query.sort_order,
    )


@router.get("/{user_id}")
async def get_user(
    user_id: UUID,
    controller: UserController = Depends(get_user_controller),
) -> dict:
    """Get user by ID."""
    return await controller.get_user(user_id)


@router.post("", status_code=201)
async def create_user(
    data: UserCreateRequest,
    controller: UserController = Depends(get_user_controller),
) -> dict:
    """Create a new user."""
    return await controller.create_user(data.model_dump())


@router.put("/{user_id}")
async def update_user(
    user_id: UUID,
    data: UserUpdateRequest,
    controller: UserController = Depends(get_user_controller),
) -> dict:
    """Update user information."""
    return await controller.update_user(user_id, data.model_dump(exclude_none=True))


@router.put("/{user_id}/status")
async def update_user_status(
    user_id: UUID,
    data: UserStatusUpdateRequest,
    controller: UserController = Depends(get_user_controller),
) -> dict:
    """Update user status."""
    return await controller.update_user_status(user_id, data.status)


@router.delete("/{user_id}")
async def delete_user(
    user_id: UUID,
    hard_delete: bool = Query(False),
    controller: UserController = Depends(get_user_controller),
) -> dict:
    """Delete a user (soft delete by default)."""
    return await controller.delete_user(user_id, hard_delete=hard_delete)
