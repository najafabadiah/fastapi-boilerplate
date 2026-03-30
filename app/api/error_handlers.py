"""
Enterprise-grade global error handlers for FastAPI.

This module provides comprehensive error handling with:
- Domain exception to API error transformation
- Structured error responses
- Error tracking and monitoring hooks
- Environment-specific error details
- Request correlation for distributed tracing
"""

import traceback
import uuid
from typing import Any, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.errors import (
    APIError,
    BadRequestError,
    ConflictError,
    ErrorSeverity,
    ForbiddenError,
    InternalServerError,
    NotFoundError,
    UnauthorizedError,
    UnprocessableEntityError,
)
from app.domain.exceptions import (
    BusinessRuleViolationError,
    DomainException,
    ExternalServiceError,
    ExternalServiceTimeoutError,
    InsufficientPermissionsError,
    InvalidEntityError,
    InvalidStateTransitionError,
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
)
from app.utils.logger import get_logger
from app.utils.time_utils import utc_now_iso

logger = get_logger(__name__)

# Type alias for error tracking callbacks
ErrorTrackingCallback = Callable[[Exception, dict[str, Any]], None]

# Global error tracking callbacks (can be set by monitoring services)
_error_tracking_callbacks: list[ErrorTrackingCallback] = []


def register_error_tracking_callback(callback: ErrorTrackingCallback) -> None:
    """
    Register a callback for error tracking (e.g., Sentry, Datadog).

    Args:
        callback: Function that accepts (exception, context) and reports the error.

    Example:
        >>> def sentry_callback(exc: Exception, ctx: dict) -> None:
        ...     sentry_sdk.capture_exception(exc, contexts={"custom": ctx})
        >>> register_error_tracking_callback(sentry_callback)
    """
    _error_tracking_callbacks.append(callback)


def _trigger_error_tracking(exception: Exception, context: dict[str, Any]) -> None:
    """
    Trigger all registered error tracking callbacks.

    Args:
        exception: The exception to report.
        context: Additional context information.
    """
    for callback in _error_tracking_callbacks:
        try:
            callback(exception, context)
        except Exception as e:
            logger.error(
                "error_tracking_callback_failed",
                callback_name=callback.__name__,
                error=str(e),
                exc_info=True,
            )


def _get_request_context(request: Request) -> dict[str, Any]:
    """
    Extract request context for error logging and tracking.

    Args:
        request: FastAPI request object.

    Returns:
        Dictionary containing request metadata.
    """
    return {
        "method": request.method,
        "path": request.url.path,
        "url": str(request.url),
        "remote_addr": request.client.host if request.client else None,
        "user_agent": request.headers.get("User-Agent"),
        "content_type": request.headers.get("Content-Type"),
        "user_id": getattr(request.state, "user_id", None),
    }


def _generate_request_id(request: Request) -> str:
    """
    Generate unique request ID for correlation.

    Args:
        request: FastAPI request object.

    Returns:
        UUID string for request tracking.
    """
    if hasattr(request.state, "request_id"):
        return request.state.request_id

    request_id = request.headers.get("X-Request-ID")
    if request_id:
        return request_id

    return str(uuid.uuid4())


def _build_error_response(
    error_code: str,
    message: str,
    status_code: int,
    request_id: str,
    details: list[dict[str, Any]] | None = None,
    include_debug: bool = False,
    exception: Exception | None = None,
) -> JSONResponse:
    """
    Build standardized error response.

    Args:
        error_code: Machine-readable error code.
        message: Human-readable error message.
        status_code: HTTP status code.
        request_id: Request correlation ID.
        details: Additional error details.
        include_debug: Whether to include debug information.
        exception: Original exception for debug info.

    Returns:
        JSONResponse with structured error body.
    """
    response: dict[str, Any] = {
        "success": False,
        "error": {
            "code": error_code,
            "message": message,
        },
        "meta": {
            "timestamp": utc_now_iso(),
            "request_id": request_id,
        },
    }

    if details:
        response["error"]["details"] = details

    if include_debug and exception:
        response["debug"] = {
            "exception_type": type(exception).__name__,
            "exception_message": str(exception),
            "traceback": traceback.format_exc(),
        }

    return JSONResponse(status_code=status_code, content=response)


