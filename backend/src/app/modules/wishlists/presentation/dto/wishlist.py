from typing import Annotated, Self, TypedDict
from uuid import UUID

from pydantic import AfterValidator, AnyHttpUrl, BaseModel, Field, StringConstraints

from app.modules.media.presentation.dependencies import MediaURL
from app.modules.media.presentation.dto.media import Media
from app.modules.wishlists.domain.entities.wishlist import MAX_WISHLIST_COMMENT_LENGTH, ItemChanges
from app.modules.wishlists.domain.entities.wishlist import Wishlist as WishlistRecord
from app.modules.wishlists.domain.entities.wishlist import WishlistItem as ItemRecord


def valid_text(value: str) -> str:
    if "\x00" in value or any(0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise ValueError("Invalid text")
    return value


def unique_media(ids: list[UUID]) -> list[UUID]:
    if len(set(ids)) != len(ids):
        raise ValueError("Media IDs must be unique")
    return ids


UserText = Annotated[str, AfterValidator(valid_text)]
WishlistComment = Annotated[
    str, StringConstraints(max_length=MAX_WISHLIST_COMMENT_LENGTH), AfterValidator(valid_text)
]
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1), AfterValidator(valid_text)
]
Position = Annotated[int, Field(ge=0, le=2**53 - 1)]


class WishlistPatch(BaseModel):
    comment: WishlistComment | None


class ItemFields(TypedDict, total=False):
    comment: UserText | None
    url: AnyHttpUrl | None
    position: Position
    media_ids: Annotated[
        list[UUID],
        AfterValidator(unique_media),
        Field(max_length=5, json_schema_extra={"uniqueItems": True}),
    ]


class WishlistItemRequest(ItemFields):
    title: Title


class WishlistItemPatch(ItemFields, total=False):
    title: Title


def item_changes(values: WishlistItemRequest | WishlistItemPatch) -> ItemChanges:
    changes: ItemChanges = {}
    if "title" in values:
        changes["title"] = values["title"]
    if "comment" in values:
        changes["comment"] = values["comment"]
    if "url" in values:
        url = values["url"]
        changes["url"] = str(url) if url is not None else None
    if "position" in values:
        changes["position"] = values["position"]
    if "media_ids" in values:
        changes["media_ids"] = tuple(values["media_ids"])
    return changes


class WishlistItem(BaseModel):
    id: UUID
    title: str
    comment: str | None
    url: AnyHttpUrl | None
    position: Annotated[int, Field(ge=0)]
    media: list[Media]

    @classmethod
    def from_record(cls, record: ItemRecord, url_for: MediaURL) -> Self:
        return cls(
            id=record.id,
            title=record.title,
            comment=record.comment,
            url=AnyHttpUrl(record.url) if record.url is not None else None,
            position=record.position,
            media=[Media.from_record(media, url_for) for media in record.media],
        )


class Wishlist(BaseModel):
    comment: str | None
    items: list[WishlistItem]

    @classmethod
    def from_record(cls, record: WishlistRecord, url_for: MediaURL) -> Self:
        return cls(
            comment=record.comment,
            items=[WishlistItem.from_record(item, url_for) for item in record.items],
        )
