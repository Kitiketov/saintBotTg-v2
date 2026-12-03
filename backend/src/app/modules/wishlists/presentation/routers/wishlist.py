from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import disable_caching
from app.api.errors import Error
from app.api.idempotency import CreateKey, creation_attempt
from app.di import inject
from app.modules.auth.domain.entities.session import SessionKind
from app.modules.auth.presentation.dependencies import Actor
from app.modules.media.presentation.dependencies import MediaLinks
from app.modules.wishlists.application.use_cases.add_wishlist_item import AddWishlistItem
from app.modules.wishlists.application.use_cases.delete_wishlist_item import DeleteWishlistItem
from app.modules.wishlists.application.use_cases.get_my_wishlist import GetMyWishlist
from app.modules.wishlists.application.use_cases.update_my_wishlist import UpdateMyWishlist
from app.modules.wishlists.application.use_cases.update_wishlist_item import UpdateWishlistItem
from app.modules.wishlists.presentation.dto.wishlist import (
    Wishlist,
    WishlistItem,
    WishlistItemPatch,
    WishlistItemRequest,
    WishlistPatch,
    item_changes,
)

router = APIRouter(
    prefix="/api/v1",
    tags=["Wishlist"],
    dependencies=[Depends(disable_caching)],
    responses={
        401: {"model": Error},
        403: {"model": Error},
        404: {"model": Error},
        409: {"model": Error},
    },
)


@router.get("/rooms/{room_id}/wishlist/me", operation_id="get_my_wishlist")
async def get_my_wishlist(
    links: MediaLinks,
    room_id: UUID,
    actor: Actor,
    handler: Annotated[GetMyWishlist, Depends(inject(GetMyWishlist))],
) -> Wishlist:
    wishlist = await handler.execute(actor.user.id, room_id)
    return Wishlist.from_record(wishlist, links)


@router.patch(
    "/rooms/{room_id}/wishlist/me",
    operation_id="update_my_wishlist",
    responses={413: {"model": Error}},
)
async def update_my_wishlist(
    links: MediaLinks,
    room_id: UUID,
    actor: Actor,
    body: WishlistPatch,
    handler: Annotated[UpdateMyWishlist, Depends(inject(UpdateMyWishlist))],
) -> Wishlist:
    wishlist = await handler.execute(
        actor.user.id,
        room_id,
        body.comment,
        notify=actor.kind is SessionKind.COOKIE,
    )
    return Wishlist.from_record(wishlist, links)


@router.post(
    "/rooms/{room_id}/wishlist/items",
    status_code=201,
    operation_id="add_wishlist_item",
    responses={413: {"model": Error}},
)
async def add_wishlist_item(
    links: MediaLinks,
    room_id: UUID,
    actor: Actor,
    body: WishlistItemRequest,
    handler: Annotated[AddWishlistItem, Depends(inject(AddWishlistItem))],
    idempotency_key: CreateKey = None,
) -> WishlistItem:
    item = await handler.execute(
        actor.user.id,
        room_id,
        body["title"],
        item_changes(body),
        notify=actor.kind is SessionKind.COOKIE,
        attempt=creation_attempt(idempotency_key, body),
    )
    return WishlistItem.from_record(item, links)


@router.patch(
    "/wishlist/items/{item_id}",
    operation_id="update_wishlist_item",
    responses={413: {"model": Error}},
)
async def update_wishlist_item(
    links: MediaLinks,
    item_id: UUID,
    actor: Actor,
    body: WishlistItemPatch,
    handler: Annotated[UpdateWishlistItem, Depends(inject(UpdateWishlistItem))],
) -> WishlistItem:
    item = await handler.execute(
        actor.user.id,
        item_id,
        item_changes(body),
        notify=actor.kind is SessionKind.COOKIE,
    )
    return WishlistItem.from_record(item, links)


@router.delete("/wishlist/items/{item_id}", status_code=204, operation_id="delete_wishlist_item")
async def delete_wishlist_item(
    item_id: UUID,
    actor: Actor,
    handler: Annotated[DeleteWishlistItem, Depends(inject(DeleteWishlistItem))],
) -> None:
    await handler.execute(actor.user.id, item_id, notify=actor.kind is SessionKind.COOKIE)
