"""Unit tests for error handlers (EH-01 through EH-72).

These tests verify:
- Domain exception → API error mapping
- Error response structure and formatting
- Error tracking callbacks
- Framework-agnostic error handling logic

Note: Individual handler functions are registered as closures within
register_error_handlers() and are best tested through integration tests.
This unit test suite focuses on testable, framework-agnostic components.
"""

import json
from unittest.mock import Mock

from fastapi.responses import JSONResponse

from app.api.error_handlers import (
    _build_error_response,
    _map_domain_exception_to_api_error,
    _trigger_error_tracking,
    register_error_tracking_callback,
    _error_tracking_callbacks,
)
from app.api.errors import (
    ConflictError,
    ForbiddenError,
    InternalServerError,
    NotFoundError,
    UnprocessableEntityError,
)
from app.domain.exceptions import (
    BusinessRuleViolationError,
    ExternalServiceError,
    ExternalServiceTimeoutError,
    InsufficientPermissionsError,
    InvalidEntityError,
    InvalidStateTransitionError,
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
    DomainException,
)

# ============================================================================
# Domain Exception → API Error Mapping (EH-01 through EH-10)
# ============================================================================


class TestDomainExceptionMapping:
    """Tests for _map_domain_exception_to_api_error()."""

    def test_resource_not_found_maps_to_404(self):
        """EH-01: ResourceNotFoundError → 404 NotFoundError."""
        domain_exc = ResourceNotFoundError("User not found", code="USER_NOT_FOUND")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, NotFoundError)
        assert api_err.status_code == 404
        assert api_err.code == "USER_NOT_FOUND"

    def test_resource_already_exists_maps_to_409(self):
        """EH-02: ResourceAlreadyExistsError → 409 ConflictError."""
        domain_exc = ResourceAlreadyExistsError("Slug taken", code="SLUG_ALREADY_EXISTS")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, ConflictError)
        assert api_err.status_code == 409

    def test_business_rule_violation_maps_to_422(self):
        """EH-03: BusinessRuleViolationError → 422 UnprocessableEntityError."""
        domain_exc = BusinessRuleViolationError("Rule broken", code="PARENT_REQUIRED")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, UnprocessableEntityError)
        assert api_err.status_code == 422

    def test_invalid_state_transition_maps_to_422(self):
        """EH-04: InvalidStateTransitionError → 422."""
        domain_exc = InvalidStateTransitionError("active", "active", "Organization")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, UnprocessableEntityError)
        assert api_err.code == "INVALID_STATE_TRANSITION"

    def test_invalid_entity_maps_to_422(self):
        """EH-05: InvalidEntityError → 422."""
        domain_exc = InvalidEntityError("User", "no email")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, UnprocessableEntityError)

    def test_insufficient_permissions_maps_to_403(self):
        """EH-06: InsufficientPermissionsError → 403 ForbiddenError."""
        domain_exc = InsufficientPermissionsError("No access", required_permission="org:read")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, ForbiddenError)
        assert api_err.status_code == 403

    def test_external_service_error_maps_to_500(self):
        """EH-08: ExternalServiceError → 500 (hides service details)."""
        domain_exc = ExternalServiceError("firebase", "auth", "timeout")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, InternalServerError)
        assert api_err.message == "Service temporarily unavailable"

    def test_external_service_timeout_maps_to_500(self):
        """EH-09: ExternalServiceTimeoutError → 500 (hides details)."""
        domain_exc = ExternalServiceTimeoutError("gcs", "upload", 30)
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, InternalServerError)

    def test_unknown_domain_exception_maps_to_500(self):
        """EH-10 (fallback): Unknown DomainException → 500."""
        domain_exc = DomainException("something weird", code="WEIRD")
        api_err = _map_domain_exception_to_api_error(domain_exc)
        assert isinstance(api_err, InternalServerError)


# ============================================================================
# Error Response Structure (EH-60 through EH-66)
# ============================================================================


