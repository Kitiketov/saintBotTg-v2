from dataclasses import dataclass
from uuid import UUID

from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.domain.entities.system_stats import SystemStats


@dataclass(frozen=True, slots=True)
class SystemAdmins:
    subjects: tuple[str, ...]


class GetSystemStats:
    def __init__(self, uow: RoomsUnitOfWork, admins: SystemAdmins) -> None:
        self.uow = uow
        self.admins = admins

    async def execute(self, actor_id: UUID) -> SystemStats:
        async with self.uow:
            return await self.uow.rooms.system_stats(actor_id, self.admins.subjects)
