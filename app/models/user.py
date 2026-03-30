"""User entity model."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class User(BaseModel):
    """
    User entity representing a platform user.

    Users are authenticated via an external auth provider and identified by auth_uid.
    """

    __tablename__ = "users"

    # External auth provider UID (e.g. Firebase, Auth0, Cognito)
    auth_uid: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    # Email
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    email_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # Profile information
    username: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    full_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    phone_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    avatar_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # User preferences (stored as JSON)
    preferences: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    # Status tracking
    status: Mapped[str] = mapped_column(
        String(50),
        default="active",
        nullable=False,
        index=True,
    )

    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    def __repr__(self) -> str:
        """
        String representation of User.

        Returns:
            String showing user email and status.
        """
        return f"<User(email={self.email}, status={self.status})>"

    def to_dict(self, include_preferences: bool = False) -> dict[str, Any]:
        """
        Convert user to dictionary representation.

        Args:
            include_preferences: Whether to include user preferences.

        Returns:
            Dictionary representation of the user.
        """
        result = super().to_dict()

        # Remove sensitive fields
        if "deleted_at" in result:
            del result["deleted_at"]

        # Optionally exclude preferences for privacy
        if not include_preferences and "preferences" in result:
            del result["preferences"]

        return result

    @property
    def is_active(self) -> bool:
        """
        Check if user is active.

        Returns:
            `True` if user status is active, `False` otherwise.
        """
        return self.status == "active" and not self.is_deleted

    def activate(self) -> None:
        """Activate the user account."""
        self.status = "active"

    def suspend(self) -> None:
        """Suspend the user account."""
        self.status = "suspended"

    def deactivate(self) -> None:
        """Deactivate the user account."""
        self.status = "deactivated"

    def update_last_login(self) -> None:
        """Update the last login timestamp to current time."""
        self.last_login_at = datetime.now(timezone.utc)
