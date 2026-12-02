from sqlalchemy.ext.asyncio import AsyncSession

from app.di import AppContainer
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.modules.notifications.application.ports.jobs import JobsUnitOfWork
from app.modules.notifications.infrastructure.persistence.queue import SqlAlchemyJobQueue


class SqlAlchemyJobsUnitOfWork(SqlAlchemyUnitOfWork, JobsUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.queue = SqlAlchemyJobQueue(session)


def attach_notifications(container: AppContainer) -> None:
    container.register(JobsUnitOfWork, SqlAlchemyJobsUnitOfWork)
