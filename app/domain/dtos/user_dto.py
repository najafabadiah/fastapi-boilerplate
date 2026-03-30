"""Data Transfer Objects for user operations."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CreateUserDTO:
    """DTO for creating a new user."""

    auth_uid: str
    email: str
    full_name: str | None = None
    phone_number: str | None = None
    username: str | None = None


@dataclass
class UpdateUserDTO:
    """DTO for updating an existing user."""

    full_name: str | None = None
    phone_number: str | None = None
    username: str | None = None
    avatar_url: str | None = None
    preferences: dict[str, Any] | None = None


@dataclass
class UserFilterDTO:
    """DTO for filtering and paginating users."""

    page: int = 1
    page_size: int = 20
    status: str | None = None
    search: str | None = None
    sort_by: str | None = None
    sort_order: str = "asc"
