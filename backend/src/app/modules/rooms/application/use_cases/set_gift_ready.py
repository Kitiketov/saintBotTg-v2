from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.assignment import AssignmentState
from app.modules.rooms.domain.entities.room import RoomStatus
from app.modules.rooms.domain.errors import RoomConflict


class SetGiftReady:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID, ready: bool) -> AssignmentState:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            member = room.require_member(actor_id)
            assignment = await self.uow.assignments.for_giver(room_id, member.id)
            if room.status is not RoomStatus.ACTIVE:
                raise RoomConflict("room_closed", "Room is closed")
            if assignment.revealed_at is None:
                raise RoomConflict("envelope_sealed", "Open the envelope first")
            if ready != assignment.state.gift_ready:
                await self.uow.assignments.set_ready(
                    assignment.id, datetime.now(UTC) if ready else None
                )
                await self.uow.commit()
            return AssignmentState(True, ready)
