"""Unit tests for BaseModel (BM-01 through BM-30)."""

import uuid
from datetime import datetime, timezone

import pytest

from app.models.base import BaseModel


@pytest.fixture(scope="module")
def TestModel():
    """Define a concrete BaseModel subclass once per module."""
    from sqlalchemy import String
    from sqlalchemy.orm import Mapped, mapped_column

    class _TestModel(BaseModel):
        __tablename__ = "test_base_model_unit"
        name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    return _TestModel


@pytest.fixture
def model_instance(TestModel):
    """Create a concrete BaseModel subclass instance for testing.

    Uses the proper constructor so SQLAlchemy instrumented attributes work.
    """
    instance = TestModel(
        id=uuid.UUID("12345678-1234-5678-1234-567812345678"),
        created_at=datetime(2026, 2, 15, 12, 0, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 2, 15, 14, 30, 0, tzinfo=timezone.utc),
        deleted_at=None,
        name="Test Org",
    )
    return instance


class TestBaseModelSoftDelete:
    """Tests for BaseModel soft delete behavior (BM-10 through BM-14)."""

    def test_is_deleted_false_by_default(self, model_instance):
        """BM-12: is_deleted returns False when deleted_at is None."""
        assert model_instance.is_deleted is False

    def test_soft_delete_sets_deleted_at(self, model_instance):
        """BM-10: soft_delete() sets deleted_at to a datetime."""
        model_instance.soft_delete()
        assert model_instance.deleted_at is not None
        assert isinstance(model_instance.deleted_at, datetime)

    def test_is_deleted_true_after_soft_delete(self, model_instance):
        """BM-11: is_deleted returns True after soft_delete()."""
        model_instance.soft_delete()
        assert model_instance.is_deleted is True

    def test_restore_clears_deleted_at(self, model_instance):
        """BM-13: restore() sets deleted_at back to None."""
        model_instance.soft_delete()
        model_instance.restore()
        assert model_instance.deleted_at is None

    def test_is_deleted_false_after_restore(self, model_instance):
        """BM-14: is_deleted returns False after restore()."""
        model_instance.soft_delete()
        model_instance.restore()
        assert model_instance.is_deleted is False


class TestBaseModelSerialization:
    """Tests for BaseModel to_dict() and __repr__ (BM-20 through BM-30)."""

    def test_to_dict_returns_dict(self, model_instance):
        """BM-20: to_dict() returns a dictionary with all fields."""
        result = model_instance.to_dict()
        assert isinstance(result, dict)
        assert "id" in result
        assert "created_at" in result
        assert "updated_at" in result
        assert "deleted_at" in result
        assert "name" in result

    def test_to_dict_datetime_serialization(self, model_instance):
        """BM-21: Datetimes are formatted as ISO 8601 with UTC offset."""
        result = model_instance.to_dict()
        assert result["created_at"].endswith("+00:00")
        assert "2026-02-15" in result["created_at"]

    def test_to_dict_uuid_serialization(self, model_instance):
        """BM-22: UUIDs are converted to strings."""
        result = model_instance.to_dict()
        assert result["id"] == "12345678-1234-5678-1234-567812345678"
        assert isinstance(result["id"], str)

    def test_to_dict_none_fields(self, model_instance):
        """BM-23: None fields are included as None."""
        result = model_instance.to_dict()
        assert result["deleted_at"] is None

    def test_repr_format(self, model_instance):
        """BM-30: __repr__ returns <ClassName(id=<uuid>)>."""
        result = repr(model_instance)
        assert "12345678-1234-5678-1234-567812345678" in result
        assert result.startswith("<")
        assert result.endswith(")>")
