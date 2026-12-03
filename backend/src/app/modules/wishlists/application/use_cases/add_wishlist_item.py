from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.idempotency import IdempotencyKey
from app.modules.rooms.domain.errors import RoomConflict
from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork
from app.modules.wishlists.domain.entities.wishlist import (
    MAX_WISHLIST_ITEMS,
    ItemChanges,
    WishlistItem,
)


class AddWishlistItem:
    def __init__(self, uow: WishlistsUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self,
        actor: UUID,
        room_id: UUID,
        title: str,
        changes: ItemChanges,
        *,
        notify: bool = False,
        attempt: IdempotencyKey | None = None,
    ) -> WishlistItem:
        item_id = uuid4()
        async with self.uow:
            if attempt is not None:
                existing_id = await self.uow.creations.reserve(
                    actor, f"wishlist:{room_id}", attempt, item_id
                )
                if existing_id is not None:
                    member = await self.uow.wishlists.membership(actor, room_id)
                    return await self.uow.wishlists.get_item(member, existing_id)
            membership = await self.uow.wishlists.membership(actor, room_id, write=True)
            if await self.uow.wishlists.count_items(membership) >= MAX_WISHLIST_ITEMS:
                raise RoomConflict("wishlist_full", "Wishlist has reached its gift limit")
            await self.uow.media.lock_owned_ready(actor, changes.get("media_ids", ()))
            now = datetime.now(UTC)
            item = await self.uow.wishlists.add(membership, item_id, title, changes, now)
            if notify:
                await self.uow.jobs.wishlist_changed(membership, now)
            await self.uow.commit()
            return item
