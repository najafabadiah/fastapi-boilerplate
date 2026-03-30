"""API package initialization."""

from fastapi import APIRouter, FastAPI

from app.api.routes import users

api_router = APIRouter(prefix="/api")

api_router.include_router(users.router)


def register_routes(app: FastAPI) -> None:
    """
    Register all API routes with the FastAPI application.

    Args:
        app: FastAPI application instance.
    """
    app.include_router(api_router)
