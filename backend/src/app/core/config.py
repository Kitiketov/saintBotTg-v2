from typing import Annotated, Literal, Self
from urllib.parse import urlsplit

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SANTA_", hide_input_in_errors=True, env_ignore_empty=True
    )

    database_url: SecretStr
    db_pool_size: Annotated[int, Field(gt=0)] = 5
    db_max_overflow: Annotated[int, Field(ge=0)] = 10
    db_pool_timeout_seconds: Annotated[float, Field(gt=0)] = 30.0
    db_connect_timeout_seconds: Annotated[float, Field(gt=0)] = 10.0
    db_command_timeout_seconds: Annotated[float, Field(gt=0)] = 30.0
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    readiness_timeout_seconds: Annotated[float, Field(gt=0, le=10)] = 2.0
    telegram_bot_token: SecretStr | None = None
    bot_service_token: SecretStr | None = None
    web_origin: str | None = None
    telegram_init_data_max_age_seconds: Annotated[int, Field(gt=0, le=3600)] = 300
    web_session_ttl_seconds: Annotated[int, Field(gt=0, le=604800)] = 86400
    bot_session_ttl_seconds: Annotated[int, Field(gt=0, le=3600)] = 300
    auth_requests_per_minute: Annotated[int, Field(gt=0)] = 120
    bot_auth_requests_per_minute: Annotated[int, Field(gt=0)] = 120
    trusted_proxies: str = "127.0.0.1"
    telegram_bot_username: Annotated[str, Field(pattern=r"^[A-Za-z0-9_]{5,32}$")] | None = None
    telegram_mini_app_short_name: Annotated[str, Field(pattern=r"^[A-Za-z0-9_]{3,30}$")] | None = (
        None
    )
    invitation_ttl_seconds: Annotated[int, Field(gt=0, le=31_536_000)] | None = None
    invitation_requests_per_minute: Annotated[int, Field(gt=0)] = 30
    s3_bucket: str | None = None
    s3_endpoint_url: AnyHttpUrl | None = None
    s3_region: str = "us-east-1"
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None
    media_max_bytes: Annotated[int, Field(ge=1024, le=33_554_432)] = 8_388_608
    media_upload_requests_per_minute: Annotated[int, Field(gt=0)] = 12
    system_admin_telegram_ids: str = Field(default="", repr=False)
    telegram_publication_owner_id: Annotated[int, Field(gt=0, lt=2**52)] | None = Field(
        default=None, repr=False
    )

    @field_validator("system_admin_telegram_ids")
    @classmethod
    def validate_system_admin_ids(cls, value: str) -> str:
        subjects = tuple(subject.strip() for subject in value.split(",")) if value else ()
        if any(
            not subject.isascii()
            or not subject.isdecimal()
            or len(subject) > 16
            or not 0 < int(subject) < 2**52
            for subject in subjects
        ):
            raise ValueError("Expected a comma-separated list of Telegram user IDs")
        return ",".join(str(int(subject)) for subject in subjects)

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("Expected a PostgreSQL connection URL") from None
        if url.drivername != "postgresql+asyncpg" or not url.database:
            raise ValueError("Expected postgresql+asyncpg and a database name")
        return value

    @field_validator("web_origin")
    @classmethod
    def validate_web_origin(cls, value: str | None) -> str | None:
        if value is not None:
            parts = urlsplit(value)
            if (
                parts.scheme != "https"
                or not parts.hostname
                or parts.username is not None
                or value != f"https://{parts.netloc}"
            ):
                raise ValueError("Expected an HTTPS origin without a path")
            _ = parts.port
        return value

    @field_validator("bot_service_token")
    @classmethod
    def validate_bot_service_token(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None:
            token = value.get_secret_value()
            if len(token) < 32 or not token.isascii() or not token.isprintable() or " " in token:
                raise ValueError("Expected a service credential of at least 32 ASCII characters")
        return value

    @model_validator(mode="after")
    def validate_auth_configuration(self) -> Self:
        if self.telegram_bot_token is not None and not self.web_origin:
            raise ValueError("SANTA_WEB_ORIGIN is required for Telegram Mini App login")
        if self.bot_service_token is not None and self.bot_service_token == self.telegram_bot_token:
            raise ValueError("Bot service and Telegram API credentials must be distinct")
        if (self.s3_access_key_id is None) != (self.s3_secret_access_key is None):
            raise ValueError("Configure both S3 credentials or use the AWS credential chain")
        return self
