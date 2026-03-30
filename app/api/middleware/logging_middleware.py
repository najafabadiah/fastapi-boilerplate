"""
Logging middleware for automatic request context injection and tracing.

This middleware automatically:
- Generates unique request IDs for tracing
- Extracts user context from request state (set by auth middleware)
- Clears context after request completion
- Logs request/response metrics

Implementation note:
    Written as a raw ASGI callable instead of Starlette's BaseHTTPMiddleware.
    BaseHTTPMiddleware buffers the entire response body before returning it,
    which breaks streaming responses and Server-Sent Events. The raw ASGI
    approach wraps the `send` callable to intercept response metadata without
    touching the body stream.
"""

import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.utils.logger import (
    clear_context,
    get_logger,
    set_request_context,
    set_user_context,
)

logger = get_logger(__name__)


class LoggingMiddleware:
    """
    Pure ASGI middleware for logging HTTP requests and responses.

    Wraps the ASGI send callable to capture the response status code without
    buffering the response body, preserving streaming support.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Process request with logging context and metrics.

        Args:
            scope: ASGI connection scope.
            receive: ASGI receive callable.
            send: ASGI send callable.
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)

        # Generate/extract request ID for end-to-end tracing
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        set_request_context(request_id)
        request.state.request_id = request_id

        start_time = time.perf_counter()

        logger.info(
            "request_started",
            method=request.method,
            path=request.url.path,
            query_string=request.url.query or None,
            remote_addr=request.client.host if request.client else None,
            user_agent=request.headers.get("User-Agent"),
        )

        # Intercept the response start message to capture status code and
        # inject X-Request-ID into response headers — without buffering the body.
        status_code = 500

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code

            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = MutableHeaders(scope=message)
                headers.append("X-Request-ID", request_id)

            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)

        except Exception as e:
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            logger.error(
                "request_failed",
                error=str(e),
                error_type=type(e).__name__,
                method=request.method,
                path=request.url.path,
                duration_ms=duration_ms,
                exc_info=True,
            )
            raise

        else:
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            # User context is set AFTER the inner app runs: auth middleware has
            # already populated request.state.user_id by the time we reach here.
            if hasattr(request.state, "user_id"):
                set_user_context(request.state.user_id)

            # Log at appropriate level based on status code
            if status_code >= 500:
                log = logger.error
            elif status_code >= 400:
                log = logger.warning
            else:
                log = logger.info

            log(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                duration_ms=duration_ms,
            )

        finally:
            # Always clear context to prevent leakage between requests in async workers
            clear_context()
