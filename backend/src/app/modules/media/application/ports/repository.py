from abc import ABC, abstractmethod
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from app.modules.media.domain.entities.media import StoredMedia


class MediaRepository(ABC):
    @abstractmethod
    async def reserve(
        self, owner: UUID, stored: StoredMedia, now: datetime, cleanup_at: datetime
    ) -> None: ...

    @abstractmethod
    async def publish(self, media_id: UUID, cleanup_at: datetime) -> bool: ...

    @abstractmethod
    async def get_accessible(self, actor: UUID, media_id: UUID) -> StoredMedia: ...

    @abstractmethod
    async def queue_owned_delete(self, actor: UUID, media_id: UUID, now: datetime) -> None: ...

    @abstractmethod
    async def lock_owned_ready(self, actor: UUID, media_ids: tuple[UUID, ...]) -> None: ...

    @abstractmethod
    async def claim_cleanup(self, now: datetime) -> StoredMedia | None: ...

    @abstractmethod
    async def finish_cleanup(self, media_id: UUID) -> None: ...


class MediaUnitOfWork(ABC):
    media: MediaRepository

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
