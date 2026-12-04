from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.membership import MembershipStatus, Role
from app.modules.rooms.domain.entities.room import Room
from app.modules.rooms.domain.errors import InvitationNotFound, RoomConflict, RoomForbidden


class JoinRoom:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, code: str) -> Room:
        async with self.uow:
            invitation = await self.uow.rooms.invitation_for_code(code, datetime.now(UTC))
            room = await self.uow.rooms.get(invitation.room_id, lock=True)
            now = datetime.now(UTC)
            current = await self.uow.rooms.invitation_for_room(room.id, now)
            if current.code != invitation.code:
                raise InvitationNotFound
            member = room.find_user(actor_id)
            if member is not None and member.status is MembershipStatus.ACTIVE:
                return room
            room.require_registration()
            if member is not None and member.status is not MembershipStatus.LEFT:
                raise RoomForbidden
            if not room.has_member_capacity:
                raise RoomConflict("room_full", "This room has reached its member limit")
            if member is None:
                await self.uow.rooms.add_member(room.id, actor_id, now)
            else:
                await self.uow.rooms.update_member(
                    replace(
                        member,
                        role=Role.MEMBER,
                        participates=True,
                        status=MembershipStatus.ACTIVE,
                        joined_at=now,
                        left_at=None,
                    )
                )
            updated = await self.uow.rooms.get(room.id)
            await self.uow.commit()
            return updated
