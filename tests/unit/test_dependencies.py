"""Unit tests for FastAPI dependency injection (DI-01 through DI-42).

Tests the async dependency functions using FastAPI's Depends() system.
UoW and AsyncSession are mocked to avoid database dependency.
All dependency functions are async and use @pytest.mark.asyncio.

Note: Dependencies are imported lazily within test functions to avoid
triggering configuration load at import time. The ENV environment variable
is set to "testing" by conftest.py before any imports.
"""

import pytest
from unittest.mock import AsyncMock, Mock
from sqlalchemy.ext.asyncio import AsyncSession

from app.uow.interfaces.unit_of_work_interface import IUnitOfWork
from app.uow.implementations.postgresql.unit_of_work import UnitOfWorkPostgreSQL
from app.services.user_service import UserService
from app.api.controllers.user_controller import UserController


class TestUoWProvider:
    """Tests for get_uow dependency function (DI-20 through DI-22)."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock AsyncSession."""
        return AsyncMock(spec=AsyncSession)

    @pytest.mark.asyncio
    async def test_get_uow_returns_postgresql_implementation(self, mock_session):
        """DI-20: get_uow returns UnitOfWorkPostgreSQL instance."""
        from app.dependencies import get_uow

        uow = await get_uow(session=mock_session)
        assert isinstance(uow, UnitOfWorkPostgreSQL)

    @pytest.mark.asyncio
    async def test_get_uow_receives_session_parameter(self, mock_session):
        """DI-20 variant: get_uow accepts AsyncSession and creates UoW with it."""
        from app.dependencies import get_uow

        uow = await get_uow(session=mock_session)
        assert uow.session is mock_session

    @pytest.mark.asyncio
    async def test_get_uow_creates_distinct_instances(self, mock_session):
        """DI-21: Multiple calls to get_uow with same session create distinct UoW instances."""
        from app.dependencies import get_uow

        uow1 = await get_uow(session=mock_session)
        uow2 = await get_uow(session=mock_session)
        assert uow1 is not uow2
        assert isinstance(uow1, UnitOfWorkPostgreSQL)
        assert isinstance(uow2, UnitOfWorkPostgreSQL)

    @pytest.mark.asyncio
    async def test_get_uow_returns_iunitofwork_interface(self, mock_session):
        """DI-22: get_uow return value conforms to IUnitOfWork interface."""
        from app.dependencies import get_uow

        uow = await get_uow(session=mock_session)
        assert isinstance(uow, IUnitOfWork)


class TestServiceProviders:
    """Tests for service provider functions (DI-01 through DI-05)."""

    @pytest.fixture
    def mock_uow(self):
        """Create a mock Unit of Work."""
        return Mock(spec=IUnitOfWork)

    @pytest.mark.asyncio
    async def test_get_user_service_returns_user_service(self, mock_uow):
        """DI-01: get_user_service returns UserService instance."""
        from app.dependencies import get_user_service

        service = await get_user_service(uow=mock_uow)
        assert isinstance(service, UserService)

    @pytest.mark.asyncio
    async def test_get_user_service_injects_uow(self, mock_uow):
        """DI-01 variant: UserService receives the injected UoW."""
        from app.dependencies import get_user_service

        service = await get_user_service(uow=mock_uow)
        assert service.uow is mock_uow

    @pytest.mark.asyncio
    async def test_services_create_distinct_instances(self, mock_uow):
        """DI-05: Multiple calls to get_user_service create distinct instances."""
        from app.dependencies import get_user_service

        service1 = await get_user_service(uow=mock_uow)
        service2 = await get_user_service(uow=mock_uow)
        assert service1 is not service2
        assert isinstance(service1, UserService)
        assert isinstance(service2, UserService)


