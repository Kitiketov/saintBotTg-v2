from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.notifications.domain.job import Event
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.membership import MembershipStatus, Role
from app.modules.rooms.domain.entities.room import RoomStatus
from app.modules.rooms.domain.errors import RoomConflict


class LeaveRoom:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID) -> None:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            previous = room.find_user(actor_id)
            if previous is not None and previous.status is MembershipStatus.LEFT:
                return
            member = room.require_member(actor_id)
            room.require_registration()
            if not room.can_leave(member):
                raise RoomConflict("last_admin", "Transfer administration first")
            now = datetime.now(UTC)
            await self.uow.rooms.update_member(
                replace(member, status=MembershipStatus.LEFT, left_at=now)
            )
            await self.uow.rooms.audit(room_id, actor_id, "member_left", now, member_id=member.id)
            admins = tuple(
                m.user_id for m in room.active_members if m.role is Role.ADMIN and m.id != member.id
            )
            await self.uow.jobs.enqueue(room_id, admins, Event.MEMBER_LEFT, now)
            if room.is_last_admin(member):
                await self.uow.rooms.close(room_id, RoomStatus.CANCELLED, now)
                await self.uow.rooms.revoke_invitation(room_id, now)
                await self.uow.rooms.audit(room_id, actor_id, "room_cancelled", now)
            await self.uow.commit()
