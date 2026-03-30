"""User API schemas for request/response validation."""

import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator


class UserCreateRequest(BaseModel):
    """Schema for creating a new user."""

    auth_uid: str
    email: EmailStr
    full_name: str | None = None
    phone_number: str | None = None
    username: str | None = Field(None, min_length=3, max_length=100)

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, v: str | None) -> str | None:
        """Validate phone number format (E.164)."""
        if v and not re.match(r"^\+?[1-9]\d{1,14}$", v):
            msg = "Invalid phone number format. Use E.164 format (e.g., +1234567890)"
            raise ValueError(msg)
        return v


class UserUpdateRequest(BaseModel):
    """Schema for updating user information."""

    full_name: str | None = None
    phone_number: str | None = None
    username: str | None = Field(None, min_length=3, max_length=100)
    avatar_url: HttpUrl | None = None
    preferences: dict | None = None

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, v: str | None) -> str | None:
        """Validate phone number format (E.164)."""
        if v and not re.match(r"^\+?[1-9]\d{1,14}$", v):
            msg = "Invalid phone number format. Use E.164 format (e.g., +1234567890)"
            raise ValueError(msg)
        return v


class UserStatusUpdateRequest(BaseModel):
    """Schema for updating user status."""

    status: str = Field(..., pattern="^(active|suspended|deactivated)$")


class UserListQuery(BaseModel):
    """Schema for user list query parameters."""

    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    status: str | None = Field(None, pattern="^(active|suspended|deactivated)$")
    search: str | None = None
    sort_by: str | None = Field(
        None, pattern="^(created_at|updated_at|email|full_name)$"
    )
    sort_order: str = Field("asc", pattern="^(asc|desc)$")
    filter_created_after: datetime | None = None
    filter_created_before: datetime | None = None


class UserResponse(BaseModel):
    """Schema for user representation in API responses."""

    model_config = {"from_attributes": True}

    id: UUID
    auth_uid: str
    email: str
    email_verified: bool
    username: str | None = None
    full_name: str | None = None
    phone_number: str | None = None
    avatar_url: str | None = None
    status: str
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
