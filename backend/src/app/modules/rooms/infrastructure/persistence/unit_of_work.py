from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.idempotency import SqlAlchemyIdempotencyRepository
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.modules.notifications.infrastructure.persistence.writer import SqlAlchemyJobWriter
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.infrastructure.persistence.assignments import SqlAlchemyAssignmentsRepository
from app.modules.rooms.infrastructure.persistence.repository import SqlAlchemyRoomsRepository
from app.modules.wishlists.infrastructure.persistence.repository import (
    SqlAlchemyWishlistsRepository,
)


class SqlAlchemyRoomsUnitOfWork(SqlAlchemyUnitOfWork, RoomsUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.rooms = SqlAlchemyRoomsRepository(session)
        self.assignments = SqlAlchemyAssignmentsRepository(session)
        self.jobs = SqlAlchemyJobWriter(session)
        self.wishlists = SqlAlchemyWishlistsRepository(session)
        self.creations = SqlAlchemyIdempotencyRepository(session)
