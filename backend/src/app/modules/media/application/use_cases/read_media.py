from uuid import UUID

from app.modules.media.application.ports.repository import MediaUnitOfWork
from app.modules.media.application.ports.storage import MediaStorage
from app.modules.media.domain.entities.media import ImageContent


class ReadMedia:
    def __init__(self, uow: MediaUnitOfWork, storage: MediaStorage) -> None:
        self.uow = uow
        self.storage = storage

    async def execute(self, actor: UUID, media_id: UUID) -> ImageContent:
        async with self.uow:
            stored = await self.uow.media.get_accessible(actor, media_id)
        data = await self.storage.get(stored.key, stored.media.size_bytes)
        return ImageContent(data, stored.media.mime_type)
