from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.infrastructure.persistence.repository import SqlAlchemyRoomsRepository


class SqlAlchemyRoomsUnitOfWork(SqlAlchemyUnitOfWork, RoomsUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.rooms = SqlAlchemyRoomsRepository(session)
