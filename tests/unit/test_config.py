"""Unit tests for application configuration (CFG-01 through CFG-55)."""

import pytest
from app.config import (
    Settings,
    DevelopmentSettings,
    ProductionSettings,
    TestingSettings,
    config_by_name,
    get_settings,
)


class TestConfigByName:
    """Tests for config_by_name mapping and get_settings()."""

    def test_development_config_mapping(self):
        """CFG-04: config_by_name['development'] returns DevelopmentSettings."""
        assert config_by_name["development"] is DevelopmentSettings

    def test_production_config_mapping(self):
        """CFG-05: config_by_name['production'] returns ProductionSettings."""
        assert config_by_name["production"] is ProductionSettings

    def test_testing_config_mapping(self):
        """CFG-06: config_by_name['testing'] returns TestingSettings."""
        assert config_by_name["testing"] is TestingSettings

    def test_get_settings_development(self, monkeypatch):
        """CFG-01: get_settings() with ENV=development returns DevelopmentSettings."""
        monkeypatch.setenv("ENV", "development")
        settings = get_settings()
        assert isinstance(settings, DevelopmentSettings)

    def test_get_settings_production(self, monkeypatch):
        """CFG-02: get_settings() with ENV=production returns ProductionSettings."""
        monkeypatch.setenv("ENV", "production")
        monkeypatch.setenv("SECRET_KEY", "strong-production-key-for-testing-32chars!")
        settings = get_settings()
        assert isinstance(settings, ProductionSettings)

    def test_get_settings_testing(self, monkeypatch):
        """CFG-03: get_settings() with ENV=testing returns TestingSettings."""
        monkeypatch.setenv("ENV", "testing")
        settings = get_settings()
        assert isinstance(settings, TestingSettings)

    def test_get_settings_default_is_development(self, monkeypatch):
        """CFG-01 variant: get_settings() defaults to DevelopmentSettings when ENV unset."""
        monkeypatch.delenv("ENV", raising=False)
        settings = get_settings()
        assert isinstance(settings, DevelopmentSettings)

    def test_get_settings_unknown_env_defaults_development(self, monkeypatch):
        """CFG-01 variant: Unknown ENV falls back to DevelopmentSettings."""
        monkeypatch.setenv("ENV", "nonexistent")
        settings = get_settings()
        assert isinstance(settings, DevelopmentSettings)


class TestDevelopmentConfig:
    """Tests for DevelopmentSettings attributes (CFG-10 through CFG-13)."""

    @pytest.fixture
    def config(self, monkeypatch):
        """Create DevelopmentSettings isolated from .env and local env vars."""
        monkeypatch.delenv("LOG_FORMAT", raising=False)
        return DevelopmentSettings(_env_file=None)  # type: ignore[call-arg]

    def test_debug_is_true(self, config):
        """CFG-10: Development DEBUG is True."""
        assert config.DEBUG is True

    def test_sqlalchemy_echo_is_true(self, config):
        """CFG-11: Development SQLALCHEMY_ECHO is True."""
        assert config.SQLALCHEMY_ECHO is True

    def test_log_level_is_debug(self, config):
        """CFG-12: Development LOG_LEVEL is DEBUG."""
        assert config.LOG_LEVEL == "DEBUG"

    def test_log_format_is_console(self, config):
        """CFG-13: Development LOG_FORMAT is console."""
        assert config.LOG_FORMAT == "console"


