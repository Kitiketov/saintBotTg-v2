from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.selectable import Exists

from app.modules.media.domain.entities.media import Media
from app.modules.media.infrastructure.persistence.models import MediaFileModel
from app.modules.media.infrastructure.persistence.repository import to_media
from app.modules.rooms.domain.entities.membership import MembershipStatus
from app.modules.rooms.domain.entities.room import RoomStatus, can_edit_wishlist
from app.modules.rooms.domain.errors import RoomConflict, RoomForbidden, RoomNotFound
from app.modules.rooms.infrastructure.persistence.models import MembershipModel, RoomModel
from app.modules.rooms.infrastructure.persistence.queries import has_active_member
from app.modules.wishlists.application.ports.repository import WishlistsRepository
from app.modules.wishlists.domain.entities.wishlist import ItemChanges, Wishlist, WishlistItem
from app.modules.wishlists.infrastructure.persistence.models import (
    WishlistItemMediaModel,
    WishlistItemModel,
    WishlistModel,
)


def wishlist_filled() -> Exists:
    has_items = (
        select(WishlistItemModel.id)
        .where(WishlistItemModel.wishlist_id == WishlistModel.id)
        .exists()
        .correlate(WishlistModel)
    )
    return (
        select(WishlistModel.id)
        .where(
            WishlistModel.membership_id == MembershipModel.id,
            or_(WishlistModel.comment.is_not(None), has_items),
        )
        .exists()
        .correlate(MembershipModel)
    )


def to_item(row: WishlistItemModel, media: list[Media]) -> WishlistItem:
    return WishlistItem(row.id, row.title, row.comment, row.url, row.position, tuple(media))


