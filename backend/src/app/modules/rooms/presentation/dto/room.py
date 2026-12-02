from datetime import date
from decimal import Decimal
from typing import Annotated, Self, TypedDict
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, StringConstraints, model_validator

from app.modules.rooms.domain.entities.membership import (
    Membership as RoomMember,
)
from app.modules.rooms.domain.entities.membership import MembershipStatus, Role
from app.modules.rooms.domain.entities.room import ExchangeType, Room, RoomStatus, can_edit_wishlist
from app.modules.rooms.domain.entities.room import RoomSettings as DomainSettings
from app.modules.rooms.domain.entities.room import RoomSummary as Summary


def validate_room_name(value: str) -> str:
    if "\x00" in value or any(0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise ValueError("Invalid room name")
    return value


RoomName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=15),
    AfterValidator(validate_room_name),
]
Budget = Annotated[float, Field(ge=0, allow_inf_nan=False, strict=True)]


class RoomSettings(BaseModel):
    budget_min: Budget | None
    budget_max: Budget | None
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    exchange_date: date | None
    exchange_type: ExchangeType

    @model_validator(mode="after")
    def validate_settings(self) -> Self:
        self.to_domain()
        return self

    def to_domain(self) -> DomainSettings:
        return DomainSettings(
            Decimal(str(self.budget_min)) if self.budget_min is not None else None,
            Decimal(str(self.budget_max)) if self.budget_max is not None else None,
            self.currency,
            self.exchange_date,
            self.exchange_type,
        )

    @classmethod
    def from_domain(cls, settings: DomainSettings) -> Self:
        return cls(
            budget_min=float(settings.budget_min) if settings.budget_min is not None else None,
            budget_max=float(settings.budget_max) if settings.budget_max is not None else None,
            currency=settings.currency,
            exchange_date=settings.exchange_date,
            exchange_type=settings.exchange_type,
        )


class CreateRoomRequest(BaseModel):
    name: RoomName
    participates: bool
    settings: RoomSettings


class UpdateRoomRequest(TypedDict, total=False):
    name: RoomName
    settings: RoomSettings


class ParticipationRequest(BaseModel):
    participates: bool


class Membership(BaseModel):
    id: UUID
    user_id: UUID
    display_name: str
    role: Role
    participates: bool
    status: MembershipStatus
    wishlist_filled: bool
    telegram_username: str | None = None

    @classmethod
    def from_domain(cls, member: RoomMember) -> Self:
        return cls(
            id=member.id,
            user_id=member.user_id,
            display_name=member.display_name,
            role=member.role,
            participates=member.participates,
            status=member.status,
            wishlist_filled=member.wishlist_filled,
            telegram_username=member.telegram_username,
        )


class RoomStats(BaseModel):
    participants: Annotated[int, Field(ge=0)]
    wishlists_filled: Annotated[int, Field(ge=0)]
    gifts_ready: Annotated[int, Field(ge=0)]

    @classmethod
    def from_room(cls, room: Room) -> Self:
        participants = room.participants
        return cls(
            participants=len(participants),
            wishlists_filled=sum(member.wishlist_filled for member in participants),
            gifts_ready=sum(
                member.assignment is not None and member.assignment.gift_ready
                for member in participants
            ),
        )


class AssignmentState(BaseModel):
    revealed: bool
    gift_ready: bool


class Capabilities(BaseModel):
    start_draw: bool
    edit_settings: bool
    manage_members: bool
    manage_admins: bool
    edit_wishlist: bool
    reveal_recipient: bool
    mark_gift_ready: bool
    leave_room: bool
    rotate_invitation: bool
    complete_room: bool
    send_reminder: bool
    cancel_room: bool = False
    set_participation: bool = False
    revoke_invitation: bool = False


class RoomSummary(BaseModel):
    id: UUID
    name: str
    status: RoomStatus
    my_membership: Membership
    settings: RoomSettings

    @classmethod
    def from_domain(cls, summary: Summary) -> Self:
        return cls(
            id=summary.id,
            name=summary.name,
            status=summary.status,
            my_membership=Membership.from_domain(summary.my_membership),
            settings=RoomSettings.from_domain(summary.settings),
        )


class RoomDetail(RoomSummary):
    stats: RoomStats
    assignment: AssignmentState | None
    capabilities: Capabilities

    @classmethod
    def from_room(cls, room: Room, actor_id: UUID, sharing_available: bool) -> Self:
        summary = room.summary_for(actor_id)
        member = summary.my_membership
        can_manage = room.can_manage(member)
        assignment = member.assignment
        in_play = room.status is RoomStatus.ACTIVE
        return cls(
            id=summary.id,
            name=summary.name,
            status=summary.status,
            my_membership=Membership.from_domain(member),
            settings=RoomSettings.from_domain(summary.settings),
            stats=RoomStats.from_room(room),
            assignment=AssignmentState(
                revealed=assignment.revealed, gift_ready=assignment.gift_ready
            )
            if assignment is not None
            else None,
            capabilities=Capabilities(
                start_draw=room.can_start_draw(member),
                edit_settings=can_manage,
                manage_members=can_manage,
                manage_admins=can_manage,
                edit_wishlist=can_edit_wishlist(room.status, member.participates),
                reveal_recipient=in_play and assignment is not None and not assignment.revealed,
                mark_gift_ready=in_play and assignment is not None and assignment.revealed,
                leave_room=room.can_leave(member),
                rotate_invitation=can_manage and sharing_available,
                complete_room=room.can_complete(member),
                send_reminder=room.can_send_reminder(member),
                cancel_room=can_manage,
                set_participation=room.status is RoomStatus.REGISTRATION,
                revoke_invitation=can_manage,
            ),
        )
