"""User status enumeration."""

from enum import Enum


class UserStatus(str, Enum):
    """
    User account status enumeration.

    Valid status values for user accounts in the system.
    """

    ACTIVE = "active"
    """User account is active and fully functional."""

    SUSPENDED = "suspended"
    """User account is temporarily suspended by an administrator."""

    DEACTIVATED = "deactivated"
    """User account is deactivated (either by user or administrator)."""

    @classmethod
    def is_valid(cls, status: str) -> bool:
        """
        Check if a status value is valid.

        Args:
            status: The status string to validate.

        Returns:
            `True` if the status is valid, `False` otherwise.
        """
        return status in cls._value2member_map_

    @classmethod
    def get_all_values(cls) -> list[str]:
        """
        Get all valid status values.

        Returns:
            List of all valid status string values.
        """
        return [status.value for status in cls]
