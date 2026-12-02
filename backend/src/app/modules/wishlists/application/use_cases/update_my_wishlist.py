from datetime import UTC, datetime
from uuid import UUID

from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork
from app.modules.wishlists.domain.entities.wishlist import Wishlist


class UpdateMyWishlist:
    def __init__(self, uow: WishlistsUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self,
        actor: UUID,
        room_id: UUID,
        comment: str | None,
        *,
        notify: bool = False,
    ) -> Wishlist:
        async with self.uow:
            membership = await self.uow.wishlists.membership(actor, room_id, write=True)
            before = await self.uow.wishlists.read(membership) if notify else None
            now = datetime.now(UTC)
            await self.uow.wishlists.set_comment(membership, comment, now)
            updated = await self.uow.wishlists.read(membership)
            if before is not None and before.comment != updated.comment:
                await self.uow.jobs.wishlist_changed(membership, now)
            await self.uow.commit()
            return updated
