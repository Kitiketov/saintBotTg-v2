from datetime import UTC, datetime
from uuid import UUID

from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork


class DeleteWishlistItem:
    def __init__(self, uow: WishlistsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor: UUID, item_id: UUID) -> None:
        async with self.uow:
            room_id = await self.uow.wishlists.room_for_item(actor, item_id)
            membership = await self.uow.wishlists.membership(actor, room_id, write=True)
            await self.uow.wishlists.remove(membership, item_id, datetime.now(UTC))
            await self.uow.commit()