# ========================================
# Domain Exception to API Error Mapping
# ========================================


def _map_domain_exception_to_api_error(domain_exc: DomainException) -> APIError:
    """
    Map domain exceptions to appropriate API errors.

    Args:
        domain_exc: Domain exception to map.

    Returns:
        Corresponding API error.
    """
    if isinstance(domain_exc, ResourceNotFoundError):
        return NotFoundError(
            message=domain_exc.message,
            code=domain_exc.code,
            context=domain_exc.context,
        )

    if isinstance(domain_exc, ResourceAlreadyExistsError):
        return ConflictError(
            message=domain_exc.message,
            code=domain_exc.code,
            context=domain_exc.context,
        )

    if isinstance(domain_exc, UnauthorizedError):
        return UnauthorizedError(
            message=domain_exc.message,
            code=domain_exc.code,
            context=domain_exc.context,
        )

    if isinstance(domain_exc, (InsufficientPermissionsError)):
        return ForbiddenError(
            message=domain_exc.message,
            code=domain_exc.code,
            context=domain_exc.context,
        )

    if isinstance(
        domain_exc,
        (
            BusinessRuleViolationError,
            InvalidStateTransitionError,
            InvalidEntityError,
        ),
    ):
        return UnprocessableEntityError(
            message=domain_exc.message,
            code=domain_exc.code,
            context=domain_exc.context,
        )

    if isinstance(domain_exc, (ExternalServiceError, ExternalServiceTimeoutError)):
        return InternalServerError(
            message="Service temporarily unavailable",
            code=domain_exc.code,
            context=domain_exc.context,
        )

    return InternalServerError(
        message="An unexpected error occurred",
        code=domain_exc.code or "INTERNAL_ERROR",
        context=domain_exc.context,
    )


# ========================================
# Error Handler Registration
# ========================================