class SqlAlchemyWishlistsRepository(WishlistsRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def membership(self, actor: UUID, room_id: UUID, *, write: bool = False) -> UUID:
        if write:
            locked_room = await self.session.scalar(
                select(RoomModel.id)
                .where(RoomModel.id == room_id, has_active_member(actor))
                .with_for_update()
            )
            if locked_room is None:
                raise RoomNotFound
        result = await self.session.execute(
            select(MembershipModel.id, MembershipModel.participates, RoomModel.status)
            .join(RoomModel, RoomModel.id == MembershipModel.room_id)
            .where(
                MembershipModel.room_id == room_id,
                MembershipModel.user_id == actor,
                MembershipModel.status == MembershipStatus.ACTIVE,
            )
        )
        row = result.one_or_none()
        if row is None:
            raise RoomNotFound
        member_id, participates, status = row
        if write and not can_edit_wishlist(RoomStatus(status), participates):
            if not participates:
                raise RoomForbidden
            raise RoomConflict("room_closed", "Room is closed")
        return member_id

    async def room_for_item(self, actor: UUID, item_id: UUID) -> UUID:
        room_id = await self.session.scalar(
            select(MembershipModel.room_id)
            .join(WishlistModel, WishlistModel.membership_id == MembershipModel.id)
            .join(WishlistItemModel, WishlistItemModel.wishlist_id == WishlistModel.id)
            .where(
                WishlistItemModel.id == item_id,
                MembershipModel.user_id == actor,
                MembershipModel.status == MembershipStatus.ACTIVE,
            )
        )
        if room_id is None:
            raise RoomNotFound
        return room_id

    async def read(self, membership_id: UUID) -> Wishlist:
        records = await self.session.execute(
            select(WishlistModel.comment, WishlistItemModel, MediaFileModel)
            .select_from(WishlistModel)
            .outerjoin(WishlistItemModel, WishlistItemModel.wishlist_id == WishlistModel.id)
            .outerjoin(
                WishlistItemMediaModel, WishlistItemMediaModel.item_id == WishlistItemModel.id
            )
            .outerjoin(MediaFileModel, MediaFileModel.id == WishlistItemMediaModel.media_id)
            .where(WishlistModel.membership_id == membership_id)
            .order_by(
                WishlistItemModel.position, WishlistItemModel.id, WishlistItemMediaModel.position
            )
        )
        comment: str | None = None
        cards: dict[UUID, tuple[WishlistItemModel, list[Media]]] = {}
        for note, item, photo in records:
            comment = note
            if item is not None:
                _, media = cards.setdefault(item.id, (item, []))
                if photo is not None:
                    media.append(to_media(photo))
        return Wishlist(comment, tuple(to_item(item, media) for item, media in cards.values()))

    async def count_items(self, membership_id: UUID) -> int:
        return (
            await self.session.scalar(
                select(func.count(WishlistItemModel.id))
                .join(WishlistModel, WishlistModel.id == WishlistItemModel.wishlist_id)
                .where(WishlistModel.membership_id == membership_id)
            )
            or 0
        )

    async def _wishlist(self, membership_id: UUID, now: datetime) -> WishlistModel:
        row = await self.session.scalar(
            select(WishlistModel).where(WishlistModel.membership_id == membership_id)
        )
        if row is None:
            row = WishlistModel(id=uuid4(), membership_id=membership_id, updated_at=now)
            self.session.add(row)
            await self.session.flush()
        row.updated_at = now
        return row

    async def set_comment(self, membership_id: UUID, comment: str | None, now: datetime) -> None:
        row = await self._wishlist(membership_id, now)
        row.comment = (comment.strip() or None) if comment is not None else None

    async def _photo_refs(self, item_id: UUID) -> list[Media]:
        photos = await self.session.scalars(
            select(MediaFileModel)
            .join(WishlistItemMediaModel, WishlistItemMediaModel.media_id == MediaFileModel.id)
            .where(WishlistItemMediaModel.item_id == item_id)
            .order_by(WishlistItemMediaModel.position)
        )
        return [to_media(row) for row in photos]

    async def _replace_links(self, item_id: UUID, media_ids: tuple[UUID, ...]) -> None:
        await self.session.execute(
            delete(WishlistItemMediaModel).where(WishlistItemMediaModel.item_id == item_id)
        )
        self.session.add_all(
            [
                WishlistItemMediaModel(item_id=item_id, media_id=media_id, position=position)
                for position, media_id in enumerate(media_ids)
            ]
        )

    async def add(
        self, membership_id: UUID, item_id: UUID, title: str, changes: ItemChanges, now: datetime
    ) -> WishlistItem:
        wishlist = await self._wishlist(membership_id, now)
        position = changes.get("position")
        if position is None:
            latest = await self.session.scalar(
                select(func.max(WishlistItemModel.position)).where(
                    WishlistItemModel.wishlist_id == wishlist.id
                )
            )
            position = min(latest + 1, 2**53 - 1) if latest is not None else 0
        row = WishlistItemModel(
            id=item_id,
            wishlist_id=wishlist.id,
            title=title,
            comment=changes.get("comment"),
            url=changes.get("url"),
            position=position,
        )
        self.session.add(row)
        await self.session.flush()
        await self._replace_links(row.id, changes.get("media_ids", ()))
        return to_item(row, await self._photo_refs(row.id))

    async def _item(self, membership_id: UUID, item_id: UUID) -> WishlistItemModel:
        item = await self.session.scalar(
            select(WishlistItemModel)
            .join(WishlistModel, WishlistItemModel.wishlist_id == WishlistModel.id)
            .where(WishlistItemModel.id == item_id, WishlistModel.membership_id == membership_id)
        )
        if item is None:
            raise RoomNotFound
        return item

    async def get_item(self, membership_id: UUID, item_id: UUID) -> WishlistItem:
        return to_item(await self._item(membership_id, item_id), await self._photo_refs(item_id))

    async def edit(
        self, membership_id: UUID, item_id: UUID, changes: ItemChanges, now: datetime
    ) -> WishlistItem:
        item = await self._item(membership_id, item_id)
        if "title" in changes:
            item.title = changes["title"]
        if "comment" in changes:
            item.comment = changes["comment"]
        if "url" in changes:
            item.url = changes["url"]
        if "position" in changes:
            item.position = changes["position"]
        if "media_ids" in changes:
            await self._replace_links(item.id, changes["media_ids"])
        if changes:
            await self.session.execute(
                update(WishlistModel)
                .where(WishlistModel.id == item.wishlist_id)
                .values(updated_at=now)
            )
        return to_item(item, await self._photo_refs(item.id))

    async def remove(self, membership_id: UUID, item_id: UUID, now: datetime) -> None:
        item = await self._item(membership_id, item_id)
        await self.session.delete(item)
        await self.session.execute(
            update(WishlistModel).where(WishlistModel.id == item.wishlist_id).values(updated_at=now)
        )
