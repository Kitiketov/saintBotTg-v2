from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from app.modules.auth.application.ports.repository import AuthRepository


class AuthUnitOfWork(ABC):
    auth: AuthRepository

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
