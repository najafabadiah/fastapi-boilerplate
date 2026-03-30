"""Unit tests for EmailAddress value object."""

import pytest

from app.domain.value_objects import EmailAddress


class TestEmailAddress:
    """Test cases for EmailAddress value object."""

    def test_create_email_with_valid_address(self):
        """Test creating an email with a valid address."""
        email = EmailAddress("user@example.com")
        assert email.value == "user@example.com"

    def test_email_is_immutable(self):
        """Test that EmailAddress is immutable."""
        email = EmailAddress("user@example.com")
        
        with pytest.raises(Exception):  # dataclass frozen raises FrozenInstanceError
            email.value = "other@example.com"

    def test_empty_email_raises_error(self):
        """Test that empty email raises ValueError."""
        with pytest.raises(ValueError, match="Email address cannot be empty"):
            EmailAddress("")

    def test_email_too_long_raises_error(self):
        """Test that email longer than 254 characters raises ValueError."""
        long_email = "a" * 250 + "@example.com"  # > 254 chars
        
        with pytest.raises(ValueError, match="Email address is too long"):
            EmailAddress(long_email)

    def test_invalid_email_format_no_at_sign(self):
        """Test that email without @ raises ValueError."""
        with pytest.raises(ValueError, match="Invalid email address format"):
            EmailAddress("userexample.com")

    def test_invalid_email_format_multiple_at_signs(self):
        """Test that email with multiple @ raises ValueError."""
        with pytest.raises(ValueError, match="Invalid email address format"):
            EmailAddress("user@@example.com")

    def test_invalid_email_format_no_domain(self):
        """Test that email without domain raises ValueError."""
        with pytest.raises(ValueError, match="Invalid email address format"):
            EmailAddress("user@")

    def test_invalid_email_format_no_local_part(self):
        """Test that email without local part raises ValueError."""
        with pytest.raises(ValueError, match="Invalid email address format"):
            EmailAddress("@example.com")

    def test_valid_email_formats(self):
        """Test various valid email formats."""
        valid_emails = [
            "user@example.com",
            "user.name@example.com",
            "user+tag@example.com",
            "user_name@example.com",
            "user123@example.com",
            "user@subdomain.example.com",
            "user@example.co.uk",
            "first.last@example.com",
            "user!#$%&'*+/=?^_`{|}~@example.com",  # Special chars allowed in local part
        ]
        
        for email_str in valid_emails:
            email = EmailAddress(email_str)
            assert email.value == email_str

    def test_domain_property(self):
        """Test domain property returns correct domain."""
        email = EmailAddress("user@example.com")
        assert email.domain == "example.com"
        
        email_subdomain = EmailAddress("user@mail.example.com")
        assert email_subdomain.domain == "mail.example.com"

    def test_local_part_property(self):
        """Test local_part property returns correct local part."""
        email = EmailAddress("user@example.com")
        assert email.local_part == "user"
        
        email_with_dot = EmailAddress("user.name@example.com")
        assert email_with_dot.local_part == "user.name"

    def test_is_from_domain_case_insensitive(self):
        """Test is_from_domain checks domain case-insensitively."""
        email = EmailAddress("user@example.com")
        
        assert email.is_from_domain("example.com") is True
        assert email.is_from_domain("EXAMPLE.COM") is True
        assert email.is_from_domain("Example.Com") is True

    def test_is_from_domain_with_different_domain(self):
        """Test is_from_domain returns False for different domains."""
        email = EmailAddress("user@example.com")
        
        assert email.is_from_domain("other.com") is False
        assert email.is_from_domain("example.org") is False

    def test_is_from_domain_with_subdomain(self):
        """Test is_from_domain with subdomains."""
        email = EmailAddress("user@mail.example.com")
        
        assert email.is_from_domain("mail.example.com") is True
        assert email.is_from_domain("example.com") is False  # Exact match required

    def test_string_representation(self):
        """Test string representation of EmailAddress."""
        email = EmailAddress("user@example.com")
        assert str(email) == "user@example.com"

    def test_repr_representation(self):
        """Test repr representation of EmailAddress."""
        email = EmailAddress("user@example.com")
        repr_str = repr(email)
        
        assert "EmailAddress" in repr_str
        assert "user@example.com" in repr_str

    def test_equality_comparison(self):
        """Test equality comparison between email addresses."""
        email1 = EmailAddress("user@example.com")
        email2 = EmailAddress("user@example.com")
        email3 = EmailAddress("other@example.com")
        
        assert email1 == email2
        assert email1 != email3

    def test_hash_for_set_usage(self):
        """Test that EmailAddress can be used in sets (hashable)."""
        email1 = EmailAddress("user@example.com")
        email2 = EmailAddress("user@example.com")
        email3 = EmailAddress("other@example.com")
        
        email_set = {email1, email2, email3}
        
        # email1 and email2 are the same, so set should have 2 unique items
        assert len(email_set) == 2
