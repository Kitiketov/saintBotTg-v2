from datetime import datetime, timedelta
from typing import cast
from uuid import UUID, uuid4

from sqlalchemy import Select, String, delete, func, literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.infrastructure.persistence.models import UserIdentityModel
from app.modules.notifications.application.ports.publications import Publications
from app.modules.notifications.domain.job import Event, JobStatus
from app.modules.notifications.domain.publication import (
    Publication,
    PublicationConflict,
    PublicationKind,
    PublicationNotFound,
)
from app.modules.notifications.infrastructure.persistence.models import (
    NotificationJobModel,
    PublicationModel,
    TelegramChannelModel,
)

DRAFT_LIFETIME = timedelta(days=1)


def publication_view(row: PublicationModel) -> Publication:
    return Publication(
        row.id,
        row.revision,
        cast(PublicationKind, row.kind),
        row.room_id,
        row.content,
        row.confirmed_at,
        row.total,
    )


def audience_query() -> Select[UUID]:
    return (
        select(UserIdentityModel.user_id)
        .outerjoin(TelegramChannelModel, TelegramChannelModel.user_id == UserIdentityModel.user_id)
        .where(
            UserIdentityModel.provider == "telegram",
            TelegramChannelModel.reachable.is_not(False),
        )
    )


async def enqueue_report(session: AsyncSession, row: PublicationModel, now: datetime) -> None:
    await session.execute(
        insert(NotificationJobModel)
        .values(
            id=uuid4(),
            user_id=row.owner_id,
            publication_id=row.id,
            event=Event.BROADCAST_REPORT,
            status=JobStatus.PENDING,
            attempts=0,
            created_at=now,
            next_attempt_at=now,
            deduplication_key=f"broadcast_report:{row.id}",
        )
        .on_conflict_do_nothing(index_elements=[NotificationJobModel.deduplication_key])
    )


async def finish_recipient(
    session: AsyncSession,
    publication_id: UUID,
    failed: bool,
    now: datetime,
) -> None:
    row = (
        await session.scalars(
            update(PublicationModel)
            .where(PublicationModel.id == publication_id, PublicationModel.remaining > 0)
            .values(
                remaining=PublicationModel.remaining - 1,
                failed=PublicationModel.failed + int(failed),
            )
            .returning(PublicationModel)
        )
    ).one()
    if row.remaining == 0:
        await enqueue_report(session, row, now)


class SqlAlchemyPublications(Publications):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def is_admin(self, actor: UUID, subjects: tuple[str, ...]) -> bool:
        if not subjects:
            return False
        return (
            await self.session.scalar(
                select(UserIdentityModel.user_id).where(
                    UserIdentityModel.user_id == actor,
                    UserIdentityModel.provider == "telegram",
                    UserIdentityModel.provider_subject.in_(subjects),
                )
            )
        ) is not None

    async def _owned(
        self,
        actor: UUID,
        publication_id: UUID,
        *,
        lock: bool = False,
    ) -> PublicationModel:
        query = select(PublicationModel).where(
            PublicationModel.id == publication_id, PublicationModel.owner_id == actor
        )
        row = await self.session.scalar(query.with_for_update() if lock else query)
        if row is None:
            raise PublicationNotFound
        return row

    async def get(self, actor: UUID, publication_id: UUID, now: datetime) -> Publication:
        row = await self._owned(actor, publication_id)
        if row.confirmed_at is None and row.expires_at <= now:
            raise PublicationNotFound
        return publication_view(row)

    async def save(self, actor: UUID, publication: Publication, now: datetime) -> Publication:
        if publication.revision == 0:
            await self.session.execute(
                delete(PublicationModel).where(
                    PublicationModel.owner_id == actor,
                    PublicationModel.confirmed_at.is_(None),
                    PublicationModel.expires_at <= now,
                )
            )
            row = await self.session.scalar(
                insert(PublicationModel)
                .values(
                    id=publication.id,
                    owner_id=actor,
                    kind=publication.kind,
                    revision=1,
                    room_id=publication.room_id,
                    content=publication.content,
                    expires_at=now + DRAFT_LIFETIME,
                    total=0,
                    remaining=0,
                    failed=0,
                )
                .on_conflict_do_nothing(index_elements=[PublicationModel.id])
                .returning(PublicationModel)
            )
            if row is not None:
                return publication_view(row)
        row = await self._owned(actor, publication.id, lock=True)
        if (
            row.confirmed_at is not None
            or row.expires_at <= now
            or row.kind != publication.kind
            or row.revision != publication.revision
        ):
            raise PublicationConflict
        row.content = publication.content
        row.room_id = publication.room_id
        row.revision += 1
        row.expires_at = now + DRAFT_LIFETIME
        return publication_view(row)

    async def delete(self, actor: UUID, publication_id: UUID, revision: int) -> None:
        row = await self._owned(actor, publication_id, lock=True)
        if row.confirmed_at is not None or row.revision != revision:
            raise PublicationConflict
        await self.session.delete(row)

    async def audience(self) -> int:
        return int(
            await self.session.scalar(select(func.count()).select_from(audience_query().subquery()))
            or 0
        )

    async def confirm(
        self,
        actor: UUID,
        publication_id: UUID,
        revision: int,
        now: datetime,
    ) -> Publication:
        row = await self._owned(actor, publication_id, lock=True)
        if row.kind != "broadcast" or row.revision != revision:
            raise PublicationConflict
        if row.confirmed_at is not None:
            return publication_view(row)
        if row.expires_at <= now:
            raise PublicationNotFound
        audience = audience_query().subquery()
        queued = (
            insert(NotificationJobModel)
            .from_select(
                [
                    "id",
                    "user_id",
                    "publication_id",
                    "event",
                    "status",
                    "attempts",
                    "created_at",
                    "next_attempt_at",
                    "deduplication_key",
                ],
                select(
                    func.gen_random_uuid(),
                    audience.c.user_id,
                    literal(row.id),
                    literal(Event.BROADCAST),
                    literal(JobStatus.PENDING),
                    literal(0),
                    literal(now),
                    literal(now),
                    func.concat(f"broadcast:{row.id}:", audience.c.user_id.cast(String)),
                ),
            )
            .returning(NotificationJobModel.id)
            .cte()
        )
        row.total = int(await self.session.scalar(select(func.count()).select_from(queued)) or 0)
        row.remaining = row.total
        row.confirmed_at = now
        if row.total == 0:
            await enqueue_report(self.session, row, now)
        return publication_view(row)
