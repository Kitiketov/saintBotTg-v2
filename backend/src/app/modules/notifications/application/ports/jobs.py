from abc import ABC, abstractmethod
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from app.modules.notifications.domain.job import Delivery, Event, Job


class JobWriter(ABC):
    @abstractmethod
    async def enqueue(
        self,
        room_id: UUID,
        recipients: tuple[UUID, ...],
        event: Event,
        now: datetime,
    ) -> None: ...

    @abstractmethod
    async def latest_reminder(self, room_id: UUID) -> datetime | None: ...

    @abstractmethod
    async def wishlist_changed(self, membership_id: UUID, now: datetime) -> None: ...


class JobQueue(ABC):
    @abstractmethod
    async def claim(self, now: datetime) -> Job | None: ...

    @abstractmethod
    async def finish(self, job: Job, delivery: Delivery, now: datetime) -> bool: ...


class JobsUnitOfWork(ABC):
    queue: JobQueue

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


class NotificationSender(ABC):
    @abstractmethod
    async def send(self, job: Job) -> Delivery: ...
