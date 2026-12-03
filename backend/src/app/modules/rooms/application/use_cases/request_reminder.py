from datetime import UTC, datetime, timedelta
from math import ceil
from uuid import UUID

from app.modules.notifications.domain.job import Event
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.errors import ReminderLimited, RoomConflict

REMINDER_COOLDOWN = timedelta(minutes=15)


class RequestReminder:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> None:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            admin = room.require_admin(actor_id)
            if not room.can_send_reminder(admin):
                raise RoomConflict("room_not_active", "Only active rooms can send reminders")
            now = datetime.now(UTC)
            previous = await self.uow.jobs.latest_reminder(room_id)
            if previous is not None and previous + REMINDER_COOLDOWN > now:
                raise ReminderLimited(ceil((previous + REMINDER_COOLDOWN - now).total_seconds()))
            await self.uow.jobs.enqueue(
                room_id, tuple(member.user_id for member in room.participants), Event.REMINDER, now
            )
            await self.uow.commit()
