from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.room import RoomScope, RoomSummary


class ListRooms:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self, actor_id: UUID, scope: RoomScope | None, limit: int, offset: int
    ) -> list[RoomSummary]:
        async with self.uow:
            return await self.uow.rooms.list_for_user(actor_id, scope, limit, offset)
