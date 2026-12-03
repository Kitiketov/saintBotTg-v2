from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.notifications.domain.job import Event
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.membership import Membership, Role


class PromoteMember:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor_id: UUID, room_id: UUID, member_id: UUID) -> Membership:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            room.require_registration_admin(actor_id)
            target = room.require_target(member_id)
            if target.role is Role.ADMIN:
                return target
            member = replace(target, role=Role.ADMIN)
            await self.uow.rooms.update_member(member)
            await self.uow.rooms.audit(
                room_id, actor_id, "admin_promoted", datetime.now(UTC), member_id=member.id
            )
            await self.uow.jobs.enqueue(
                room_id, (member.user_id,), Event.ADMIN_PROMOTED, datetime.now(UTC)
            )
            await self.uow.commit()
            return member
