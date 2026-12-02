from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.di import AppContainer
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.observability.metrics import Metrics
from app.infrastructure.s3.storage import S3MediaStorage
from app.modules.media.application.ports.repository import MediaUnitOfWork
from app.modules.media.application.ports.storage import ImageProcessor, MediaStorage
from app.modules.media.application.use_cases.cleanup_media import CleanupMedia
from app.modules.media.application.use_cases.delete_media import DeleteMedia
from app.modules.media.application.use_cases.read_media import ReadMedia
from app.modules.media.application.use_cases.upload_media import UploadMedia
from app.modules.media.infrastructure.image import PillowImageProcessor
from app.modules.media.infrastructure.persistence.repository import SqlAlchemyMediaRepository


class SqlAlchemyMediaUnitOfWork(SqlAlchemyUnitOfWork, MediaUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.media = SqlAlchemyMediaRepository(session)


def attach_media(container: AppContainer, settings: Settings, metrics: Metrics) -> None:
    container.share(MediaStorage, S3MediaStorage(settings, metrics))  # type: ignore[type-abstract]
    container.share(
        ImageProcessor,  # type: ignore[type-abstract]
        PillowImageProcessor(settings.media_max_bytes),
    )
    container.register(MediaUnitOfWork, SqlAlchemyMediaUnitOfWork)
    for use_case in (UploadMedia, ReadMedia, DeleteMedia, CleanupMedia):
        container.register(use_case)
