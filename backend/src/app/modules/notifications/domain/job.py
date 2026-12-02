from dataclasses import dataclass
from enum import StrEnum
from typing import Any
from uuid import UUID


class Event(StrEnum):
    DRAW_STARTED = "draw_started"
    REMINDER = "reminder"
    WISHLIST_CHANGED = "wishlist_changed"
    ADMIN_PROMOTED = "admin_promoted"
    ADMIN_DEMOTED = "admin_demoted"
    MEMBER_REMOVED = "member_removed"
    MEMBER_LEFT = "member_left"
    BROADCAST = "broadcast"
    BROADCAST_REPORT = "broadcast_report"


class JobStatus(StrEnum):
    PENDING = "pending"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Job:
    id: UUID
    user_id: UUID
    event: Event
    chat_id: int
    attempts: int
    lease_token: UUID
    content: dict[str, Any] | None = None
    room_id: UUID | None = None
    room_name: str | None = None


@dataclass(frozen=True, slots=True)
class Delivery:
    error: str | None = None
    retryable: bool = False
    retry_after: int | None = None
