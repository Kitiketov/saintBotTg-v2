from sqlalchemy.ext.asyncio import AsyncSession

from app.di import AppContainer
from app.infrastructure.db.idempotency import SqlAlchemyIdempotencyRepository
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.modules.media.infrastructure.persistence.repository import SqlAlchemyMediaRepository
from app.modules.notifications.infrastructure.persistence.writer import SqlAlchemyJobWriter
from app.modules.wishlists.application.ports.repository import WishlistsUnitOfWork
from app.modules.wishlists.application.use_cases.add_wishlist_item import AddWishlistItem
from app.modules.wishlists.application.use_cases.delete_wishlist_item import DeleteWishlistItem
from app.modules.wishlists.application.use_cases.get_my_wishlist import GetMyWishlist
from app.modules.wishlists.application.use_cases.update_my_wishlist import UpdateMyWishlist
from app.modules.wishlists.application.use_cases.update_wishlist_item import UpdateWishlistItem
from app.modules.wishlists.infrastructure.persistence.repository import (
    SqlAlchemyWishlistsRepository,
)


class SqlAlchemyWishlistsUnitOfWork(SqlAlchemyUnitOfWork, WishlistsUnitOfWork):
    def _init_repositories(self, session: AsyncSession) -> None:
        self.wishlists = SqlAlchemyWishlistsRepository(session)
        self.media = SqlAlchemyMediaRepository(session)
        self.jobs = SqlAlchemyJobWriter(session)
        self.creations = SqlAlchemyIdempotencyRepository(session)


def attach_wishlists(container: AppContainer) -> None:
    container.register(WishlistsUnitOfWork, SqlAlchemyWishlistsUnitOfWork)
    for use_case in (
        GetMyWishlist,
        UpdateMyWishlist,
        AddWishlistItem,
        UpdateWishlistItem,
        DeleteWishlistItem,
    ):
        container.register(use_case)
