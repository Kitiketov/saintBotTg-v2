from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.invitation_settings import InvitationSettings
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.invitation import Invitation


class RotateInvitation:
    def __init__(self, uow: RoomsUnitOfWork, invitations: InvitationSettings) -> None:
        self.uow = uow
        self.invitations = invitations

    async def execute(self, actor_id: UUID, room_id: UUID) -> Invitation:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            room.require_registration_admin(actor_id)
            self.invitations.require_sharing()
            now = datetime.now(UTC)
            await self.uow.rooms.revoke_invitation(room_id, now)
            invitation = await self.uow.rooms.issue_invitation(
                room_id, now, self.invitations.expiry(now)
            )
            await self.uow.rooms.audit(room_id, actor_id, "invitation_rotated", now)
            await self.uow.commit()
            return invitation
