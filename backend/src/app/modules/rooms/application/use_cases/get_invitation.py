from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.invitation_settings import InvitationSettings
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.invitation import Invitation


class GetInvitation:
    def __init__(self, uow: RoomsUnitOfWork, invitations: InvitationSettings) -> None:
        self.uow = uow
        self.invitations = invitations

    async def execute(self, actor_id: UUID, room_id: UUID) -> Invitation:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, member_user_id=actor_id)
            room.require_registration_admin(actor_id)
            self.invitations.require_sharing()
            return await self.uow.rooms.invitation_for_room(room_id, datetime.now(UTC))
