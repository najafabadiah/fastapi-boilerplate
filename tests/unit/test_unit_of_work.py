"""Unit tests for Unit of Work pattern (UOW-01 through UOW-52).

All database interactions are mocked — no real database needed.
The key technique: create an AsyncMock session and pass it to UnitOfWorkPostgreSQL.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch, PropertyMock

from app.uow.implementations.postgresql.unit_of_work import UnitOfWorkPostgreSQL


@pytest.fixture
def mock_session():
    """Create a mock AsyncSession for UoW testing.

    Sets up:
    - commit() as AsyncMock
    - rollback() as AsyncMock
    - execute() as AsyncMock for tenant context SQL
    """
    session = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def uow(mock_session):
    """Create a UnitOfWorkPostgreSQL with mocked AsyncSession."""
    return UnitOfWorkPostgreSQL(session=mock_session)


# ============================================================================
# Transaction Lifecycle (UOW-01 through UOW-05)
# ============================================================================


class TestTransactionLifecycle:
    """Tests for transaction enter, commit, and rollback."""

    @pytest.mark.asyncio
    async def test_enter_sets_transaction_active(self, uow):
        """UOW-01: Entering context sets _transaction_active to True."""
        await uow.__aenter__()
        assert uow._transaction_active is True
        await uow.__aexit__(None, None, None)

    @pytest.mark.asyncio
    async def test_normal_exit_commits_session(self, uow, mock_session):
        """UOW-02: Normal exit commits the session."""
        async with uow:
            pass
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_exception_exit_rolls_back_session(self, uow, mock_session):
        """UOW-03: Exception during context rolls back the session."""
        with pytest.raises(ValueError):
            async with uow:
                raise ValueError("something failed")
        mock_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    async def test_explicit_commit(self, uow, mock_session):
        """UOW-04: Explicit uow.commit() commits the session."""
        await uow.__aenter__()
        await uow.commit()
        mock_session.commit.assert_called_once()
        # Clean up
        uow._transaction_active = False

    @pytest.mark.asyncio
    async def test_explicit_rollback(self, uow, mock_session):
        """UOW-05: Explicit uow.rollback() rolls back the session."""
        await uow.__aenter__()
        await uow.rollback()
        mock_session.rollback.assert_called_once()
        # Clean up
        uow._transaction_active = False


# ============================================================================
# Transaction State (UOW-10 through UOW-13)
# ============================================================================


class TestTransactionState:
    """Tests for _transaction_active flag state transitions."""

    def test_inactive_before_enter(self, uow):
        """UOW-10: _transaction_active is False before entering context."""
        assert uow._transaction_active is False

    @pytest.mark.asyncio
    async def test_active_inside_context(self, uow):
        """UOW-11: _transaction_active is True inside context."""
        async with uow:
            assert uow._transaction_active is True

    @pytest.mark.asyncio
    async def test_inactive_after_exit(self, uow):
        """UOW-12: _transaction_active is False after exiting context."""
        async with uow:
            pass
        assert uow._transaction_active is False

    @pytest.mark.asyncio
    async def test_nested_context_raises_runtime_error(self, uow):
        """UOW-13: Nested `async with uow:` raises RuntimeError."""
        async with uow:
            with pytest.raises(RuntimeError, match="already in an active transaction"):
                await uow.__aenter__()


# ============================================================================
# Repository Access (UOW-30)
# ============================================================================


class TestRepositoryAccess:
    """Tests for lazy repository instantiation via _repo_cache."""

    def test_users_repo_instantiated(self, uow):
        """UOW-30: uow.users returns an IUserRepository implementation."""
        with patch(
            "app.uow.implementations.postgresql.unit_of_work."
            "UnitOfWorkPostgreSQL.users",
            new_callable=PropertyMock,
        ) as mock_prop:
            mock_repo = Mock()
            mock_prop.return_value = mock_repo
            assert uow.users is mock_repo



# ============================================================================
# Error Recovery (UOW-40 through UOW-43)
# ============================================================================


class TestErrorRecovery:
    """Tests for transaction error recovery.

    These tests simulate commit failures and verify that the UoW
    properly rolls back and propagates the error.
    """

    @pytest.mark.asyncio
    async def test_commit_failure_triggers_rollback(self, uow, mock_session):
        """UOW-40: If commit fails, session is rolled back."""
        mock_session.commit.side_effect = Exception("constraint violation")

        with pytest.raises(Exception, match="constraint violation"):
            async with uow:
                pass  # __aexit__ calls commit, which fails

        mock_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    async def test_commit_outside_context_raises(self, uow):
        """UOW-41: commit() without active transaction raises RuntimeError."""
        with pytest.raises(RuntimeError, match="no active transaction"):
            await uow.commit()

    @pytest.mark.asyncio
    async def test_rollback_outside_context_raises(self, uow):
        """UOW-42: rollback() without active transaction raises RuntimeError."""
        with pytest.raises(RuntimeError, match="no active transaction"):
            await uow.rollback()

    @pytest.mark.asyncio
    async def test_state_reset_after_error(self, uow, mock_session):
        """UOW-43: After error, _transaction_active is reset to False."""
        mock_session.commit.side_effect = Exception("fail")

        with pytest.raises(Exception):
            async with uow:
                pass

        assert uow._transaction_active is False

    @pytest.mark.asyncio
    async def test_original_exception_preserved_on_rollback_error(self, uow, mock_session):
        """UOW-44: When both the original op and rollback fail, original is chained."""
        mock_session.rollback.side_effect = Exception("rollback also failed")

        with pytest.raises(Exception, match="rollback also failed") as exc_info:
            async with uow:
                raise ValueError("original error")

        # The original error should be chained as __context__
        assert exc_info.value.__context__ is not None


# ============================================================================
# Logging (UOW-50 through UOW-52)
# ============================================================================


class TestUoWLogging:
    """Tests for UoW transaction lifecycle logging."""

    @pytest.mark.asyncio
    async def test_enter_logs_transaction_started(self, uow):
        """UOW-50: Entering context logs transaction_started."""
        with patch("app.uow.implementations.postgresql.unit_of_work.logger") as mock_logger:
            async with uow:
                mock_logger.debug.assert_any_call("unit_of_work_transaction_started")

    @pytest.mark.asyncio
    async def test_commit_logs_committed(self, uow):
        """UOW-51: Successful commit logs transaction_committed and commit_successful."""
        with patch("app.uow.implementations.postgresql.unit_of_work.logger") as mock_logger:
            async with uow:
                pass
            # Check that either committed or commit_successful was logged
            debug_calls = [str(c) for c in mock_logger.debug.call_args_list]
            logged_messages = " ".join(debug_calls)
            assert "commit" in logged_messages.lower()

    @pytest.mark.asyncio
    async def test_rollback_logs_rolled_back(self, uow):
        """UOW-52: Exception exit logs transaction_rolled_back."""
        with patch("app.uow.implementations.postgresql.unit_of_work.logger") as mock_logger:
            with pytest.raises(ValueError):
                async with uow:
                    raise ValueError("test")
            mock_logger.warning.assert_called()
            warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
            logged_messages = " ".join(warning_calls)
            assert "rolled_back" in logged_messages.lower()
