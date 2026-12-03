from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.room import Room, RoomStatus
from app.modules.rooms.domain.errors import RoomConflict


class CompleteRoom:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> Room:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            member = room.require_admin(actor_id)
            if room.status is RoomStatus.COMPLETED:
                return room
            if not room.can_complete(member):
                raise RoomConflict("room_not_active", "Only an active room can be completed")
            now = datetime.now(UTC)
            await self.uow.rooms.close(room_id, RoomStatus.COMPLETED, now)
            await self.uow.rooms.revoke_invitation(room_id, now)
            await self.uow.rooms.audit(room_id, actor_id, "room_completed", now)
            await self.uow.commit()
            return replace(room, status=RoomStatus.COMPLETED)
