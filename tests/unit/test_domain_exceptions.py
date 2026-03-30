"""Unit tests for domain exceptions (DE-01 through DE-64)."""

import pytest

from app.domain.exceptions import (
    BusinessRuleViolationError,
    DomainException,
    ExternalServiceError,
    ExternalServiceTimeoutError,
    InsufficientPermissionsError,
    InvalidEmailError,
    InvalidEntityError,
    InvalidLocationError,
    InvalidPhoneNumberError,
    InvalidStateTransitionError,
    InvariantViolationError,
    ResourceAlreadyExistsError,
    ResourceConflictError,
    ResourceNotFoundError,
    ValidationError,
)


class TestDomainException:
    """Tests for base DomainException."""

    def test_basic_construction(self):
        """DE-01: DomainException stores message and code."""
        exc = DomainException("something failed", "MY_CODE")
        assert exc.message == "something failed"
        assert exc.code == "MY_CODE"

    def test_context_dict(self):
        """DE-02: DomainException stores context dict."""
        ctx = {"key": "value", "number": 42}
        exc = DomainException("msg", "CODE", context=ctx)
        assert exc.context == ctx

    def test_str_returns_message(self):
        """DE-03: str(exception) returns the message."""
        exc = DomainException("human readable error")
        assert str(exc) == "human readable error"

    def test_default_code_is_class_name(self):
        """DE-01 variant: code defaults to class name if not provided."""
        exc = DomainException("msg")
        assert exc.code == "DomainException"

    def test_default_context_is_empty_dict(self):
        """DE-02 variant: context defaults to empty dict."""
        exc = DomainException("msg")
        assert exc.context == {}

    def test_is_exception_subclass(self):
        """DomainException inherits from Exception."""
        exc = DomainException("msg")
        assert isinstance(exc, Exception)


class TestResourceExceptions:
    """Tests for resource-related exceptions (DE-10 through DE-12)."""

    def test_resource_not_found_attributes(self):
        """DE-10: ResourceNotFoundError stores resource_type and resource_id."""
        exc = ResourceNotFoundError(
            "User not found",
            code="USER_NOT_FOUND",
            resource_type="User",
            resource_id="abc-123",
        )
        assert exc.message == "User not found"
        assert exc.code == "USER_NOT_FOUND"
        assert exc.context["resource_type"] == "User"
        assert exc.context["resource_id"] == "abc-123"

    def test_resource_already_exists_attributes(self):
        """DE-11: ResourceAlreadyExistsError stores resource_type and identifier."""
        exc = ResourceAlreadyExistsError(
            "Slug taken",
            code="SLUG_ALREADY_EXISTS",
            resource_type="Organization",
            identifier="my-org",
        )
        assert exc.context["resource_type"] == "Organization"
        assert exc.context["identifier"] == "my-org"

    def test_resource_conflict_error(self):
        """DE-12: ResourceConflictError stores message."""
        exc = ResourceConflictError("conflict occurred")
        assert exc.message == "conflict occurred"
        assert isinstance(exc, DomainException)

    def test_resource_not_found_inherits_domain(self):
        """ResourceNotFoundError is a DomainException."""
        exc = ResourceNotFoundError("not found")
        assert isinstance(exc, DomainException)

    def test_resource_already_exists_inherits_domain(self):
        """ResourceAlreadyExistsError is a DomainException."""
        exc = ResourceAlreadyExistsError("exists")
        assert isinstance(exc, DomainException)


class TestBusinessRuleExceptions:
    """Tests for business rule exceptions (DE-20 through DE-23)."""

    def test_invariant_violation(self):
        """DE-21: InvariantViolationError stores invariant_name."""
        exc = InvariantViolationError("invariant broken", invariant_name="positive_balance")
        assert exc.code == "INVARIANT_VIOLATION"
        assert exc.context["invariant_name"] == "positive_balance"

    def test_invalid_state_transition_message(self):
        """DE-22: InvalidStateTransitionError builds message from states and entity type."""
        exc = InvalidStateTransitionError("active", "active", "Organization")
        assert "Organization" in exc.message
        assert "'active'" in exc.message
        assert exc.code == "INVALID_STATE_TRANSITION"
        assert exc.context["current_state"] == "active"
        assert exc.context["attempted_state"] == "active"
        assert exc.context["entity_type"] == "Organization"

    def test_invalid_entity_error(self):
        """DE-23: InvalidEntityError stores entity_type and reason."""
        exc = InvalidEntityError("User", "email is empty")
        assert "User" in exc.message
        assert "email is empty" in exc.message
        assert exc.code == "INVALID_ENTITY"
        assert exc.context["entity_type"] == "User"
        assert exc.context["reason"] == "email is empty"

    def test_invalid_state_transition_inherits_business_rule(self):
        """InvalidStateTransitionError is a BusinessRuleViolationError."""
        exc = InvalidStateTransitionError("a", "b")
        assert isinstance(exc, BusinessRuleViolationError)
        assert isinstance(exc, DomainException)


class TestAuthorizationExceptions:
    """Tests for authorization exceptions (DE-30 through DE-32)."""

    def test_insufficient_permissions(self):
        """DE-30: InsufficientPermissionsError stores permission and user_id."""
        exc = InsufficientPermissionsError(
            "Access denied",
            required_permission="org:read",
            user_id="user-123",
            resource="org-456",
        )
        assert exc.code == "INSUFFICIENT_PERMISSIONS"
        assert exc.context["required_permission"] == "org:read"
        assert exc.context["user_id"] == "user-123"
        assert exc.context["resource"] == "org-456"


class TestExternalServiceExceptions:
    """Tests for external service exceptions (DE-40 through DE-44)."""

    def test_external_service_error(self):
        """DE-40: ExternalServiceError stores service_name, operation, reason."""
        exc = ExternalServiceError("firebase", "auth", "timeout")
        assert exc.code == "EXTERNAL_SERVICE_ERROR"
        assert exc.context["service_name"] == "firebase"
        assert exc.context["operation"] == "auth"
        assert exc.context["reason"] == "timeout"
        assert "firebase" in exc.message
        assert "auth" in exc.message

    def test_external_service_error_without_reason(self):
        """ExternalServiceError message format without reason."""
        exc = ExternalServiceError("gcs", "upload")
        assert "gcs" in exc.message
        assert "upload" in exc.message

    def test_external_service_timeout_error(self):
        """DE-41: ExternalServiceTimeoutError stores timeout_seconds."""
        exc = ExternalServiceTimeoutError("gcs", "upload", 30.0)
        assert isinstance(exc, ExternalServiceError)
        assert "30.0s" in exc.message


class TestValidationExceptions:
    """Tests for validation exceptions (DE-50 through DE-53)."""

    def test_validation_error(self):
        """DE-50: ValidationError stores field and value."""
        exc = ValidationError("Invalid email", field="email", value="bad@")
        assert exc.context["field"] == "email"
        assert exc.context["value"] == "bad@"

    def test_invalid_email_error_inherits(self):
        """DE-51: InvalidEmailError inherits from ValidationError."""
        exc = InvalidEmailError("bad email", field="email")
        assert isinstance(exc, ValidationError)
        assert isinstance(exc, DomainException)

    def test_invalid_phone_error_inherits(self):
        """DE-52: InvalidPhoneNumberError inherits from ValidationError."""
        exc = InvalidPhoneNumberError("bad phone", field="phone")
        assert isinstance(exc, ValidationError)

    def test_invalid_location_error_inherits(self):
        """DE-53: InvalidLocationError inherits from ValidationError."""
        exc = InvalidLocationError("bad coords", field="location")
        assert isinstance(exc, ValidationError)
