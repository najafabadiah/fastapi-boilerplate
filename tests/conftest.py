"""Pytest configuration and fixtures."""

import os
import sys

# Set testing environment BEFORE any app module imports
os.environ["ENV"] = "testing"

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app import create_app


@pytest.fixture(scope="session")
def app() -> FastAPI:
    """
    Create FastAPI app for testing.

    Returns:
        FastAPI application configured for testing.
    """
    return create_app("testing")


@pytest.fixture
async def client(app: FastAPI):
    """
    Create async test client.

    Args:
        app: FastAPI application instance.

    Yields:
        httpx AsyncClient bound to the app.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
