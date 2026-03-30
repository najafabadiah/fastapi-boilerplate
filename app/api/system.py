"""System-level routes: health check and API root."""

from fastapi import APIRouter

# Single source of truth for the application version.
APP_VERSION = "1.0.0"

router = APIRouter(tags=["System"])


@router.get("/health")
async def health_check() -> dict:
    """Return service health status."""
    return {
        "success": True,
        "data": {
            "status": "healthy",
            "service": "fastapi-boilerplate",
            "version": APP_VERSION,
        },
    }


@router.get("/")
async def root() -> dict:
    """Return API root information."""
    return {
        "success": True,
        "data": {
            "service": "FastAPI Boilerplate API",
            "version": APP_VERSION,
            "api_base": "/api",
            "docs": "/docs",
        },
    }
