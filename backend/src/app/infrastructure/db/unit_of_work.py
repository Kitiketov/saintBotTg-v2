from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


class SqlAlchemyUnitOfWork(ABC):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> Self:
        if self._session is not None:
            raise RuntimeError("Unit of work is already active")
        session = self._session_factory()
        self._session = session
        try:
            self._init_repositories(session)
        except BaseException:
            await self._close(session)
            raise
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._close(self._active_session())

    async def commit(self) -> None:
        await self._active_session().commit()

    def _active_session(self) -> AsyncSession:
        if self._session is None:
            raise RuntimeError("Unit of work is inactive")
        return self._session

    async def _close(self, session: AsyncSession) -> None:
        try:
            # Closing the session rolls back any transaction that was not committed.
            await session.close()
        finally:
            self._session = None

    @abstractmethod
    def _init_repositories(self, session: AsyncSession) -> None:
        """Bind all repositories for this operation to the same session."""
