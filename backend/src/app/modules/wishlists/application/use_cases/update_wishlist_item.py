from datetime import UTC, datetime
from uuid import UUID

from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork
from app.modules.wishlists.domain.entities.wishlist import ItemChanges, WishlistItem


class UpdateWishlistItem:
    def __init__(self, uow: WishlistsUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self,
        actor: UUID,
        item_id: UUID,
        changes: ItemChanges,
        *,
        notify: bool = False,
    ) -> WishlistItem:
        async with self.uow:
            room_id = await self.uow.wishlists.room_for_item(actor, item_id)
            membership = await self.uow.wishlists.membership(actor, room_id, write=True)
            await self.uow.media.lock_owned_ready(actor, changes.get("media_ids", ()))
            before = await self.uow.wishlists.read(membership) if notify else None
            now = datetime.now(UTC)
            item = await self.uow.wishlists.edit(membership, item_id, changes, now)
            if before is not None and item not in before.items:
                await self.uow.jobs.wishlist_changed(membership, now)
            await self.uow.commit()
            return item
