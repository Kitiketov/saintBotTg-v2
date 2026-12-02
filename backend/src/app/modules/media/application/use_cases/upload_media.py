from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.modules.media.application.ports.repository import MediaUnitOfWork
from app.modules.media.application.ports.storage import ImageProcessor, MediaStorage
from app.modules.media.domain.entities.media import Media, StoredMedia
from app.modules.media.domain.errors import StorageUnavailable


class UploadMedia:
    def __init__(
        self, uow: MediaUnitOfWork, processor: ImageProcessor, storage: MediaStorage
    ) -> None:
        self.uow = uow
        self.processor = processor
        self.storage = storage

    async def execute(self, owner: UUID, data: bytes) -> Media:
        image = await self.processor.process(data)
        media_id = uuid4()
        media = Media(media_id, image.mime_type, len(image.data))
        stored = StoredMedia(media, f"wishlist/{media_id.hex}.jpg")
        now = datetime.now(UTC)
        async with self.uow:
            await self.uow.media.reserve(owner, stored, now, now + timedelta(hours=1))
            await self.uow.commit()

        await self.storage.put(stored.key, image)
        async with self.uow:
            if not await self.uow.media.publish(media_id, datetime.now(UTC) + timedelta(days=1)):
                raise StorageUnavailable
            await self.uow.commit()
        return media