class TestControllerProviders:
    """Tests for controller provider functions (DI-10 through DI-14)."""

    @pytest.fixture
    def mock_uow(self):
        """Create a mock Unit of Work."""
        return Mock(spec=IUnitOfWork)

    @pytest.fixture
    def mock_user_service(self, mock_uow):
        """Create a mock UserService."""
        return UserService(uow=mock_uow)

    @pytest.mark.asyncio
    async def test_get_user_controller_returns_user_controller(
        self, mock_user_service, mock_uow
    ):
        """DI-10: get_user_controller returns UserController instance."""
        from app.dependencies import get_user_controller

        controller = await get_user_controller(
            user_service=mock_user_service, uow=mock_uow
        )
        assert isinstance(controller, UserController)

    @pytest.mark.asyncio
    async def test_get_user_controller_injects_service(self, mock_user_service, mock_uow):
        """DI-10 variant: UserController receives the injected service."""
        from app.dependencies import get_user_controller

        controller = await get_user_controller(
            user_service=mock_user_service, uow=mock_uow
        )
        assert controller.user_service is mock_user_service

    @pytest.mark.asyncio
    async def test_get_user_controller_injects_uow(self, mock_user_service, mock_uow):
        """DI-10 variant: UserController receives the injected UoW."""
        from app.dependencies import get_user_controller

        controller = await get_user_controller(
            user_service=mock_user_service, uow=mock_uow
        )
        assert controller.uow is mock_uow

    @pytest.mark.asyncio
    async def test_controllers_create_distinct_instances(self, mock_user_service, mock_uow):
        """DI-14: Multiple calls to get_user_controller create distinct instances."""
        from app.dependencies import get_user_controller

        controller1 = await get_user_controller(
            user_service=mock_user_service, uow=mock_uow
        )
        controller2 = await get_user_controller(
            user_service=mock_user_service, uow=mock_uow
        )
        assert controller1 is not controller2
        assert isinstance(controller1, UserController)
        assert isinstance(controller2, UserController)


class TestDependencyChain:
    """Tests for full dependency chain and FastAPI caching (DI-40 through DI-42)."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock AsyncSession."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def mock_uow(self):
        """Create a mock Unit of Work."""
        return Mock(spec=IUnitOfWork)

    @pytest.mark.asyncio
    async def test_controller_receives_service_with_same_uow(self, mock_uow):
        """DI-41: Service and controller share the same UoW instance when called together."""
        from app.dependencies import get_user_service, get_user_controller

        service = await get_user_service(uow=mock_uow)
        controller = await get_user_controller(user_service=service, uow=mock_uow)

        assert service.uow is mock_uow
        assert controller.uow is mock_uow
        assert service.uow is controller.uow

    @pytest.mark.asyncio
    async def test_service_and_controller_share_uow_reference(self, mock_uow):
        """DI-41 variant: Service inside controller has the same UoW."""
        from app.dependencies import get_user_service, get_user_controller

        service = await get_user_service(uow=mock_uow)
        controller = await get_user_controller(user_service=service, uow=mock_uow)

        assert controller.user_service is service

    @pytest.mark.asyncio
    async def test_get_uow_with_mock_session_creates_valid_uow(self, mock_session):
        """DI-40: get_uow with mock session returns valid UoW."""
        from app.dependencies import get_uow

        uow = await get_uow(session=mock_session)
        assert isinstance(uow, UnitOfWorkPostgreSQL)
        assert isinstance(uow, IUnitOfWork)
        assert uow.session is mock_session

    @pytest.mark.asyncio
    async def test_dependency_chain_user_to_controller(self, mock_session):
        """DI-40 variant: Full chain from session to user controller."""
        from app.dependencies import get_uow, get_user_service, get_user_controller

        uow = await get_uow(session=mock_session)
        service = await get_user_service(uow=uow)
        controller = await get_user_controller(user_service=service, uow=uow)

        assert isinstance(uow, UnitOfWorkPostgreSQL)
        assert isinstance(service, UserService)
        assert isinstance(controller, UserController)
        assert service.uow is uow
        assert controller.uow is uow
        assert controller.user_service is service

    @pytest.mark.asyncio
    async def test_services_created_from_different_uows_are_distinct(self, mock_uow):
        """DI-05 variant: Services with different UoWs are distinct."""
        from app.dependencies import get_user_service

        mock_uow1 = Mock(spec=IUnitOfWork)
        mock_uow2 = Mock(spec=IUnitOfWork)

        service1 = await get_user_service(uow=mock_uow1)
        service2 = await get_user_service(uow=mock_uow2)

        assert service1 is not service2
        assert service1.uow is mock_uow1
        assert service2.uow is mock_uow2
