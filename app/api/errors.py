"""API error definitions."""

from enum import Enum
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)


class ErrorSeverity(str, Enum):
    """Error severity levels for monitoring and alerting."""

    LOW = "low"  # Expected errors (validation, not found)
    MEDIUM = "medium"  # Business logic errors (permissions, conflicts)
    HIGH = "high"  # System errors (database failures, external service errors)
    CRITICAL = "critical"  # Critical failures (data corruption, security breaches)


class ErrorCategory(str, Enum):
    """Error categories for better organization and metrics."""

    VALIDATION = "validation"  # Input validation errors
    AUTHENTICATION = "authentication"  # Auth-related errors
    AUTHORIZATION = "authorization"  # Permission-related errors
    NOT_FOUND = "not_found"  # Resource not found
    CONFLICT = "conflict"  # Resource conflicts
    BUSINESS_LOGIC = "business_logic"  # Business rule violations
    RATE_LIMIT = "rate_limit"  # Rate limiting errors
    EXTERNAL_SERVICE = "external_service"  # External service failures
    DATABASE = "database"  # Database errors
    SYSTEM = "system"  # General system errors


class APIError(Exception):
    """Base API error class."""

    def __init__(
        self,
        message: str,
        code: str,
        status_code: int = 400,
        details: list[dict[str, Any]] | None = None,
        category: ErrorCategory = ErrorCategory.SYSTEM,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        context: dict[str, Any] | None = None,
        user_message: str | None = None,
        retry_after: int | None = None,
        recoverable: bool = False,
    ) -> None:
        """
        Initialize API error with enhanced metadata.

        Args:
            message: Technical error message (for logs and development).
            code: Machine-readable error code (e.g., "USER_NOT_FOUND").
            status_code: HTTP status code (e.g., 404).
            details: Additional error details (only shown in development).
            category: Error category for metrics and filtering.
            severity: Error severity for alerting.
            context: Additional context for debugging (never shown to users).
            user_message: User-friendly message (if different from technical message).
            retry_after: Seconds until retry is allowed (for rate limiting).
            recoverable: Whether the error is recoverable with retry.
        """
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or []
        self.category = category
        self.severity = severity
        self.context = context or {}
        self.user_message = user_message or message
        self.retry_after = retry_after
        self.recoverable = recoverable

    def to_dict(self, debug: bool = False) -> dict[str, Any]:
        """
        Convert error to dictionary representation.

        Args:
            debug: Whether to include debug information.

        Returns:
            Dictionary representation of the error.
        """
        error_dict: dict[str, Any] = {
            "code": self.code,
            "message": self.user_message if not debug else self.message,
            "category": self.category.value,
        }

        # Add details in debug mode
        if debug and self.details:
            error_dict["details"] = self.details

        # Add debug context in development
        if debug and self.context:
            error_dict["context"] = self.context

        # Add retry_after for rate limit errors
        if self.retry_after is not None:
            error_dict["retry_after"] = self.retry_after

        return error_dict


# ============================================================================
# 4xx Client Errors
# ============================================================================


