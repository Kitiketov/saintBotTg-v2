from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from app.core.idempotency import IdempotencyRepository
from app.modules.notifications.application.ports.jobs import JobWriter
from app.modules.rooms.application.ports.assignments import AssignmentsRepository
from app.modules.rooms.application.ports.repository import RoomsRepository
from app.modules.wishlists.application.ports.repository import WishlistsRepository


class RoomsUnitOfWork(ABC):
    rooms: RoomsRepository
    assignments: AssignmentsRepository
    jobs: JobWriter
    wishlists: WishlistsRepository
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
