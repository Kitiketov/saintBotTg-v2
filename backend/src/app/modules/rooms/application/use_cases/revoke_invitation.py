from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork


class RevokeInvitation:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> None:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            room.require_registration_admin(actor_id)
            now = datetime.now(UTC)
            if await self.uow.rooms.revoke_invitation(room_id, now):
                await self.uow.rooms.audit(room_id, actor_id, "invitation_revoked", now)
                await self.uow.commit()
