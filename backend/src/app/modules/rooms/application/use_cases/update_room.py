from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.room import Room, RoomSettings


class UpdateRoom:
    def __init__(self, uow: RoomsUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self, actor_id: UUID, room_id: UUID, name: str | None, settings: RoomSettings | None
    ) -> Room:
        async with self.uow:
            room = await self.uow.rooms.get(room_id, lock=True, member_user_id=actor_id)
            room.require_registration_admin(actor_id)
            updated = replace(
                room,
                name=name if name is not None else room.name,
                settings=settings if settings is not None else room.settings,
            )
            if updated != room:
                await self.uow.rooms.update_settings(updated)
                await self.uow.rooms.audit(room_id, actor_id, "settings_updated", datetime.now(UTC))
                await self.uow.commit()
            return updated
