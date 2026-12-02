from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.selectable import Exists

from app.modules.media.application.ports.repository import MediaRepository
from app.modules.media.domain.entities.media import Media, MediaStatus, StoredMedia
from app.modules.media.domain.errors import MediaAttached, MediaNotFound
from app.modules.media.infrastructure.persistence.models import MediaFileModel
from app.modules.rooms.domain.entities.membership import MembershipStatus
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.models import MembershipModel
from app.modules.wishlists.infrastructure.persistence.models import (
    WishlistItemMediaModel,
    WishlistItemModel,
    WishlistModel,
)


def to_media(row: MediaFileModel) -> Media:
    return Media(row.id, row.mime_type, row.size_bytes)


class SqlAlchemyMediaRepository(MediaRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def reserve(
        self, owner: UUID, stored: StoredMedia, now: datetime, cleanup_at: datetime
    ) -> None:
        media = stored.media
        self.session.add(
            MediaFileModel(
                id=media.id,
                owner_id=owner,
                storage_key=stored.key,
                mime_type=media.mime_type,
                size_bytes=media.size_bytes,
                created_at=now,
                cleanup_at=cleanup_at,
                status=MediaStatus.UPLOADING,
                cleanup_attempts=0,
            )
        )

    async def publish(self, media_id: UUID, cleanup_at: datetime) -> bool:
        published = await self.session.scalar(
            update(MediaFileModel)
            .where(MediaFileModel.id == media_id, MediaFileModel.status == MediaStatus.UPLOADING)
            .values(status=MediaStatus.READY, cleanup_at=cleanup_at)
            .returning(MediaFileModel.id)
        )
        return published is not None

    @staticmethod
    def _attached() -> Exists:
        return (
            select(WishlistItemMediaModel.item_id)
            .where(WishlistItemMediaModel.media_id == MediaFileModel.id)
            .exists()
            .correlate(MediaFileModel)
        )

    async def get_accessible(self, actor: UUID, media_id: UUID) -> StoredMedia:
        active_attachment = (
            select(WishlistItemMediaModel.item_id)
            .join(WishlistItemModel, WishlistItemModel.id == WishlistItemMediaModel.item_id)
            .join(WishlistModel, WishlistModel.id == WishlistItemModel.wishlist_id)
            .join(MembershipModel, MembershipModel.id == WishlistModel.membership_id)
            .where(
                WishlistItemMediaModel.media_id == MediaFileModel.id,
                MembershipModel.user_id == actor,
                MembershipModel.status == MembershipStatus.ACTIVE,
            )
            .exists()
            .correlate(MediaFileModel)
        )
        revealed_attachment = (
            select(WishlistItemMediaModel.item_id)
            .join(WishlistItemModel, WishlistItemModel.id == WishlistItemMediaModel.item_id)
            .join(WishlistModel, WishlistModel.id == WishlistItemModel.wishlist_id)
            .join(
                AssignmentModel,
                AssignmentModel.recipient_membership_id == WishlistModel.membership_id,
            )
            .join(MembershipModel, MembershipModel.id == AssignmentModel.giver_membership_id)
            .where(
                WishlistItemMediaModel.media_id == MediaFileModel.id,
                AssignmentModel.revealed_at.is_not(None),
                MembershipModel.user_id == actor,
                MembershipModel.status == MembershipStatus.ACTIVE,
            )
            .exists()
            .correlate(MediaFileModel)
        )
        row = await self.session.scalar(
            select(MediaFileModel).where(
                MediaFileModel.id == media_id,
                MediaFileModel.status == MediaStatus.READY,
                or_(
                    (MediaFileModel.owner_id == actor) & or_(~self._attached(), active_attachment),
                    revealed_attachment,
                ),
            )
        )
        if row is None:
            raise MediaNotFound
        return StoredMedia(to_media(row), row.storage_key)

    async def _has_links(self, media_id: UUID) -> bool:
        return bool(
            await self.session.scalar(
                select(WishlistItemMediaModel.item_id)
                .where(WishlistItemMediaModel.media_id == media_id)
                .limit(1)
            )
        )

    async def queue_owned_delete(self, actor: UUID, media_id: UUID, now: datetime) -> None:
        row = await self.session.scalar(
            select(MediaFileModel)
            .where(
                MediaFileModel.id == media_id,
                MediaFileModel.owner_id == actor,
                MediaFileModel.status != MediaStatus.UPLOADING,
            )
            .with_for_update()
        )
        if row is None:
            raise MediaNotFound
        if await self._has_links(media_id):
            raise MediaAttached
        if row.status != MediaStatus.PENDING_DELETE:
            row.status = MediaStatus.PENDING_DELETE
            row.cleanup_at = now

    async def lock_owned_ready(self, actor: UUID, media_ids: tuple[UUID, ...]) -> None:
        if not media_ids:
            return
        rows = await self.session.scalars(
            select(MediaFileModel.id)
            .where(
                MediaFileModel.id.in_(media_ids),
                MediaFileModel.owner_id == actor,
                MediaFileModel.status == MediaStatus.READY,
            )
            .order_by(MediaFileModel.id)
            .with_for_update()
        )
        if len(rows.all()) != len(media_ids):
            raise MediaNotFound

    async def claim_cleanup(self, now: datetime) -> StoredMedia | None:
        row = await self.session.scalar(
            select(MediaFileModel)
            .where(MediaFileModel.cleanup_at <= now, ~self._attached())
            .order_by(MediaFileModel.cleanup_at, MediaFileModel.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        # A concurrent attach can commit just before we acquire the media row lock.
        if row is None or await self._has_links(row.id):
            return None
        row.status = MediaStatus.PENDING_DELETE
        row.cleanup_attempts = min(row.cleanup_attempts + 1, 8)
        delay = min(60 * 2 ** (row.cleanup_attempts - 1), 900)
        row.cleanup_at = now + timedelta(seconds=delay)
        return StoredMedia(to_media(row), row.storage_key)

    async def finish_cleanup(self, media_id: UUID) -> None:
        await self.session.execute(
            delete(MediaFileModel).where(
                MediaFileModel.id == media_id, MediaFileModel.status == MediaStatus.PENDING_DELETE
            )
        )
