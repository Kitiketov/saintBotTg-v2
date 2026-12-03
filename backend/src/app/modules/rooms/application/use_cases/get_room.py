from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.room import Room


class GetRoom:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> Room:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, member_user_id=actor_id)
            room.require_member(actor_id)
            return room
