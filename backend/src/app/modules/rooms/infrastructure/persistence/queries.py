from uuid import UUID

from sqlalchemy import select
from sqlalchemy.sql.selectable import Exists

from app.modules.rooms.domain.entities.membership import MembershipStatus
from app.modules.rooms.infrastructure.persistence.models import MembershipModel, RoomModel


def has_active_member(actor: UUID) -> Exists:
    return (
        select(MembershipModel.id)
        .where(
            MembershipModel.room_id == RoomModel.id,
            MembershipModel.user_id == actor,
            MembershipModel.status == MembershipStatus.ACTIVE,
        )
        .exists()
        .correlate(RoomModel)
    )
