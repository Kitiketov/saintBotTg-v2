from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.assignment import Assignment, RevealedAssignment
from app.modules.rooms.domain.errors import RoomConflict


async def revealed_assignment(uow: RoomsUnitOfWork, assignment: Assignment) -> RevealedAssignment:
    if assignment.revealed_at is None:
        raise RoomConflict("envelope_sealed", "Open the envelope first")
    return RevealedAssignment(
        await uow.assignments.recipient(assignment.recipient_id),
        await uow.wishlists.read(assignment.recipient_id),
        assignment.state.gift_ready,
        assignment.revealed_at,
    )


class GetRecipient:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> RevealedAssignment:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, member_user_id=actor_id)
            member = room.require_member(actor_id)
            assignment = await self.uow.assignments.for_giver(room_id, member.id)
            return await revealed_assignment(self.uow, assignment)
