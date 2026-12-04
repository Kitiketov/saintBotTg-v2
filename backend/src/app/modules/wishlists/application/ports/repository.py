from abc import ABC, abstractmethod
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from app.core.idempotency import IdempotencyRepository
from app.modules.media.application.ports.repository import MediaRepository
from app.modules.notifications.application.ports.jobs import JobWriter
from app.modules.wishlists.domain.entities.wishlist import ItemChanges, Wishlist, WishlistItem


class WishlistsRepository(ABC):
    @abstractmethod
    async def membership(self, actor: UUID, room_id: UUID, *, write: bool = False) -> UUID: ...

    @abstractmethod
    async def room_for_item(self, actor: UUID, item_id: UUID) -> UUID: ...

    @abstractmethod
    async def read(self, membership_id: UUID) -> Wishlist: ...

    @abstractmethod
    async def count_items(self, membership_id: UUID) -> int: ...

    @abstractmethod
    async def set_comment(
        self, membership_id: UUID, comment: str | None, now: datetime
    ) -> None: ...

    @abstractmethod
    async def add(
        self, membership_id: UUID, item_id: UUID, title: str, changes: ItemChanges, now: datetime
    ) -> WishlistItem: ...

    @abstractmethod
    async def get_item(self, membership_id: UUID, item_id: UUID) -> WishlistItem: ...

    @abstractmethod
    async def edit(
        self, membership_id: UUID, item_id: UUID, changes: ItemChanges, now: datetime
    ) -> WishlistItem: ...

    @abstractmethod
    async def remove(self, membership_id: UUID, item_id: UUID, now: datetime) -> None: ...


class WishlistsUnitOfWork(ABC):
    wishlists: WishlistsRepository
    media: MediaRepository
    jobs: JobWriter
    creations: IdempotencyRepository

    @abstractmethod
    async def __aenter__(self) -> Self: ...

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...