class TestProductionConfig:
    """Tests for ProductionSettings attributes (CFG-20 through CFG-26)."""

    @pytest.fixture
    def config(self, monkeypatch):
        """Create ProductionSettings with a valid SECRET_KEY, isolated from .env."""
        monkeypatch.setenv("SECRET_KEY", "strong-production-key-for-testing-32chars!")
        return ProductionSettings(_env_file=None)  # type: ignore[call-arg]

    def test_debug_is_false(self, config):
        """CFG-20: Production DEBUG is False."""
        assert config.DEBUG is False

    def test_sqlalchemy_echo_is_false(self, config):
        """CFG-21: Production SQLALCHEMY_ECHO is False."""
        assert config.SQLALCHEMY_ECHO is False

    def test_log_level_is_info(self, config):
        """CFG-22: Production LOG_LEVEL is INFO."""
        assert config.LOG_LEVEL == "INFO"

    def test_log_format_is_json(self, config):
        """CFG-23: Production LOG_FORMAT is json."""
        assert config.LOG_FORMAT == "json"

    def test_log_backends_includes_console(self, config):
        """CFG-24: Production LOG_BACKENDS includes console."""
        assert "console" in config.LOG_BACKENDS

    def test_testing_is_false(self, config):
        """CFG-20 variant: Production TESTING is False."""
        assert config.TESTING is False


class TestTestingConfig:
    """Tests for TestingSettings attributes (CFG-30 through CFG-32)."""

    @pytest.fixture
    def config(self, monkeypatch):
        """Create TestingSettings isolated from .env and local DATABASE_URL."""
        monkeypatch.delenv("DATABASE_URL", raising=False)
        return TestingSettings(_env_file=None)  # type: ignore[call-arg]

    def test_testing_flag_is_true(self, config):
        """CFG-30: Testing TESTING flag is True."""
        assert config.TESTING is True

    def test_database_url_points_to_test_db(self, config):
        """CFG-31: Testing DATABASE_URL points to test database."""
        assert "boilerplate_test" in config.DATABASE_URL

    def test_sqlalchemy_echo_is_false(self, config):
        """CFG-32: Testing SQLALCHEMY_ECHO is False."""
        assert config.SQLALCHEMY_ECHO is False


class TestBaseConfigDefaults:
    """Tests for base Settings default values (CFG-40 through CFG-48)."""

    @pytest.fixture
    def config(self, monkeypatch):
        """Create base Settings isolated from .env and local DATABASE_URL."""
        monkeypatch.delenv("DATABASE_URL", raising=False)
        return Settings(_env_file=None)  # type: ignore[call-arg]

    def test_repository_implementation_default(self, config):
        """CFG-40: REPOSITORY_IMPLEMENTATION defaults to postgresql."""
        assert config.REPOSITORY_IMPLEMENTATION == "postgresql"

    def test_pool_size_default(self, config):
        """CFG-41: DATABASE_POOL_SIZE defaults to 10."""
        assert config.DATABASE_POOL_SIZE == 10

    def test_max_overflow_default(self, config):
        """CFG-42: DATABASE_MAX_OVERFLOW defaults to 20."""
        assert config.DATABASE_MAX_OVERFLOW == 20

    def test_pool_timeout_default(self, config):
        """CFG-43: DATABASE_POOL_TIMEOUT defaults to 30."""
        assert config.DATABASE_POOL_TIMEOUT == 30

    def test_pool_recycle_default(self, config):
        """CFG-44: DATABASE_POOL_RECYCLE defaults to 3600."""
        assert config.DATABASE_POOL_RECYCLE == 3600

    def test_cors_origins_default(self, config):
        """CFG-46: CORS_ORIGINS includes localhost origins."""
        assert "http://localhost:3000" in config.CORS_ORIGINS
        assert "http://localhost:8080" in config.CORS_ORIGINS

    def test_testing_default_is_false(self, config):
        """Base config TESTING defaults to False."""
        assert config.TESTING is False

    def test_sync_database_url_property(self, monkeypatch):
        """sync_database_url replaces +asyncpg for Alembic."""
        monkeypatch.delenv("DATABASE_URL", raising=False)
        config = Settings(  # type: ignore[call-arg]
            _env_file=None,
            DATABASE_URL="postgresql+asyncpg://user:pass@localhost/testdb",
        )
        assert "+asyncpg" not in config.sync_database_url
        assert "postgresql://" in config.sync_database_url
