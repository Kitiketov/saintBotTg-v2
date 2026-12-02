from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.modules.rooms.domain.entities.room import RoomSettings


@dataclass(frozen=True, slots=True)
class Invitation:
    room_id: UUID
    code: str = field(repr=False)
    expires_at: datetime | None


@dataclass(frozen=True, slots=True)
class InvitationPreview:
    name: str
    settings: RoomSettings
    can_join: bool
