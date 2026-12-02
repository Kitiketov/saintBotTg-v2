from datetime import datetime
from typing import Annotated, Self

from pydantic import AnyUrl, BaseModel, Field

from app.modules.rooms.domain.entities.invitation import Invitation as DomainInvitation
from app.modules.rooms.domain.entities.invitation import InvitationPreview as DomainPreview
from app.modules.rooms.domain.errors import InvitationUnavailable
from app.modules.rooms.presentation.dto.room import RoomSettings


class JoinRoomRequest(BaseModel):
    code: Annotated[str, Field(min_length=1, repr=False)]


class Invitation(BaseModel):
    code: str = Field(repr=False)
    share_url: AnyUrl = Field(repr=False)
    expires_at: datetime | None

    @classmethod
    def from_domain(cls, invitation: DomainInvitation, bot_username: str | None) -> Self:
        if bot_username is None:
            raise InvitationUnavailable
        return cls(
            code=invitation.code,
            share_url=AnyUrl(f"https://t.me/{bot_username}?start={invitation.code}"),
            expires_at=invitation.expires_at,
        )


class InvitationPreview(BaseModel):
    name: str
    settings: RoomSettings
    can_join: bool

    @classmethod
    def from_domain(cls, preview: DomainPreview) -> Self:
        return cls(
            name=preview.name,
            settings=RoomSettings.from_domain(preview.settings),
            can_join=preview.can_join,
        )
