"""Email address value object."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class EmailAddress:
    """
    Immutable value object representing a validated email address.

    This ensures that email addresses are always in a valid format
    throughout the application.
    """

    value: str

    # Email regex pattern (RFC 5322 simplified)
    EMAIL_PATTERN = re.compile(
        r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}"
        r"[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$"
    )

    def __post_init__(self) -> None:
        """
        Validate email address format.

        Raises:
            ValueError: If email format is invalid.
        """
        if not self.value:
            msg = "Email address cannot be empty"
            raise ValueError(msg)

        if len(self.value) > 254:
            msg = "Email address is too long (max 254 characters)"
            raise ValueError(msg)

        if not self.EMAIL_PATTERN.match(self.value):
            msg = f"Invalid email address format: {self.value}"
            raise ValueError(msg)

    @property
    def domain(self) -> str:
        """
        Get the domain part of the email address.

        Returns:
            The domain portion of the email (after @).
        """
        return self.value.split("@")[1]

    @property
    def local_part(self) -> str:
        """
        Get the local part of the email address.

        Returns:
            The local portion of the email (before @).
        """
        return self.value.split("@")[0]

    def is_from_domain(self, domain: str) -> bool:
        """
        Check if email is from a specific domain.

        Args:
            domain: Domain to check (e.g., 'example.com').

        Returns:
            `True` if email is from the domain, `False` otherwise.
        """
        return self.domain.lower() == domain.lower()

    def __str__(self) -> str:
        """
        String representation of email address.

        Returns:
            The email address value.
        """
        return self.value

    def __repr__(self) -> str:
        """
        Developer-friendly representation.

        Returns:
            String representation for debugging.
        """
        return f"EmailAddress('{self.value}')"
