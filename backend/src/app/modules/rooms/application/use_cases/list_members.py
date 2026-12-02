from uuid import UUID

from app.modules.rooms.application.use_cases.get_room import GetRoom
from app.modules.rooms.domain.entities.membership import Membership


class ListMembers:
    def __init__(self, get_room: GetRoom) -> None:
        self.get_room = get_room

    async def execute(self, actor_id: UUID, room_id: UUID) -> tuple[Membership, ...]:
        room = await self.get_room.execute(actor_id, room_id)
        return room.active_members
