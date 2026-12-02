from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from app.modules.auth.domain.entities.telegram_identity import telegram_subject
from app.modules.users.presentation.dto.user import User


class TelegramLoginRequest(BaseModel):
    init_data: Annotated[str, Field(min_length=1)]


class BotSessionRequest(BaseModel):
    telegram_user_id: Annotated[str, Field(pattern=r"^[0-9]+$")]
    display_name: str = ""
    username: str | None = None

    @field_validator("telegram_user_id")
    @classmethod
    def canonical_subject(cls, value: str) -> str:
        return telegram_subject(value)


class BotSessionResponse(BaseModel):
    access_token: str = Field(repr=False)
    token_type: Literal["bearer"]
    expires_in: Annotated[int, Field(ge=1)]
    user: User
