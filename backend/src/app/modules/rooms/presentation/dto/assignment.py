from datetime import datetime
from typing import Self

from pydantic import BaseModel

from app.modules.media.presentation.dependencies import MediaURL
from app.modules.rooms.domain.entities.assignment import RevealedAssignment as AssignmentRecord
from app.modules.users.presentation.dto.user import User
from app.modules.wishlists.presentation.dto.wishlist import Wishlist


class RevealedAssignment(BaseModel):
    recipient: User
    wishlist: Wishlist
    gift_ready: bool
    revealed_at: datetime
    recipient_telegram_username: str | None = None

    @classmethod
    def from_record(cls, record: AssignmentRecord, links: MediaURL) -> Self:
        return cls(
            recipient=User.model_validate(record.recipient),
            wishlist=Wishlist.from_record(record.wishlist, links),
            gift_ready=record.gift_ready,
            revealed_at=record.revealed_at,
            recipient_telegram_username=record.recipient.telegram_username,
        )


class GiftReadyRequest(BaseModel):
    ready: bool


class JobAccepted(BaseModel):
    accepted: bool