class TestErrorResponseStructure:
    """Tests for _build_error_response() output structure.

    Note: _build_error_response now returns JSONResponse instead of a tuple.
    """

    def test_returns_json_response(self):
        """_build_error_response returns JSONResponse instance."""
        response = _build_error_response(
            error_code="TEST",
            message="test message",
            status_code=400,
            request_id="req-1",
        )
        assert isinstance(response, JSONResponse)

    def test_status_code_set_correctly(self):
        """JSONResponse has correct status code."""
        response = _build_error_response(
            error_code="TEST", message="msg", status_code=422, request_id="r"
        )
        assert response.status_code == 422

    def test_success_is_false(self):
        """EH-60: Error response has success: false."""
        response = _build_error_response(
            error_code="TEST",
            message="test",
            status_code=400,
            request_id="req-1",
        )
        data = json.loads(response.body)
        assert data["success"] is False

    def test_has_error_code(self):
        """EH-61: Error response has error.code string."""
        response = _build_error_response(
            error_code="MY_CODE", message="m", status_code=400, request_id="r"
        )
        data = json.loads(response.body)
        assert data["error"]["code"] == "MY_CODE"

    def test_has_error_message(self):
        """EH-62: Error response has error.message string."""
        response = _build_error_response(
            error_code="C", message="Human readable", status_code=400, request_id="r"
        )
        data = json.loads(response.body)
        assert data["error"]["message"] == "Human readable"

    def test_has_meta_timestamp(self):
        """EH-63: Error response has meta.timestamp in ISO 8601."""
        response = _build_error_response(
            error_code="C", message="m", status_code=400, request_id="r"
        )
        data = json.loads(response.body)
        assert "timestamp" in data["meta"]
        # ISO 8601 with timezone
        assert data["meta"]["timestamp"].endswith("+00:00")

    def test_has_meta_request_id(self):
        """EH-64: Error response has meta.request_id."""
        response = _build_error_response(
            error_code="C", message="m", status_code=500, request_id="abc-123"
        )
        data = json.loads(response.body)
        assert data["meta"]["request_id"] == "abc-123"

    def test_debug_mode_includes_debug_field(self):
        """EH-65: Debug mode includes debug field."""
        error = RuntimeError("boom")
        response = _build_error_response(
            error_code="C",
            message="m",
            status_code=500,
            request_id="r",
            include_debug=True,
            exception=error,
        )
        data = json.loads(response.body)
        assert "debug" in data
        assert data["debug"]["exception_type"] == "RuntimeError"

    def test_production_mode_no_debug_field(self):
        """EH-66: Production mode excludes debug field."""
        response = _build_error_response(
            error_code="C",
            message="m",
            status_code=500,
            request_id="r",
            include_debug=False,
            exception=RuntimeError("x"),
        )
        data = json.loads(response.body)
        assert "debug" not in data

    def test_debug_includes_exception_type(self):
        """Debug field includes exception type."""
        error = ValueError("test error")
        response = _build_error_response(
            error_code="TEST",
            message="msg",
            status_code=500,
            request_id="r",
            include_debug=True,
            exception=error,
        )
        data = json.loads(response.body)
        assert data["debug"]["exception_type"] == "ValueError"
        assert data["debug"]["exception_message"] == "test error"

    def test_debug_includes_traceback(self):
        """Debug field includes traceback."""
        # Raise and catch to populate traceback context
        try:
            raise RuntimeError("boom")
        except RuntimeError as error:
            response = _build_error_response(
                error_code="TEST",
                message="msg",
                status_code=500,
                request_id="r",
                include_debug=True,
                exception=error,
            )
            data = json.loads(response.body)
            assert "traceback" in data["debug"]
            assert "RuntimeError" in data["debug"]["traceback"]

    def test_includes_details_when_provided(self):
        """Error response includes details list when provided."""
        details = [
            {"field": "email", "message": "Invalid format"},
            {"field": "age", "message": "Must be 18+"},
        ]
        response = _build_error_response(
            error_code="VALIDATION",
            message="Validation failed",
            status_code=422,
            request_id="r",
            details=details,
        )
        data = json.loads(response.body)
        assert data["error"]["details"] == details

    def test_excludes_details_when_none(self):
        """Error response excludes details key when not provided."""
        response = _build_error_response(
            error_code="TEST",
            message="msg",
            status_code=400,
            request_id="r",
            details=None,
        )
        data = json.loads(response.body)
        assert "details" not in data.get("error", {})


# ============================================================================
# Error Tracking Callbacks (EH-70 through EH-72)
# ============================================================================


class TestErrorTrackingCallbacks:
    """Tests for error tracking callback system."""

    def setup_method(self):
        """Clear callbacks before each test."""
        _error_tracking_callbacks.clear()

    def teardown_method(self):
        """Clear callbacks after each test."""
        _error_tracking_callbacks.clear()

    def test_callback_invoked_on_trigger(self):
        """EH-70: Registered callback is invoked with exception and context."""
        mock_callback = Mock()
        register_error_tracking_callback(mock_callback)

        exc = RuntimeError("test error")
        ctx = {"request_id": "r-1"}
        _trigger_error_tracking(exc, ctx)

        mock_callback.assert_called_once_with(exc, ctx)

    def test_no_callback_still_works(self):
        """EH-71: No callbacks registered — trigger completes without error."""
        # Should not raise
        _trigger_error_tracking(RuntimeError("test"), {})

    def test_callback_failure_does_not_propagate(self):
        """EH-72: Callback that raises does not break error handling."""
        bad_callback = Mock(side_effect=RuntimeError("callback broke"))
        bad_callback.__name__ = "bad_callback"
        register_error_tracking_callback(bad_callback)

        # Should NOT raise despite callback failure
        _trigger_error_tracking(ValueError("original"), {"key": "val"})
        bad_callback.assert_called_once()

    def test_multiple_callbacks_all_invoked(self):
        """Multiple callbacks are all invoked."""
        cb1 = Mock()
        cb2 = Mock()
        register_error_tracking_callback(cb1)
        register_error_tracking_callback(cb2)

        exc = RuntimeError("test")
        _trigger_error_tracking(exc, {})

        cb1.assert_called_once()
        cb2.assert_called_once()

    def test_callback_receives_correct_context(self):
        """Callback receives exception and context dict."""
        captured_args = []

        def capture_callback(exc: Exception, ctx: dict):
            captured_args.append((exc, ctx))

        register_error_tracking_callback(capture_callback)

        test_exc = ValueError("test")
        test_ctx = {"user_id": "user-123", "request_id": "req-456"}
        _trigger_error_tracking(test_exc, test_ctx)

        assert len(captured_args) == 1
        assert captured_args[0][0] is test_exc
        assert captured_args[0][1] == test_ctx
