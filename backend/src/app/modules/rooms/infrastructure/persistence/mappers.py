from app.modules.rooms.domain.entities.assignment import AssignmentState
from app.modules.rooms.domain.entities.invitation import Invitation
from app.modules.rooms.domain.entities.membership import Membership, MembershipStatus, Role
from app.modules.rooms.domain.entities.room import ExchangeType, Room, RoomSettings, RoomStatus
from app.modules.rooms.infrastructure.persistence.models import (
    InvitationModel,
    MembershipModel,
    RoomModel,
)


def to_settings(model: RoomModel) -> RoomSettings:
    return RoomSettings(
        model.budget_min,
        model.budget_max,
        model.currency,
        model.exchange_date,
        ExchangeType(model.exchange_type),
    )


def to_room(model: RoomModel, members: tuple[Membership, ...]) -> Room:
    return Room(model.id, model.name, RoomStatus(model.status), to_settings(model), members)


def to_member(
    model: MembershipModel,
    display_name: str,
    filled: bool,
    assignment: AssignmentState | None = None,
    telegram_username: str | None = None,
) -> Membership:
    return Membership(
        model.id,
        model.user_id,
        display_name,
        Role(model.role),
        model.participates,
        MembershipStatus(model.status),
        model.joined_at,
        model.left_at,
        filled,
        assignment,
        telegram_username,
    )


def to_invitation(model: InvitationModel) -> Invitation:
    return Invitation(model.room_id, model.code, model.expires_at)
