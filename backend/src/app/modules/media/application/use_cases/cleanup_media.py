from datetime import UTC, datetime

from app.modules.media.application.ports.repository import MediaUnitOfWork
from app.modules.media.application.ports.storage import MediaStorage


class CleanupMedia:
    def __init__(self, uow: MediaUnitOfWork, storage: MediaStorage) -> None:
        self.uow = uow
        self.storage = storage

    async def execute(self) -> bool:
        async with self.uow:
            claimed = await self.uow.media.claim_cleanup(datetime.now(UTC))
            if claimed is None:
                return False
            await self.uow.commit()

        await self.storage.delete(claimed.key)
        async with self.uow:
            await self.uow.media.finish_cleanup(claimed.media.id)
            await self.uow.commit()
        return True
