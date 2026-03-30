"""
Centralized logging configuration with multi-backend support.

This module provides structured logging with support for:
- Multiple output handlers (console, file)
- PII redaction and security filtering
- Correlation IDs for request tracing
- Environment-aware configuration
- Performance optimization with async logging
"""

import logging
import logging.handlers
import sys
from contextvars import ContextVar
from enum import Enum
from typing import Any, Optional

import structlog
from pythonjsonlogger import jsonlogger

# Holds the QueueListener started by setup_logging() so teardown_logging() can stop it.
# Without this, the background logging thread keeps running after app shutdown and
# buffered log entries can be silently dropped.
_queue_listener: Any = None

# Context variables for request tracing
_request_id_context: ContextVar[Optional[str]] = ContextVar("request_id_context", default=None)
_user_id_context: ContextVar[Optional[str]] = ContextVar("user_id_context", default=None)


class LogBackend(str, Enum):
    """Supported logging backends."""

    CONSOLE = "console"
    FILE = "file"


class SensitiveDataProcessor:
    """
    Processor to redact sensitive data from logs (PII, secrets, tokens).

    Prevents accidental logging of passwords, tokens, API keys, etc.
    """

    # Fields that should be completely redacted
    SENSITIVE_FIELDS = {
        "password",
        "secret",
        "token",
        "api_key",
        "apikey",
        "access_token",
        "refresh_token",
        "auth_token",
        "authorization",
        "private_key",
        "credit_card",
        "ssn",
    }

    # Fields that should be partially masked (show last 4 chars)
    MASKABLE_FIELDS = {"email", "phone"}

    def __call__(self, logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
        """
        Redact sensitive fields from log event.

        Args:
            logger: The logger instance.
            method_name: The logging method name.
            event_dict: The event dictionary to process.

        Returns:
            Event dictionary with sensitive data redacted.
        """
        return self._redact_dict(event_dict)

    def _redact_dict(self, data: dict[str, Any]) -> dict[str, Any]:
        """Recursively redact sensitive data from dictionary."""
        result = {}
        for key, value in data.items():
            key_lower = key.lower()

            # Complete redaction — exact key match to avoid false positives
            # (substring search would redact e.g. "authorization_level" or "token_count")
            if key_lower in self.SENSITIVE_FIELDS:
                result[key] = "[REDACTED]"

            # Partial masking — exact key match
            elif key_lower in self.MASKABLE_FIELDS:
                result[key] = self._mask_value(value)

            # Recursively process nested dicts
            elif isinstance(value, dict):
                result[key] = self._redact_dict(value)

            # Recursively process lists
            elif isinstance(value, list):
                result[key] = [
                    self._redact_dict(item) if isinstance(item, dict) else item for item in value
                ]

            else:
                result[key] = value

        return result

    @staticmethod
    def _mask_value(value: Any) -> str:
        """Mask value showing only last 4 characters."""
        if not isinstance(value, str) or len(value) <= 4:
            return "***"
        return f"***{value[-4:]}"


class RequestContextProcessor:
    """
    Processor to add request context to all log entries.

    Injects request_id and user_id from context variables so every log
    line is automatically correlated to its originating request.
    """

    def __call__(self, logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
        """
        Add request context to log event.

        Args:
            logger: The logger instance.
            method_name: The logging method name.
            event_dict: The event dictionary to process.

        Returns:
            Event dictionary with request context added.
        """
        request_id = _request_id_context.get()
        user_id = _user_id_context.get()

        if request_id:
            event_dict["request_id"] = request_id

        if user_id:
            event_dict["user_id"] = user_id

        return event_dict


class PerformanceMetricsProcessor:
    """
    Processor to add performance metrics to log entries.

    Helps identify slow operations and performance bottlenecks.
    """

    def __call__(self, logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
        """
        Add performance metrics if available.

        Args:
            logger: The logger instance.
            method_name: The logging method name.
            event_dict: The event dictionary to process.

        Returns:
            Event dictionary with performance metrics added.
        """
        # Extract duration if present in the event
        if "duration_ms" in event_dict:
            event_dict["performance"] = {
                "duration_ms": event_dict["duration_ms"],
                "is_slow": event_dict["duration_ms"] > 1000,  # Mark if > 1 second
            }

        return event_dict


def setup_logging(
    log_level: str = "INFO",
    log_format: str = "json",
    backends: Optional[list[LogBackend]] = None,
    enable_async: bool = True,
    log_file_path: Optional[str] = None,
) -> None:
    """
    Configure application logging with multi-backend support.

    Args:
        log_level: Logging level (`'DEBUG'`, `'INFO'`, `'WARNING'`, `'ERROR'`, `'CRITICAL'`).
        log_format: Log format (`'json'` or `'console'`).
        backends: List of logging backends to use. Defaults to `[LogBackend.CONSOLE]`.
        enable_async: Enable asynchronous logging for better performance.
        log_file_path: Path to log file (required if FILE backend is used).

    Raises:
        ValueError: If required configuration for selected backend is missing.

    Example:
        >>> # Development environment
        >>> setup_logging(
        ...     log_level="DEBUG",
        ...     log_format="console",
        ...     backends=[LogBackend.CONSOLE]
        ... )
    """
    if backends is None:
        backends = [LogBackend.CONSOLE]

    # Validate backend configurations
    if LogBackend.FILE in backends and not log_file_path:
        msg = "log_file_path is required when FILE backend is enabled"
        raise ValueError(msg)

    # Configure standard library logging
    log_level_value = getattr(logging, log_level.upper(), logging.INFO)

    # Remove existing handlers to avoid duplicates
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Configure handlers based on selected backends
    handlers: list[logging.Handler] = []

    # Console handler
    if LogBackend.CONSOLE in backends:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level_value)
        handlers.append(console_handler)

    # File handler with rotation
    if LogBackend.FILE in backends and log_file_path:
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file_path,
            maxBytes=100 * 1024 * 1024,  # 100 MB
            backupCount=10,
            encoding="utf-8",
        )
        file_handler.setLevel(log_level_value)
        handlers.append(file_handler)

    # Async wrapper for handlers (if enabled)
    if enable_async and handlers:
        # Use QueueHandler for async logging (Python 3.12+)
        try:
            from logging.handlers import QueueHandler, QueueListener
            from queue import Queue

            global _queue_listener

            log_queue: Queue = Queue(-1)  # Unlimited queue
            queue_handler = QueueHandler(log_queue)

            # QueueListener processes logs in a background thread.
            # Store the reference so teardown_logging() can stop it cleanly on shutdown,
            # preventing buffered entries from being dropped.
            _queue_listener = QueueListener(log_queue, *handlers, respect_handler_level=True)
            _queue_listener.start()

            # Replace handlers with queue handler
            handlers = [queue_handler]

        except ImportError:
            # Fallback to synchronous logging for older Python versions
            pass

    # Configure root logger
    logging.basicConfig(
        format="%(message)s",
        level=log_level_value,
        handlers=handlers,
    )

    # Configure structlog processors
    processors: list[Any] = [
        structlog.stdlib.filter_by_level,
        structlog.contextvars.merge_contextvars,  # Merge context variables
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso", utc=True),  # ISO 8601 timestamps in UTC
        RequestContextProcessor(),  # Add request/user context
        SensitiveDataProcessor(),   # Redact sensitive data
        PerformanceMetricsProcessor(),  # Add performance metrics
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    # Add format-specific processor
    if log_format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(
            structlog.dev.ConsoleRenderer(colors=sys.stdout.isatty())  # Enable colors for TTY
        )

    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Get a configured logger instance.

    Args:
        name: Logger name (typically `__name__` of the module).

    Returns:
        Configured structlog logger instance.

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("user_created", user_id="user-123", email="***@example.com")
    """
    return structlog.get_logger(name)


def set_request_context(request_id: Optional[str]) -> None:
    """
    Set the current request ID for logging and tracing.

    Args:
        request_id: Unique request identifier (UUID recommended).

    Example:
        >>> import uuid
        >>> set_request_context(str(uuid.uuid4()))
        >>> logger.info("processing_request")  # Will include request_id
    """
    _request_id_context.set(request_id)


def set_user_context(user_id: Optional[str]) -> None:
    """
    Set the current user context for logging.

    Args:
        user_id: The authenticated user ID.

    Example:
        >>> set_user_context("user-789")
        >>> logger.info("user_action")  # Will include user_id=user-789
    """
    _user_id_context.set(user_id)


def clear_context() -> None:
    """
    Clear all logging context variables.

    Should be called at the end of request processing to prevent context leakage.

    Example:
        >>> # At end of request
        >>> clear_context()
    """
    _request_id_context.set(None)
    _user_id_context.set(None)


def teardown_logging() -> None:
    """
    Stop the async log queue listener and flush remaining entries.

    Must be called during application shutdown (lifespan teardown) when async
    logging is enabled. Without this, the background thread keeps running and
    any buffered log entries are silently dropped on process exit.
    """
    global _queue_listener

    if _queue_listener is not None:
        _queue_listener.stop()
        _queue_listener = None


# Custom JSON formatter for standard logging handlers (backward compatibility)
class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional context fields."""

    def add_fields(
        self,
        log_record: dict[str, Any],
        record: logging.LogRecord,
        message_dict: dict[str, Any],
    ) -> None:
        """
        Add custom fields to log record.

        Args:
            log_record: The log record dictionary to populate.
            record: The original LogRecord instance.
            message_dict: Additional message data.
        """
        super().add_fields(log_record, record, message_dict)
        log_record["logger"] = record.name
        log_record["level"] = record.levelname
        log_record["timestamp"] = self.formatTime(record, self.datefmt)

        # Add request context if available
        request_id = _request_id_context.get()
        if request_id:
            log_record["request_id"] = request_id

        # Add user context if available
        user_id = _user_id_context.get()
        if user_id:
            log_record["user_id"] = user_id
