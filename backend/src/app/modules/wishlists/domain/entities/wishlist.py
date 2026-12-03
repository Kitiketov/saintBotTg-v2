from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

from app.modules.media.domain.entities.media import Media

MAX_WISHLIST_COMMENT_LENGTH = 400
MAX_WISHLIST_ITEMS = 20


@dataclass(frozen=True, slots=True)
class WishlistItem:
    id: UUID
    title: str
    comment: str | None
    url: str | None
    position: int
    media: tuple[Media, ...]


@dataclass(frozen=True, slots=True)
class Wishlist:
    comment: str | None = None
    items: tuple[WishlistItem, ...] = ()


class ItemChanges(TypedDict, total=False):
    title: str
    comment: str | None
    url: str | None
    position: int
    media_ids: tuple[UUID, ...]
