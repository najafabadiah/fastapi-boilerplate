"""Unit tests for UserStatus enum."""

import pytest

from app.domain.enums import UserStatus


class TestUserStatus:
    """Test cases for UserStatus enum."""

    def test_enum_values(self):
        """Test that all enum values are correctly defined."""
        assert UserStatus.ACTIVE.value == "active"
        assert UserStatus.SUSPENDED.value == "suspended"
        assert UserStatus.DEACTIVATED.value == "deactivated"

    def test_is_valid_with_valid_status(self):
        """Test is_valid returns True for valid statuses."""
        assert UserStatus.is_valid("active") is True
        assert UserStatus.is_valid("suspended") is True
        assert UserStatus.is_valid("deactivated") is True

    def test_is_valid_with_invalid_status(self):
        """Test is_valid returns False for invalid statuses."""
        assert UserStatus.is_valid("invalid") is False
        assert UserStatus.is_valid("") is False
        assert UserStatus.is_valid("ACTIVE") is False  # Case sensitive
        assert UserStatus.is_valid("pending") is False

    def test_get_all_values(self):
        """Test get_all_values returns all status values."""
        all_values = UserStatus.get_all_values()
        assert len(all_values) == 3
        assert "active" in all_values
        assert "suspended" in all_values
        assert "deactivated" in all_values

    def test_string_inheritance(self):
        """Test that UserStatus inherits from str."""
        assert isinstance(UserStatus.ACTIVE, str)
        assert isinstance(UserStatus.SUSPENDED, str)
        assert isinstance(UserStatus.DEACTIVATED, str)

    def test_enum_comparison(self):
        """Test enum value comparison."""
        assert UserStatus.ACTIVE == "active"
        assert UserStatus.ACTIVE != "suspended"
        assert UserStatus.ACTIVE.value == "active"
