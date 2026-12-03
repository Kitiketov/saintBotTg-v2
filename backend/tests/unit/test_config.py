import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings


def test_config_reads_environment_and_redacts_database_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SANTA_DATABASE_URL", "postgresql+asyncpg://santa:private@db/santa")
    monkeypatch.delenv("SANTA_LOG_LEVEL", raising=False)
    monkeypatch.delenv("SANTA_READINESS_TIMEOUT_SECONDS", raising=False)
    monkeypatch.setenv("SANTA_DB_POOL_SIZE", "7")
    monkeypatch.setenv("SANTA_DB_MAX_OVERFLOW", "0")
    monkeypatch.setenv("SANTA_DB_COMMAND_TIMEOUT_SECONDS", "3.5")
    settings = Settings()

    assert settings.log_level == "INFO"
    assert settings.readiness_timeout_seconds == 2.0
    assert settings.db_pool_size == 7
    assert settings.db_max_overflow == 0
    assert settings.db_command_timeout_seconds == 3.5
    assert "private" not in repr(settings)


def test_invalid_database_url_is_rejected_without_exposing_credentials() -> None:
    with pytest.raises(ValidationError, match=r"Expected postgresql\+asyncpg") as error:
        Settings(database_url=SecretStr("postgresql://santa:private@db/santa"))

    assert "private" not in str(error.value)
