"""
FastAPI dependency injection configuration.

Defines how to create and inject dependencies throughout the application.
Uses FastAPI's Depends() system which caches per-request by default,
ensuring the same UoW instance is shared between controller and service.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import Depends

from app.api.controllers.user_controller import UserController
from app.extensions import get_db_session
from app.services.user_service import UserService
from app.uow.implementations.postgresql.unit_of_work import UnitOfWorkPostgreSQL
from app.uow.interfaces.unit_of_work_interface import IUnitOfWork


# ============================================================================
# Unit of Work
# ============================================================================


async def get_uow(
    session: AsyncSession = Depends(get_db_session),
) -> IUnitOfWork:
    """
    Provide request-scoped Unit of Work.

    FastAPI's Depends() caches per-request, so the same UoW instance is shared
    between controller and service within a single HTTP request.

    Args:
        session: Async database session from get_db_session dependency.

    Returns:
        Unit of Work implementation backed by the request session.
    """
    return UnitOfWorkPostgreSQL(session)


# ============================================================================
# Services
# ============================================================================


async def get_user_service(uow: IUnitOfWork = Depends(get_uow)) -> UserService:
    """
    Provide user service with injected UoW.

    Args:
        uow: Injected Unit of Work (request-scoped, shared with controller).

    Returns:
        User service instance.
    """
    return UserService(uow=uow)


# ============================================================================
# Controllers
# ============================================================================


async def get_user_controller(
    user_service: UserService = Depends(get_user_service),
    uow: IUnitOfWork = Depends(get_uow),
) -> UserController:
    """
    Provide user controller with injected dependencies.

    Args:
        user_service: Injected user service.
        uow: Injected Unit of Work for transaction management.

    Returns:
        User controller instance.
    """
    return UserController(user_service=user_service, uow=uow)
