from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from app.modules.rooms.domain.entities.invitation import Invitation
from app.modules.rooms.domain.entities.membership import Membership
from app.modules.rooms.domain.entities.room import Room, RoomScope, RoomStatus, RoomSummary
from app.modules.rooms.domain.entities.system_stats import SystemStats


class RoomsRepository(ABC):
    @abstractmethod
    async def system_stats(self, actor_id: UUID, admin_ids: tuple[str, ...]) -> SystemStats: ...

    @abstractmethod
    async def get(
        self, room_id: UUID, *, lock: bool = False, member_user_id: UUID | None = None
    ) -> Room: ...

    @abstractmethod
    async def list_for_user(
        self, actor_id: UUID, scope: RoomScope | None, limit: int, offset: int
    ) -> list[RoomSummary]: ...

    @abstractmethod
    async def create(self, room: Room, actor_id: UUID, now: datetime) -> None: ...

    @abstractmethod
    async def lock_creator_and_count_open_rooms(self, user_id: UUID) -> int: ...

    @abstractmethod
    async def update_settings(self, room: Room) -> None: ...

    @abstractmethod
    async def close(self, room_id: UUID, status: RoomStatus, now: datetime) -> None: ...

    @abstractmethod
    async def activate(self, room_id: UUID, now: datetime) -> None: ...

    @abstractmethod
    async def add_member(self, room_id: UUID, user_id: UUID, now: datetime) -> None: ...

    @abstractmethod
    async def update_member(self, member: Membership) -> None: ...

    @abstractmethod
    async def invitation_for_code(self, code: str, now: datetime) -> Invitation: ...

    @abstractmethod
    async def invitation_for_room(self, room_id: UUID, now: datetime) -> Invitation: ...

    @abstractmethod
    async def issue_invitation(self, room_id: UUID, now: datetime) -> Invitation: ...

    @abstractmethod
    async def revoke_invitation(self, room_id: UUID, now: datetime) -> bool: ...

    @abstractmethod
    async def audit(
        self,
        room_id: UUID,
        actor_id: UUID,
        action: str,
        now: datetime,
        *,
        member_id: UUID | None = None,
    ) -> None: ...
