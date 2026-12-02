from datetime import UTC, datetime
from uuid import UUID

from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork
from app.modules.wishlists.domain.entities.wishlist import ItemChanges, WishlistItem


class AddWishlistItem:
    def __init__(self, uow: WishlistsUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self, actor: UUID, room_id: UUID, title: str, changes: ItemChanges
    ) -> WishlistItem:
        async with self.uow:
            membership = await self.uow.wishlists.membership(actor, room_id, write=True)
            await self.uow.media.lock_owned_ready(actor, changes.get("media_ids", ()))
            item = await self.uow.wishlists.add(membership, title, changes, datetime.now(UTC))
            await self.uow.commit()
            return item
