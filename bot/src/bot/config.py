from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SANTA_",
        hide_input_in_errors=True,
        env_ignore_empty=True,
    )

    telegram_bot_token: SecretStr
    bot_service_token: SecretStr
    bot_backend_url: str = "http://api:8000"
    web_origin: str | None = None
    grafana_url: str | None = None
    telegram_publication_owner_id: Annotated[int, Field(gt=0)] | None = None
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    bot_api_timeout: Annotated[float, Field(gt=0, le=60)] = 10

    @field_validator("bot_backend_url", "web_origin")
    @classmethod
    def origin_only(cls, value: str | None) -> str | None:
        if value is None:
            return None
        url = urlsplit(value)
        if (
            url.scheme not in {"http", "https"}
            or not url.hostname
            or url.username is not None
            or value != f"{url.scheme}://{url.netloc}"
        ):
            raise ValueError("Expected an HTTP(S) origin without a path")
        _ = url.port
        return value

    @field_validator("web_origin")
    @classmethod
    def mini_app_https_only(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith("https://"):
            raise ValueError("Mini App origin must use HTTPS")
        return value

    @field_validator("grafana_url")
    @classmethod
    def grafana_https_only(cls, value: str | None) -> str | None:
        if value is not None:
            url = urlsplit(value)
            if url.scheme != "https" or not url.hostname or "@" in url.netloc:
                raise ValueError("Grafana URL must use HTTPS without credentials")
        return value
