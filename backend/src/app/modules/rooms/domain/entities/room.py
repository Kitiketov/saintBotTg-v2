from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from app.modules.rooms.domain.entities.membership import Membership, MembershipStatus, Role
from app.modules.rooms.domain.errors import RoomConflict, RoomForbidden, RoomNotFound


class RoomStatus(StrEnum):
    REGISTRATION = "registration"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ExchangeType(StrEnum):
    TOGETHER = "together"
    SECRET = "secret"


class RoomScope(StrEnum):
    ACTIVE = "active"
    HISTORY = "history"


OPEN_STATUSES = (RoomStatus.REGISTRATION, RoomStatus.ACTIVE)
CLOSED_STATUSES = (RoomStatus.COMPLETED, RoomStatus.CANCELLED)
MAX_OPEN_CREATED_ROOMS = 10
MAX_ACTIVE_ROOM_MEMBERS = 1_000


def can_edit_wishlist(status: RoomStatus, participates: bool) -> bool:
    return participates and status in OPEN_STATUSES


@dataclass(frozen=True, slots=True)
class RoomSettings:
    budget_min: Decimal | None
    budget_max: Decimal | None
    currency: str
    exchange_date: date | None
    exchange_type: ExchangeType

    def __post_init__(self) -> None:
        for bound in (self.budget_min, self.budget_max):
            if bound is not None and (not bound.is_finite() or bound < 0):
                raise ValueError("Budget bounds must be finite and nonnegative")
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_min > self.budget_max
        ):
            raise ValueError("Minimum budget cannot exceed maximum budget")


@dataclass(frozen=True, slots=True)
class RoomSummary:
    id: UUID
    name: str
    status: RoomStatus
    settings: RoomSettings
    my_membership: Membership


@dataclass(frozen=True, slots=True)
class Room:
    id: UUID
    name: str
    status: RoomStatus
    settings: RoomSettings
    memberships: tuple[Membership, ...]

    @property
    def active_members(self) -> tuple[Membership, ...]:
        return tuple(
            member for member in self.memberships if member.status is MembershipStatus.ACTIVE
        )

    def find_user(self, user_id: UUID) -> Membership | None:
        return next((member for member in self.memberships if member.user_id == user_id), None)

    def require_member(self, user_id: UUID) -> Membership:
        member = self.find_user(user_id)
        if member is None or member.status is not MembershipStatus.ACTIVE:
            raise RoomNotFound
        return member

    def require_target(self, member_id: UUID) -> Membership:
        target = next((member for member in self.active_members if member.id == member_id), None)
        if target is None:
            raise RoomNotFound
        return target

    def require_admin(self, user_id: UUID) -> Membership:
        member = self.require_member(user_id)
        if member.role is not Role.ADMIN:
            raise RoomForbidden
        return member

    def can_manage(self, member: Membership) -> bool:
        return member.role is Role.ADMIN and self.status is RoomStatus.REGISTRATION

    def require_registration(self) -> None:
        if self.status is not RoomStatus.REGISTRATION:
            raise RoomConflict("registration_closed", "Room registration is closed")

    def require_registration_admin(self, user_id: UUID) -> Membership:
        member = self.require_admin(user_id)
        self.require_registration()
        return member

    def can_complete(self, member: Membership) -> bool:
        return member.role is Role.ADMIN and self.status is RoomStatus.ACTIVE

    def summary_for(self, actor_id: UUID) -> RoomSummary:
        return RoomSummary(
            id=self.id,
            name=self.name,
            status=self.status,
            settings=self.settings,
            my_membership=self.require_member(actor_id),
        )

    def is_last_admin(self, member: Membership) -> bool:
        return member.role is Role.ADMIN and not any(
            other.role is Role.ADMIN and other.id != member.id for other in self.active_members
        )

    def can_leave(self, member: Membership) -> bool:
        if self.status is not RoomStatus.REGISTRATION:
            return False
        if not self.is_last_admin(member):
            return True
        return len(self.active_members) == 1

    @property
    def participants(self) -> tuple[Membership, ...]:
        return tuple(member for member in self.active_members if member.participates)

    def can_start_draw(self, member: Membership) -> bool:
        return self.can_manage(member) and len(self.participants) >= 2

    def can_send_reminder(self, member: Membership) -> bool:
        return self.can_complete(member) and bool(self.participants)

    def can_join(self, actor_id: UUID) -> bool:
        member = self.find_user(actor_id)
        return (
            self.status is RoomStatus.REGISTRATION
            and (member is None or member.status is MembershipStatus.LEFT)
            and self.has_member_capacity
        )

    @property
    def has_member_capacity(self) -> bool:
        return len(self.active_members) < MAX_ACTIVE_ROOM_MEMBERS
