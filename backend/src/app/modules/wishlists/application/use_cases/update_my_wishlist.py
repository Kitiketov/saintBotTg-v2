from datetime import UTC, datetime
from uuid import UUID

from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork
from app.modules.wishlists.domain.entities.wishlist import Wishlist


class UpdateMyWishlist:
    def __init__(self, uow: WishlistsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor: UUID, room_id: UUID, comment: str | None) -> Wishlist:
        async with self.uow:
            membership = await self.uow.wishlists.membership(actor, room_id, write=True)
            await self.uow.wishlists.set_comment(membership, comment, datetime.now(UTC))
            updated = await self.uow.wishlists.read(membership)
            await self.uow.commit()
            return updated
