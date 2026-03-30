"""Integration tests for error handling through real HTTP (EH end-to-end).

These tests verify the complete error handling pipeline by hitting
real endpoints via the httpx AsyncClient.

The ``client`` fixture is provided by conftest.py.
"""

import pytest


class TestErrorResponseFormatIntegration:
    """Tests that error responses have the correct structure end-to-end."""

    @pytest.mark.asyncio
    async def test_404_has_structured_format(self, client):
        """EH-40 (integration): 404 returns { success, error, meta }."""
        response = await client.get("/api/this-does-not-exist")
        data = response.json()

        assert response.status_code == 404
        assert data["success"] is False
        assert "code" in data["error"]
        assert "message" in data["error"]
        assert "timestamp" in data["meta"]
        assert "request_id" in data["meta"]

    @pytest.mark.asyncio
    async def test_405_has_structured_format(self, client):
        """EH-41 (integration): 405 returns structured error."""
        response = await client.patch("/health")
        data = response.json()

        assert response.status_code == 405
        assert data["success"] is False
        assert "code" in data["error"]

    @pytest.mark.asyncio
    async def test_error_meta_timestamp_is_iso8601(self, client):
        """EH-63 (integration): meta.timestamp ends with +00:00 (ISO 8601 UTC)."""
        response = await client.get("/api/nonexistent")
        data = response.json()

        assert data["meta"]["timestamp"].endswith("+00:00")

    @pytest.mark.asyncio
    async def test_error_meta_has_request_id(self, client):
        """EH-64 (integration): meta.request_id is present."""
        response = await client.get("/api/nonexistent")
        data = response.json()

        assert data["meta"]["request_id"] is not None
        assert len(data["meta"]["request_id"]) > 0
