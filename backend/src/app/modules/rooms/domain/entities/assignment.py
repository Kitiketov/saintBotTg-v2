from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.users.domain.entities.user import User
from app.modules.wishlists.domain.entities.wishlist import Wishlist


@dataclass(frozen=True, slots=True)
class AssignmentState:
    revealed: bool
    gift_ready: bool


@dataclass(frozen=True, slots=True)
class Assignment:
    id: UUID
    recipient_id: UUID
    revealed_at: datetime | None
    gift_ready_at: datetime | None

    @property
    def state(self) -> AssignmentState:
        return AssignmentState(self.revealed_at is not None, self.gift_ready_at is not None)


@dataclass(frozen=True, slots=True)
class RevealedAssignment:
    recipient: User
    wishlist: Wishlist
    gift_ready: bool
    revealed_at: datetime
