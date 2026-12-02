from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.di import AppContainer
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.modules.notifications.application.ports.jobs import JobsUnitOfWork
from app.modules.notifications.application.ports.publications import PublicationsUnitOfWork
from app.modules.notifications.application.use_cases.manage_publication import (
    ManagePublication,
    PublicationOwner,
)
from app.modules.notifications.infrastructure.persistence.publications import SqlAlchemyPublications
from app.modules.notifications.infrastructure.persistence.queue import SqlAlchemyJobQueue


class SqlAlchemyJobsUnitOfWork(SqlAlchemyUnitOfWork, JobsUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.queue = SqlAlchemyJobQueue(session)


class SqlAlchemyPublicationsUnitOfWork(SqlAlchemyUnitOfWork, PublicationsUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.publications = SqlAlchemyPublications(session)


def attach_notifications(container: AppContainer, settings: Settings) -> None:
    container.share(PublicationOwner, PublicationOwner(settings.telegram_publication_owner_id))
    container.register(JobsUnitOfWork, SqlAlchemyJobsUnitOfWork)
    container.register(PublicationsUnitOfWork, SqlAlchemyPublicationsUnitOfWork)
    container.register(ManagePublication)
