from datetime import UTC, datetime
from uuid import UUID

from app.modules.notifications.domain.job import Event
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.room import Room
from app.modules.rooms.domain.errors import RoomConflict
from app.modules.rooms.domain.services.draw import draw_pairs


class StartDraw:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> Room:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            admin = room.require_registration_admin(actor_id)
            if not room.can_start_draw(admin):
                raise RoomConflict(
                    "not_enough_participants", "At least two participants are required"
                )
            participants = room.participants
            now = datetime.now(UTC)
            await self.uow.assignments.create(
                room_id, draw_pairs(tuple(member.id for member in participants))
            )
            await self.uow.rooms.activate(room_id, now)
            await self.uow.rooms.revoke_invitation(room_id, now)
            await self.uow.jobs.enqueue(
                room_id, tuple(member.user_id for member in participants), Event.DRAW_STARTED, now
            )
            await self.uow.rooms.audit(room_id, actor_id, "draw_started", now)
            updated = await self.uow.rooms.get(room_id, member_user_id=actor_id)
            await self.uow.commit()
            return updated
