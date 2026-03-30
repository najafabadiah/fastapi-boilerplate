"""
Domain layer exceptions for business logic errors.

These exceptions represent business rule violations and domain-specific errors.
They should be raised from the domain/service layer and transformed to API errors
at the API/controller layer.

Key Principles:
- Domain exceptions are independent of HTTP and API concerns
- They focus on business meaning, not technical implementation
- They should be caught and transformed at the API layer
"""

from typing import Any


class DomainException(Exception):
    """
    Base exception for all domain-level errors.

    Domain exceptions represent violations of business rules or invariants.
    They should NOT contain HTTP status codes or API-specific information.

    Args:
        message: Business-friendly error message.
        code: Optional machine-readable error code.
        context: Optional additional context about the error.
    """

    def __init__(
        self, message: str, code: str | None = None, context: dict[str, Any] | None = None
    ) -> None:
        """
        Initialize domain exception.

        Args:
            message: Business-friendly error message.
            error_code: Optional machine-readable error code.
        """
        super().__init__(message)
        self.message = message
        self.code = code or self.__class__.__name__
        self.context = context or {}


# ========================================
# Business Rule Violations
# ========================================


class BusinessRuleViolationError(DomainException):
    """Raised when a business rule is violated."""

    def __init__(
        self,
        message: str,
        code: str = "BUSINESS_RULE_VIOLATION",
        rule_name: str | None = None,
    ) -> None:
        """
        Initialize business rule violation.

        Args:
            message: Description of the rule violation.
            code: Machine-readable error code.
            rule_name: Name of the violated rule.
        """
        super().__init__(
            message,
            code=code,
            context={
                "rule_name": rule_name,
            },
        )


class InvariantViolationError(DomainException):
    """Raised when a domain invariant is violated."""

    def __init__(self, message: str, invariant_name: str | None = None) -> None:
        """
        Initialize invariant violation error.

        Args:
            message: Description of the invariant violation.
            invariant_name: Name of the violated invariant.
        """
        super().__init__(
            message,
            "INVARIANT_VIOLATION",
            context={
                "invariant_name": invariant_name,
            },
        )


class InvalidStateTransitionError(BusinessRuleViolationError):
    """Raised when attempting an invalid state transition."""

    def __init__(
        self, current_state: str, attempted_state: str, entity_type: str = "Entity"
    ) -> None:
        """
        Initialize invalid state transition error.

        Args:
            current_state: Current state of the entity.
            attempted_state: State transition that was attempted.
            entity_type: Type of entity undergoing transition.
        """
        msg = f"{entity_type} cannot transition from '{current_state}' " f"to '{attempted_state}'"
        super().__init__(
            msg,
            code="INVALID_STATE_TRANSITION",
            rule_name="state_transition",
        )
        self.context.update(
            {
                "current_state": current_state,
                "attempted_state": attempted_state,
                "entity_type": entity_type,
            }
        )


# ========================================
# Entity and Resource Errors
# ========================================


