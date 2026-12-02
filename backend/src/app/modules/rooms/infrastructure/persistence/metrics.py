import asyncio

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.infrastructure.observability.metrics import Metrics
from app.modules.rooms.domain.entities.membership import MembershipStatus
from app.modules.rooms.domain.entities.room import OPEN_STATUSES, RoomStatus
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.models import MembershipModel, RoomModel
from app.modules.wishlists.infrastructure.persistence.repository import wishlist_filled


async def collect_room_gauges(engine: AsyncEngine, metrics: Metrics) -> None:
    rooms_by_status = select(RoomModel.status, func.count()).group_by(RoomModel.status)
    open_room_activity = (
        select(
            func.count(),
            func.count().filter(wishlist_filled()),
            func.count().filter(AssignmentModel.gift_ready_at.is_not(None)),
        )
        .select_from(MembershipModel)
        .join(RoomModel, RoomModel.id == MembershipModel.room_id)
        .outerjoin(AssignmentModel, AssignmentModel.giver_membership_id == MembershipModel.id)
        .where(
            RoomModel.status.in_(OPEN_STATUSES),
            MembershipModel.status == MembershipStatus.ACTIVE,
            MembershipModel.participates,
        )
    )
    try:
        async with asyncio.timeout(1), engine.connect() as conn:
            rooms = {status: count for status, count in await conn.execute(rooms_by_status)}
            participants, wishlists, gifts = (await conn.execute(open_room_activity)).one()
    except (TimeoutError, SQLAlchemyError, OSError):
        unknown = float("nan")
        for status in RoomStatus:
            metrics.rooms.labels(status).set(unknown)
        metrics.active_participants.set(unknown)
        metrics.wishlists_filled.set(unknown)
        metrics.gifts_ready.set(unknown)
        return

    for status in RoomStatus:
        metrics.rooms.labels(status).set(rooms.get(status, 0))
    metrics.active_participants.set(participants)
    metrics.wishlists_filled.set(wishlists)
    metrics.gifts_ready.set(gifts)