def register_error_handlers(app: FastAPI) -> None:
    """
    Register all exception handlers with the FastAPI app.

    This function sets up the global error handling hierarchy:
    1. Domain exceptions (business logic errors)
    2. API errors (HTTP-specific errors)
    3. Database errors (SQLAlchemy)
    4. Validation errors (Pydantic/FastAPI)
    5. HTTP exceptions (Starlette)
    6. Generic exceptions (fallback)

    Args:
        app: FastAPI application instance.
    """
    debug = getattr(app, "debug", False)

    @app.exception_handler(DomainException)
    async def handle_domain_exception(request: Request, error: DomainException) -> JSONResponse:
        """Handle domain layer exceptions."""
        request_id = _generate_request_id(request)
        request_context = _get_request_context(request)

        api_error = _map_domain_exception_to_api_error(error)

        logger.warning(
            "domain_exception_occurred",
            error_code=error.code,
            error_message=error.message,
            exception_type=type(error).__name__,
            request_id=request_id,
            **request_context,
            action="domain.error",
            status="warning",
        )

        if isinstance(error, ExternalServiceError):
            _trigger_error_tracking(error, {**request_context, "request_id": request_id})

        return _build_error_response(
            error_code=api_error.code,
            message=api_error.message,
            status_code=api_error.status_code,
            request_id=request_id,
            details=api_error.details if debug else None,
            include_debug=debug,
            exception=error,
        )

    @app.exception_handler(APIError)
    async def handle_api_error(request: Request, error: APIError) -> JSONResponse:
        """Handle API layer errors."""
        request_id = _generate_request_id(request)
        request_context = _get_request_context(request)

        log_level_map = {
            ErrorSeverity.LOW: logger.info,
            ErrorSeverity.MEDIUM: logger.warning,
            ErrorSeverity.HIGH: logger.error,
            ErrorSeverity.CRITICAL: logger.critical,
        }
        log_func = log_level_map.get(error.severity, logger.error)

        log_func(
            "api_error_occurred",
            error_code=error.code,
            error_message=error.message,
            status_code=error.status_code,
            request_id=request_id,
            **request_context,
            exception_type=type(error).__name__,
            action="api.error",
            status=error.severity.value,
            recoverable=error.recoverable,
            **error.context,
        )

        return _build_error_response(
            error_code=error.code,
            message=error.message,
            status_code=error.status_code,
            request_id=request_id,
            details=error.details if debug else None,
            include_debug=debug,
            exception=error,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, error: RequestValidationError
    ) -> JSONResponse:
        """Handle Pydantic/FastAPI validation errors."""
        request_id = _generate_request_id(request)
        request_context = _get_request_context(request)

        # Format validation errors into a clean structure
        validation_details = []
        for err in error.errors():
            validation_details.append(
                {
                    "field": ".".join(str(loc) for loc in err["loc"]),
                    "message": err["msg"],
                    "type": err["type"],
                }
            )

        logger.warning(
            "validation_error_occurred",
            error_code="VALIDATION_ERROR",
            validation_errors=validation_details,
            request_id=request_id,
            **request_context,
            action="validation.error",
            status="warning",
        )

        return _build_error_response(
            error_code="VALIDATION_ERROR",
            message="Request validation failed",
            status_code=422,
            request_id=request_id,
            details=validation_details if debug else None,
            include_debug=debug,
            exception=error,
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
        """Handle SQLAlchemy database errors."""
        request_id = _generate_request_id(request)
        request_context = _get_request_context(request)

        if isinstance(error, IntegrityError):
            error_code = "DATA_INTEGRITY_ERROR"
            message = "Data integrity constraint violated"
            log_level = "warning"
        elif isinstance(error, OperationalError):
            error_code = "DATABASE_OPERATIONAL_ERROR"
            message = "Database operation failed"
            log_level = "error"
        else:
            error_code = "DATABASE_ERROR"
            message = "Database error occurred"
            log_level = "error"

        getattr(logger, log_level)(
            "database_error_occurred",
            error_code=error_code,
            error_message=str(error),
            exception_type=type(error).__name__,
            request_id=request_id,
            **request_context,
            action="database.error",
            status=log_level,
            exc_info=True,
        )

        _trigger_error_tracking(error, {**request_context, "request_id": request_id})

        return _build_error_response(
            error_code=error_code,
            message=message,
            status_code=500,
            request_id=request_id,
            include_debug=debug,
            exception=error,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, error: StarletteHTTPException
    ) -> JSONResponse:
        """Handle Starlette HTTP exceptions."""
        request_id = _generate_request_id(request)
        request_context = _get_request_context(request)

        error_code = (
            str(error.detail).upper().replace(" ", "_")
            if isinstance(error.detail, str)
            else "HTTP_ERROR"
        )

        logger.warning(
            "http_exception_occurred",
            error_code=error_code,
            error_message=str(error.detail),
            status_code=error.status_code,
            request_id=request_id,
            **request_context,
            exception_type=type(error).__name__,
            action="http.error",
            status="warning",
        )

        return _build_error_response(
            error_code=error_code,
            message=str(error.detail) if error.detail else "An error occurred",
            status_code=error.status_code,
            request_id=request_id,
            include_debug=debug,
            exception=error,
        )

    @app.exception_handler(Exception)
    async def handle_generic_exception(request: Request, error: Exception) -> JSONResponse:
        """Handle generic exceptions (fallback handler)."""
        request_id = _generate_request_id(request)
        request_context = _get_request_context(request)

        logger.critical(
            "unhandled_exception_occurred",
            error_code="INTERNAL_SERVER_ERROR",
            error_message=str(error),
            exception_type=type(error).__name__,
            request_id=request_id,
            **request_context,
            traceback=traceback.format_exc(),
            action="exception.unhandled",
            status="critical",
        )

        _trigger_error_tracking(error, {**request_context, "request_id": request_id})

        return _build_error_response(
            error_code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred",
            status_code=500,
            request_id=request_id,
            include_debug=debug,
            exception=error,
        )

    logger.info(
        "error_handlers_registered",
        handlers=[
            "DomainException",
            "APIError",
            "RequestValidationError",
            "SQLAlchemyError",
            "StarletteHTTPException",
            "Exception",
        ],
    )
