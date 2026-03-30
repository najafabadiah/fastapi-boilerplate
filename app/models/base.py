"""Base model with common columns for all entities."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utils.time_utils import now_utc


class Base(DeclarativeBase):
    """Declarative base for all SQLAlchemy ORM models."""

    pass


class BaseModel(Base):
    """
    Base model class with common columns.

    All models inherit from this class to have standard columns:
    - id: UUID primary key
    - created_at: Timestamp of creation
    - updated_at: Timestamp of last update
    - deleted_at: Timestamp of soft delete (NULL if not deleted)
    """

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        insert_default=lambda: now_utc(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        insert_default=lambda: now_utc(),
        onupdate=lambda: now_utc(),
        nullable=False,
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )

    def to_dict(self) -> dict[str, Any]:
        """
        Convert model instance to dictionary.

        Returns:
            Dictionary representation of the model.
        """
        result: dict[str, Any] = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                result[column.name] = value.isoformat() if value else None
            elif isinstance(value, uuid.UUID):
                result[column.name] = str(value)
            else:
                result[column.name] = value
        return result

    def soft_delete(self) -> None:
        """Mark the record as deleted by setting deleted_at timestamp."""
        self.deleted_at = now_utc()

    def restore(self) -> None:
        """Restore a soft-deleted record by clearing deleted_at timestamp."""
        self.deleted_at = None

    @property
    def is_deleted(self) -> bool:
        """
        Check if the record is soft-deleted.

        Returns:
            `True` if deleted, `False` otherwise.
        """
        return self.deleted_at is not None

    def __repr__(self) -> str:
        """
        String representation of the model.

        Returns:
            String representation showing class name and id.
        """
        return f"<{self.__class__.__name__}(id={self.id})>"
