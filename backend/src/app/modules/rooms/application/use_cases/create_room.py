from datetime import UTC, datetime
from uuid import uuid4

from app.core.idempotency import IdempotencyKey
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.membership import Membership, MembershipStatus, Role
from app.modules.rooms.domain.entities.room import (
    MAX_OPEN_CREATED_ROOMS,
    Room,
    RoomSettings,
    RoomStatus,
)
from app.modules.rooms.domain.errors import RoomConflict
from app.modules.users.domain.entities.user import User


class CreateRoom:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self,
        actor: User,
        name: str,
        participates: bool,
        settings: RoomSettings,
        *,
        attempt: IdempotencyKey | None = None,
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
            if attempt is not None:
                existing_id = await self.uow.creations.reserve(actor.id, "room", attempt, room.id)
                if existing_id is not None:
                    existing = await self.uow.rooms.get(existing_id, member_user_id=actor.id)
                    existing.require_member(actor.id)
                    return existing
            if (
                await self.uow.rooms.lock_creator_and_count_open_rooms(actor.id)
                >= MAX_OPEN_CREATED_ROOMS
            ):
                raise RoomConflict(
                    "created_rooms_full", "The limit of open created rooms was reached"
                )
            await self.uow.rooms.create(room, actor.id, now)
            await self.uow.rooms.issue_invitation(room.id, now)
            await self.uow.commit()
        return room
