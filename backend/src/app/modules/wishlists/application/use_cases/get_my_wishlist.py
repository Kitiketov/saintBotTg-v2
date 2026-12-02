from uuid import UUID

from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork
from app.modules.wishlists.domain.entities.wishlist import Wishlist


class GetMyWishlist:
    def __init__(self, uow: WishlistsUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, actor: UUID, room_id: UUID) -> Wishlist:
        async with self.uow:
            membership = await self.uow.wishlists.membership(actor, room_id)
            return await self.uow.wishlists.read(membership)
