from datetime import UTC, datetime
from uuid import UUID

from app.modules.media.application.ports.repository import MediaUnitOfWork


class DeleteMedia:
    def __init__(self, uow: MediaUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor: UUID, media_id: UUID) -> None:
        async with self.uow:
            await self.uow.media.queue_owned_delete(actor, media_id, datetime.now(UTC))
            await self.uow.commit()
