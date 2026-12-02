from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from app.modules.rooms.domain.entities.assignment import AssignmentState


class Role(StrEnum):
    ADMIN = "admin"
    MEMBER = "member"


class MembershipStatus(StrEnum):
    ACTIVE = "active"
    LEFT = "left"
    REMOVED = "removed"


@dataclass(frozen=True, slots=True)
class Membership:
    id: UUID
    user_id: UUID
    display_name: str
    role: Role
    participates: bool
    status: MembershipStatus
    joined_at: datetime
    left_at: datetime | None = None
    wishlist_filled: bool = False
    assignment: AssignmentState | None = None
    telegram_username: str | None = None
