"""Unit tests for API error classes."""

import pytest

from app.api.errors import (
    APIError,
    BadRequestError,
    ConflictError,
    ErrorCategory,
    ErrorSeverity,
    ForbiddenError,
    GatewayTimeoutError,
    InternalServerError,
    NotFoundError,
    ServiceUnavailableError,
    TooManyRequestsError,
    UnauthorizedError,
    UnprocessableEntityError,
)


class TestErrorSeverityEnum:
    """Tests for ErrorSeverity enum values."""

    def test_severity_values(self):
        """ErrorSeverity has LOW, MEDIUM, HIGH, CRITICAL."""
        assert ErrorSeverity.LOW == "low"
        assert ErrorSeverity.MEDIUM == "medium"
        assert ErrorSeverity.HIGH == "high"
        assert ErrorSeverity.CRITICAL == "critical"

    def test_severity_is_str_enum(self):
        """ErrorSeverity values can be used as strings."""
        assert isinstance(ErrorSeverity.LOW, str)


class TestErrorCategoryEnum:
    """Tests for ErrorCategory enum values."""

    def test_category_values(self):
        """ErrorCategory has all expected members."""
        expected = {
            "validation", "authentication", "authorization", "not_found",
            "conflict", "business_logic", "rate_limit", "external_service",
            "database", "system",
        }
        actual = {c.value for c in ErrorCategory}
        assert actual == expected


class TestAPIErrorBase:
    """Tests for base APIError class."""

    def test_default_construction(self):
        """APIError stores all base attributes."""
        err = APIError(message="test error", code="TEST_CODE")
        assert err.message == "test error"
        assert err.code == "TEST_CODE"
        assert err.status_code == 400
        assert err.details == []
        assert err.category == ErrorCategory.SYSTEM
        assert err.severity == ErrorSeverity.MEDIUM
        assert err.context == {}
        assert err.user_message == "test error"
        assert err.retry_after is None
        assert err.recoverable is False

    def test_custom_user_message(self):
        """APIError user_message overrides message when provided."""
        err = APIError(message="technical", code="X", user_message="friendly")
        assert err.user_message == "friendly"
        assert err.message == "technical"

    def test_to_dict_production_mode(self):
        """APIError.to_dict(debug=False) hides details and context."""
        err = APIError(
            message="technical",
            code="TEST",
            user_message="friendly",
            details=[{"field": "name"}],
            context={"internal": "data"},
        )
        d = err.to_dict(debug=False)
        assert d["code"] == "TEST"
        assert d["message"] == "friendly"
        assert "details" not in d
        assert "context" not in d

    def test_to_dict_debug_mode(self):
        """APIError.to_dict(debug=True) includes details and context."""
        err = APIError(
            message="technical",
            code="TEST",
            details=[{"field": "name"}],
            context={"internal": "data"},
        )
        d = err.to_dict(debug=True)
        assert d["details"] == [{"field": "name"}]
        assert d["context"] == {"internal": "data"}
        assert d["message"] == "technical"  # shows technical message in debug

    def test_to_dict_includes_retry_after(self):
        """APIError.to_dict includes retry_after when set."""
        err = APIError(message="m", code="C", retry_after=30)
        d = err.to_dict()
        assert d["retry_after"] == 30

    def test_is_exception(self):
        """APIError inherits from Exception."""
        err = APIError(message="m", code="C")
        assert isinstance(err, Exception)


class TestBadRequestError:
    """Tests for 400 BadRequestError."""

    def test_defaults(self):
        """BadRequestError has correct defaults."""
        err = BadRequestError()
        assert err.status_code == 400
        assert err.code == "BAD_REQUEST"
        assert err.category == ErrorCategory.VALIDATION
        assert err.severity == ErrorSeverity.LOW

    def test_custom_message_and_code(self):
        """BadRequestError accepts custom message and code."""
        err = BadRequestError(message="invalid json", code="INVALID_JSON")
        assert err.message == "invalid json"
        assert err.code == "INVALID_JSON"


class TestUnauthorizedError:
    """Tests for 401 UnauthorizedError."""

    def test_defaults(self):
        """UnauthorizedError has correct defaults."""
        err = UnauthorizedError()
        assert err.status_code == 401
        assert err.code == "UNAUTHORIZED"
        assert err.category == ErrorCategory.AUTHENTICATION
        assert err.severity == ErrorSeverity.MEDIUM
        assert "log in" in err.user_message.lower()


class TestForbiddenError:
    """Tests for 403 ForbiddenError."""

    def test_defaults(self):
        """ForbiddenError has correct defaults."""
        err = ForbiddenError()
        assert err.status_code == 403
        assert err.code == "INSUFFICIENT_PERMISSIONS"
        assert err.category == ErrorCategory.AUTHORIZATION


class TestNotFoundError:
    """Tests for 404 NotFoundError."""

    def test_defaults(self):
        """NotFoundError has correct defaults."""
        err = NotFoundError()
        assert err.status_code == 404
        assert err.code == "NOT_FOUND"
        assert err.category == ErrorCategory.NOT_FOUND
        assert err.severity == ErrorSeverity.LOW


class TestConflictError:
    """Tests for 409 ConflictError."""

    def test_defaults(self):
        """ConflictError has correct defaults."""
        err = ConflictError()
        assert err.status_code == 409
        assert err.code == "CONFLICT"
        assert err.category == ErrorCategory.CONFLICT


class TestUnprocessableEntityError:
    """Tests for 422 UnprocessableEntityError."""

    def test_defaults(self):
        """UnprocessableEntityError has correct defaults."""
        err = UnprocessableEntityError()
        assert err.status_code == 422
        assert err.code == "UNPROCESSABLE_ENTITY"
        assert err.category == ErrorCategory.BUSINESS_LOGIC


class TestTooManyRequestsError:
    """Tests for 429 TooManyRequestsError."""

    def test_defaults(self):
        """TooManyRequestsError has correct defaults with retry_after."""
        err = TooManyRequestsError()
        assert err.status_code == 429
        assert err.code == "RATE_LIMIT_EXCEEDED"
        assert err.retry_after == 60
        assert "60" in err.user_message

    def test_custom_retry_after(self):
        """TooManyRequestsError accepts custom retry_after."""
        err = TooManyRequestsError(retry_after=120)
        assert err.retry_after == 120
        assert "120" in err.user_message


class TestInternalServerError:
    """Tests for 500 InternalServerError."""

    def test_defaults(self):
        """InternalServerError has correct defaults."""
        err = InternalServerError()
        assert err.status_code == 500
        assert err.code == "INTERNAL_SERVER_ERROR"
        assert err.category == ErrorCategory.SYSTEM
        assert err.severity == ErrorSeverity.HIGH
        assert "unexpected" in err.user_message.lower()


class TestServiceUnavailableError:
    """Tests for 503 ServiceUnavailableError."""

    def test_defaults(self):
        """ServiceUnavailableError has correct defaults."""
        err = ServiceUnavailableError()
        assert err.status_code == 503
        assert err.code == "SERVICE_UNAVAILABLE"
        assert err.retry_after == 30
        assert err.recoverable is True


class TestGatewayTimeoutError:
    """Tests for 504 GatewayTimeoutError."""

    def test_defaults(self):
        """GatewayTimeoutError has correct defaults."""
        err = GatewayTimeoutError()
        assert err.status_code == 504
        assert err.code == "GATEWAY_TIMEOUT"
        assert err.category == ErrorCategory.EXTERNAL_SERVICE
        assert err.recoverable is True