class ResourceNotFoundError(DomainException):
    """Raised when a required resource is not found."""

    def __init__(
        self,
        message: str,
        code: str = "RESOURCE_NOT_FOUND",
        resource_type: str | None = None,
        resource_id: str | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize resource not found error.

        Args:
            message: Human-readable error message.
            code: Machine-readable error code.
            resource_type: Type of resource (e.g., 'User').
            resource_id: ID of the resource.
            **kwargs: Additional context.
        """
        super().__init__(
            message,
            code=code,
            context={
                "resource_type": resource_type,
                "resource_id": resource_id,
                **kwargs,
            },
        )


class ResourceAlreadyExistsError(DomainException):
    """Raised when attempting to create a resource that already exists."""

    def __init__(
        self,
        message: str,
        code: str = "RESOURCE_ALREADY_EXISTS",
        resource_type: str | None = None,
        identifier: str | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize resource already exists error.

        Args:
            message: Human-readable error message.
            code: Machine-readable error code.
            resource_type: Type of resource (e.g., 'User').
            identifier: Identifier that conflicts (e.g., email).
            **kwargs: Additional context.
        """
        super().__init__(
            message,
            code=code,
            context={
                "resource_type": resource_type,
                "identifier": identifier,
                **kwargs,
            },
        )


class ResourceConflictError(DomainException):
    """Raised when a resource conflict occurs."""

    pass


class InvalidEntityError(DomainException):
    """Raised when an entity is in an invalid state."""

    def __init__(self, entity_type: str, reason: str) -> None:
        """
        Initialize invalid entity error.

        Args:
            entity_type: Type of entity.
            reason: Reason why the entity is invalid.
        """
        msg = f"Invalid {entity_type}: {reason}"
        super().__init__(
            msg,
            "INVALID_ENTITY",
            context={
                "entity_type": entity_type,
                "reason": reason,
            },
        )


# ============================================================================
# Validation Errors
# ============================================================================


class ValidationError(DomainException):
    """Raised when domain validation fails."""

    def __init__(
        self,
        message: str,
        field: str | None = None,
        value: Any = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize validation error.

        Args:
            message: Human-readable error message.
            field: Field that failed validation.
            value: Invalid value (will be redacted if sensitive).
            **kwargs: Additional context.
        """
        super().__init__(
            message,
            context={"field": field, "value": value, **kwargs},
        )


class InvalidEmailError(ValidationError):
    """Raised when email format is invalid."""

    pass


class InvalidPhoneNumberError(ValidationError):
    """Raised when phone number format is invalid."""

    pass


class InvalidLocationError(ValidationError):
    """Raised when location coordinates are invalid."""

    pass


# ============================================================================
# Authorization & Permission Errors
# ============================================================================


class DomainAuthorizationError(DomainException):
    """Raised when domain-level authorization fails."""

    pass


class InsufficientPermissionsError(DomainAuthorizationError):
    """Raised when user lacks required permissions."""

    def __init__(
        self,
        message: str,
        required_permission: str | None = None,
        user_id: str | None = None,
        resource: str | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize insufficient permissions error.

        Args:
            message: Human-readable error message.
            required_permission: Permission that is required.
            user_id: User attempting the action.
            **kwargs: Additional context.
        """
        msg = message if message else f"User {user_id} lacks permission '{required_permission}'"
        if resource and not message:
            msg += f" for resource '{resource}'"

        super().__init__(
            msg,
            "INSUFFICIENT_PERMISSIONS",
            context={
                "required_permission": required_permission,
                "user_id": user_id,
                "resource": resource,
                **kwargs,
            },
        )


# ========================================
# External Integration Errors
# ========================================


class ExternalServiceError(DomainException):
    """Raised when an external service fails."""

    def __init__(self, service_name: str, operation: str, reason: str | None = None) -> None:
        """
        Initialize external service error.

        Args:
            service_name: Name of the external service.
            operation: Operation that failed.
            reason: Optional reason for failure.
        """
        msg = f"{service_name} failed during '{operation}'"
        if reason:
            msg += f": {reason}"
        super().__init__(
            msg,
            "EXTERNAL_SERVICE_ERROR",
            context={
                "service_name": service_name,
                "operation": operation,
                "reason": reason,
            },
        )


class ExternalServiceTimeoutError(ExternalServiceError):
    """Raised when an external service times out."""

    def __init__(self, service_name: str, operation: str, timeout_seconds: float) -> None:
        """
        Initialize external service timeout error.

        Args:
            service_name: Name of the external service.
            operation: Operation that timed out.
            timeout_seconds: Timeout duration in seconds.
        """
        reason = f"{service_name} timed out after {timeout_seconds}s during '{operation}'"
        super().__init__(
            service_name,
            operation,
            reason,
        )
        self.context["timeout_seconds"] = timeout_seconds
