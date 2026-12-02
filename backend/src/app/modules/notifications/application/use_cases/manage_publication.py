from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from app.modules.notifications.application.ports.publications import PublicationsUnitOfWork
from app.modules.notifications.domain.publication import Publication
from app.modules.rooms.domain.errors import RoomForbidden


@dataclass(frozen=True, slots=True)
class PublicationOwner:
    telegram_id: int | None


class ManagePublication:
    def __init__(self, uow: PublicationsUnitOfWork, owner: PublicationOwner) -> None:
        self.uow = uow
        self.owner = owner

    async def _authorize(self, actor: UUID) -> None:
        telegram_id = self.owner.telegram_id
        if telegram_id is None or not await self.uow.publications.belongs_to_telegram_user(
            actor, str(telegram_id)
        ):
            raise RoomForbidden

    async def authorize(self, actor: UUID) -> None:
        async with self.uow:
            await self._authorize(actor)

    async def get(self, actor: UUID, publication_id: UUID) -> Publication:
        async with self.uow:
            await self._authorize(actor)
            return await self.uow.publications.get(actor, publication_id, datetime.now(UTC))

    async def save(self, actor: UUID, publication: Publication) -> Publication:
        async with self.uow:
            await self._authorize(actor)
            saved = await self.uow.publications.save(actor, publication, datetime.now(UTC))
            await self.uow.commit()
            return saved

    async def delete(self, actor: UUID, publication_id: UUID, revision: int) -> None:
        async with self.uow:
            await self._authorize(actor)
            await self.uow.publications.delete(actor, publication_id, revision)
            await self.uow.commit()

    async def audience(self, actor: UUID) -> int:
        async with self.uow:
            await self._authorize(actor)
            return await self.uow.publications.audience()

    async def confirm(self, actor: UUID, publication_id: UUID, revision: int) -> Publication:
        async with self.uow:
            await self._authorize(actor)
            result = await self.uow.publications.confirm(
                actor, publication_id, revision, datetime.now(UTC)
            )
            await self.uow.commit()
            return result
