from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.notifications.domain.job import Event
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.membership import MembershipStatus, Role
from app.modules.rooms.domain.errors import RoomConflict


class RemoveMember:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID, member_id: UUID) -> None:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            room.require_registration_admin(actor_id)
            target = room.require_target(member_id)
            if target.role is Role.ADMIN:
                raise RoomConflict(
                    "admin_removal_requires_demotion", "Demote the administrator first"
                )
            now = datetime.now(UTC)
            await self.uow.rooms.update_member(
                replace(target, status=MembershipStatus.REMOVED, left_at=now)
            )
            await self.uow.rooms.audit(
                room_id, actor_id, "member_removed", now, member_id=target.id
            )
            await self.uow.jobs.enqueue(room_id, (target.user_id,), Event.MEMBER_REMOVED, now)
            await self.uow.commit()
