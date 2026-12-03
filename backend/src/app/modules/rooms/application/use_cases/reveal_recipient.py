from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.application.use_cases.get_recipient import revealed_assignment
from app.modules.rooms.domain.entities.assignment import RevealedAssignment
from app.modules.rooms.domain.entities.room import RoomStatus
from app.modules.rooms.domain.errors import RoomConflict


class RevealRecipient:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> RevealedAssignment:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            member = room.require_member(actor_id)
            assignment = await self.uow.assignments.for_giver(room_id, member.id)
            if assignment.revealed_at is not None:
                return await revealed_assignment(self.uow, assignment)
            if room.status is not RoomStatus.ACTIVE:
                raise RoomConflict("room_closed", "Room is closed")
            now = datetime.now(UTC)
            await self.uow.assignments.reveal(assignment.id, now)
            revealed = await revealed_assignment(self.uow, replace(assignment, revealed_at=now))
            await self.uow.commit()
            return revealed
