from datetime import UTC, datetime
from uuid import uuid4

from app.modules.rooms.application.invitation_settings import InvitationSettings
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.membership import Membership, MembershipStatus, Role
from app.modules.rooms.domain.entities.room import Room, RoomSettings, RoomStatus
from app.modules.users.domain.entities.user import User


class CreateRoom:
    def __init__(self, uow: RoomsUnitOfWork, invitations: InvitationSettings) -> None:
        self.uow = uow
        self.invitations = invitations

    async def execute(
        self, actor: User, name: str, participates: bool, settings: RoomSettings
    ) -> Room:
        now = datetime.now(UTC)
        owner = Membership(
            id=uuid4(),
            user_id=actor.id,
            display_name=actor.display_name,
            role=Role.ADMIN,
            participates=participates,
            status=MembershipStatus.ACTIVE,
            joined_at=now,
        )
        room = Room(uuid4(), name, RoomStatus.REGISTRATION, settings, (owner,))
        async with self.uow:
            await self.uow.rooms.create(room, actor.id, now)
            await self.uow.rooms.issue_invitation(room.id, now, self.invitations.expiry(now))
            await self.uow.commit()
        return room