class BadRequestError(APIError):
    """
    400 Bad Request error.

    Use when: Request is malformed or contains invalid data.
    Example: Invalid JSON, missing required fields, type mismatch.
    """

    def __init__(
        self,
        message: str = "Bad request",
        code: str = "BAD_REQUEST",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize bad request error."""
        super().__init__(
            message=message,
            code=code,
            status_code=400,
            details=details,
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.LOW,
            **kwargs,
        )


class UnauthorizedError(APIError):
    """
    401 Unauthorized error.

    Use when: Authentication is required but missing or invalid.
    Example: Missing auth token, invalid token, expired token.
    """

    def __init__(
        self,
        message: str = "Authentication required",
        code: str = "UNAUTHORIZED",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize unauthorized error."""
        super().__init__(
            message=message,
            code=code,
            status_code=401,
            details=details,
            category=ErrorCategory.AUTHENTICATION,
            severity=ErrorSeverity.MEDIUM,
            user_message="Authentication required. Please log in.",
            **kwargs,
        )


class ForbiddenError(APIError):
    """
    403 Forbidden error.

    Use when: User is authenticated but lacks permission.
    Example: Insufficient permissions, trying to access another org's resources.
    """

    def __init__(
        self,
        message: str = "You do not have permission to perform this action",
        code: str = "INSUFFICIENT_PERMISSIONS",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize forbidden error."""
        super().__init__(
            message=message,
            code=code,
            status_code=403,
            details=details,
            category=ErrorCategory.AUTHORIZATION,
            severity=ErrorSeverity.MEDIUM,
            user_message="You do not have permission to perform this action.",
            **kwargs,
        )


class NotFoundError(APIError):
    """
    404 Not Found error.

    Use when: Requested resource does not exist.
    Example: User not found, invalid ID.
    """

    def __init__(
        self,
        message: str = "Resource not found",
        code: str = "NOT_FOUND",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize not found error."""
        super().__init__(
            message=message,
            code=code,
            status_code=404,
            details=details,
            category=ErrorCategory.NOT_FOUND,
            severity=ErrorSeverity.LOW,
            user_message="The requested resource was not found.",
            **kwargs,
        )


class ConflictError(APIError):
    """
    409 Conflict error.

    Use when: Request conflicts with current state.
    Example: Email already exists.
    """

    def __init__(
        self,
        message: str = "Resource conflict",
        code: str = "CONFLICT",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize conflict error."""
        super().__init__(
            message=message,
            code=code,
            status_code=409,
            details=details,
            category=ErrorCategory.CONFLICT,
            severity=ErrorSeverity.MEDIUM,
            **kwargs,
        )


class UnprocessableEntityError(APIError):
    """
    422 Unprocessable Entity error.

    Use when: Request is valid but cannot be processed due to business rules.
    """

    def __init__(
        self,
        message: str = "Unprocessable entity",
        code: str = "UNPROCESSABLE_ENTITY",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize unprocessable entity error."""
        super().__init__(
            message=message,
            code=code,
            status_code=422,
            details=details,
            category=ErrorCategory.BUSINESS_LOGIC,
            severity=ErrorSeverity.MEDIUM,
            **kwargs,
        )


class TooManyRequestsError(APIError):
    """
    429 Too Many Requests error.

    Use when: Rate limit exceeded.
    Example: Too many login attempts, API rate limit reached.
    """

    def __init__(
        self,
        message: str = "Too many requests",
        code: str = "RATE_LIMIT_EXCEEDED",
        retry_after: int = 60,
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize too many requests error.

        Args:
            message: Error message.
            code: Error code.
            retry_after: Seconds until retry is allowed.
            details: Additional details.
            **kwargs: Additional context.
        """
        super().__init__(
            message=message,
            code=code,
            status_code=429,
            details=details,
            category=ErrorCategory.RATE_LIMIT,
            severity=ErrorSeverity.MEDIUM,
            retry_after=retry_after,
            user_message=f"Too many requests. Please try again in {retry_after} seconds.",
            **kwargs,
        )


# ============================================================================
# 5xx Server Errors
# ============================================================================


class InternalServerError(APIError):
    """
    500 Internal Server Error.

    Use when: Unexpected server error occurs.
    Example: Uncaught exceptions, programming errors.
    """

    def __init__(
        self,
        message: str = "Internal server error",
        code: str = "INTERNAL_SERVER_ERROR",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize internal server error."""
        super().__init__(
            message=message,
            code=code,
            status_code=500,
            details=details,
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.HIGH,
            user_message="An unexpected error occurred. Please try again later.",
            **kwargs,
        )


class ServiceUnavailableError(APIError):
    """
    503 Service Unavailable error.

    Use when: Service is temporarily unavailable.
    Example: Database down, external service timeout, maintenance mode.
    """

    def __init__(
        self,
        message: str = "Service temporarily unavailable",
        code: str = "SERVICE_UNAVAILABLE",
        retry_after: int = 30,
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize service unavailable error."""
        super().__init__(
            message=message,
            code=code,
            status_code=503,
            details=details,
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.HIGH,
            retry_after=retry_after,
            recoverable=True,
            user_message="Service is temporarily unavailable. Please try again later.",
            **kwargs,
        )


class GatewayTimeoutError(APIError):
    """
    504 Gateway Timeout error.

    Use when: External service request times out.
    Example: Firebase timeout, GCS timeout, Pub/Sub timeout.
    """

    def __init__(
        self,
        message: str = "Gateway timeout",
        code: str = "GATEWAY_TIMEOUT",
        details: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize gateway timeout error."""
        super().__init__(
            message=message,
            code=code,
            status_code=504,
            details=details,
            category=ErrorCategory.EXTERNAL_SERVICE,
            severity=ErrorSeverity.HIGH,
            recoverable=True,
            user_message="Request timed out. Please try again.",
            **kwargs,
        )
