from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.application.ports.jobs import JobWriter
from app.modules.notifications.domain.job import Event, JobStatus
from app.modules.notifications.infrastructure.persistence.models import NotificationJobModel
from app.modules.rooms.domain.entities.membership import MembershipStatus
from app.modules.rooms.domain.entities.room import RoomStatus
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.models import MembershipModel, RoomModel


class SqlAlchemyJobWriter(JobWriter):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def enqueue(
        self, room_id: UUID, recipients: tuple[UUID, ...], event: Event, now: datetime
    ) -> None:
        if not recipients:
            return
        batch = room_id if event is Event.DRAW_STARTED else uuid4()
        await self.session.execute(
            insert(NotificationJobModel).on_conflict_do_nothing(
                index_elements=[NotificationJobModel.deduplication_key],
            ),
            [
                {
                    "id": uuid4(),
                    "room_id": room_id,
                    "user_id": recipient,
                    "event": event,
                    "status": JobStatus.PENDING,
                    "attempts": 0,
                    "created_at": now,
                    "next_attempt_at": now,
                    "deduplication_key": f"{event}:{batch}:{recipient}",
                }
                for recipient in recipients
            ],
        )

    async def latest_reminder(self, room_id: UUID) -> datetime | None:
        return await self.session.scalar(
            select(func.max(NotificationJobModel.created_at)).where(
                NotificationJobModel.room_id == room_id,
                NotificationJobModel.event == Event.REMINDER,
            )
        )

    async def wishlist_changed(self, membership_id: UUID, now: datetime) -> None:
        result = await self.session.execute(
            select(AssignmentModel.room_id, MembershipModel.user_id)
            .join(MembershipModel, MembershipModel.id == AssignmentModel.giver_membership_id)
            .join(RoomModel, RoomModel.id == AssignmentModel.room_id)
            .where(
                AssignmentModel.recipient_membership_id == membership_id,
                AssignmentModel.revealed_at.is_not(None),
                MembershipModel.status == MembershipStatus.ACTIVE,
                RoomModel.status == RoomStatus.ACTIVE,
            )
        )
        row = result.one_or_none()
        if row is not None:
            room_id, giver = row
            await self.enqueue(room_id, (giver,), Event.WISHLIST_CHANGED, now)
