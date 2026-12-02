from abc import ABC, abstractmethod
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from app.modules.notifications.domain.publication import Publication


class Publications(ABC):
    @abstractmethod
    async def belongs_to_telegram_user(self, actor: UUID, subject: str) -> bool: ...

    @abstractmethod
    async def get(self, actor: UUID, publication_id: UUID, now: datetime) -> Publication: ...

    @abstractmethod
    async def save(self, actor: UUID, publication: Publication, now: datetime) -> Publication: ...

    @abstractmethod
    async def delete(self, actor: UUID, publication_id: UUID, revision: int) -> None: ...

    @abstractmethod
    async def audience(self) -> int: ...

    @abstractmethod
    async def confirm(
        self, actor: UUID, publication_id: UUID, revision: int, now: datetime
    ) -> Publication: ...


class PublicationsUnitOfWork(ABC):
    publications: Publications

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
