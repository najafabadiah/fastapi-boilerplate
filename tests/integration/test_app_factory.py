"""Integration tests for app factory and health endpoints.

Covers AF-01 through AF-15 and HP-01 through HP-03.

The session-scoped ``app`` and ``client`` fixtures from conftest.py are
used wherever possible so that ``create_app()`` is only called once.
"""

import pytest

from app import create_app

# ============================================================================
# App Creation (AF-01 through AF-05)
# ============================================================================


class TestAppCreation:
    """Tests for create_app() with different configs."""

    def test_create_app_development(self):
        """AF-01: create_app('development') returns app with debug=True."""
        app = create_app("development")
        assert app is not None
        assert app.debug is True

    def test_create_app_production(self):
        """AF-02: create_app('production') returns app with debug=False."""
        app = create_app("production")
        assert app is not None
        assert app.debug is False

    def test_create_app_testing(self):
        """AF-03: create_app('testing') returns app with testing settings."""
        app = create_app("testing")
        assert app is not None
        assert app.state.settings.TESTING is True


# ============================================================================
# Extension Registration (AF-10 through AF-15)
# ============================================================================


class TestExtensionRegistration:
    """Tests that all components are registered on app creation.

    Uses the session-scoped ``app`` fixture from conftest.py.
    """

    def test_error_handlers_registered(self, app):
        """AF-12: Exception handlers are registered."""
        # FastAPI stores exception handlers in the exception_handlers dict
        assert len(app.exception_handlers) > 0

    def test_api_routes_registered(self, app):
        """AF-13: /api routes are registered."""
        routes = [route.path for route in app.routes]
        api_routes = [r for r in routes if r.startswith("/api")]
        assert len(api_routes) > 0

    def test_health_route_exists(self, app):
        """AF-14 variant: /health route exists."""
        routes = [route.path for route in app.routes]
        assert "/health" in routes

    def test_root_route_exists(self, app):
        """AF-14 variant: / root route exists."""
        routes = [route.path for route in app.routes]
        assert "/" in routes


# ============================================================================
# Health Check Endpoints (HP-01 through HP-03)
# ============================================================================


class TestHealthEndpoints:
    """Tests for health check and root endpoints."""

    @pytest.mark.asyncio
    async def test_health_check_returns_200(self, client):
        """HP-01: GET /health returns 200 with health status."""
        response = await client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["status"] == "healthy"
        assert data["data"]["service"] == "fastapi-boilerplate"

    @pytest.mark.asyncio
    async def test_root_endpoint_returns_200(self, client):
        """HP-02: GET / returns 200 with service info."""
        response = await client.get("/")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert "api_base" in data["data"]
        assert data["data"]["api_base"] == "/api"


# ============================================================================
# API Structure (API-10 through API-12)
# ============================================================================


class TestAPIStructure:
    """Tests for route handling and error responses."""

    @pytest.mark.asyncio
    async def test_unknown_route_returns_404(self, client):
        """API-10: Unknown route returns 404 in structured format."""
        response = await client.get("/api/nonexistent")
        assert response.status_code == 404

        data = response.json()
        assert data["success"] is False
        assert "error" in data
        assert "code" in data["error"]

    @pytest.mark.asyncio
    async def test_wrong_method_returns_405(self, client):
        """API-11: Wrong HTTP method returns 405 in structured format."""
        response = await client.delete("/health")
        assert response.status_code == 405

        data = response.json()
        assert data["success"] is False

    @pytest.mark.asyncio
    async def test_response_is_json(self, client):
        """API-22: Responses are application/json."""
        response = await client.get("/health")
        assert response.headers["content-type"].startswith("application/json")
