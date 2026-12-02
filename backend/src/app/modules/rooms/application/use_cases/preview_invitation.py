from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.invitation import InvitationPreview


class PreviewInvitation:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, code: str) -> InvitationPreview:
        async with self.uow:
            invitation = await self.uow.rooms.invitation_for_code(code, datetime.now(UTC))
            room = await self.uow.rooms.get(invitation.room_id)
            return InvitationPreview(room.name, room.settings, room.can_join(actor_id))
