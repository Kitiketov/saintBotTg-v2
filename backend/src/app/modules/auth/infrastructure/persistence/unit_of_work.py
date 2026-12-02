from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.modules.auth.application.ports.unit_of_work import AuthUnitOfWork
from app.modules.auth.infrastructure.persistence.repository import SqlAlchemyAuthRepository


class SqlAlchemyAuthUnitOfWork(SqlAlchemyUnitOfWork, AuthUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.auth = SqlAlchemyAuthRepository(session)
