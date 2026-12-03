from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.room import Room, RoomStatus


class CancelRoom:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> Room:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            room.require_admin(actor_id)
            if room.status is RoomStatus.CANCELLED:
                return room
            room.require_registration()
            now = datetime.now(UTC)
            await self.uow.rooms.close(room_id, RoomStatus.CANCELLED, now)
            await self.uow.rooms.revoke_invitation(room_id, now)
            await self.uow.rooms.audit(room_id, actor_id, "room_cancelled", now)
            await self.uow.commit()
            return replace(room, status=RoomStatus.CANCELLED)
