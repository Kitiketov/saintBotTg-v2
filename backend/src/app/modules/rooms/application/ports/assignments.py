from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from app.modules.rooms.domain.entities.assignment import Assignment
from app.modules.users.domain.entities.user import User


class AssignmentsRepository(ABC):
    @abstractmethod
    async def create(self, room_id: UUID, pairs: tuple[tuple[UUID, UUID], ...]) -> None: ...

    @abstractmethod
    async def for_giver(self, room_id: UUID, membership_id: UUID) -> Assignment: ...

    @abstractmethod
    async def reveal(self, assignment_id: UUID, now: datetime) -> None: ...

    @abstractmethod
    async def set_ready(self, assignment_id: UUID, at: datetime | None) -> None: ...

    @abstractmethod
    async def recipient(self, membership_id: UUID) -> User: ...
