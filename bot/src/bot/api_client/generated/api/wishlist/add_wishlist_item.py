from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.validation_error import ValidationError
from ...models.wishlist_item import WishlistItem
from ...models.wishlist_item_request import WishlistItemRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    room_id: UUID,
    *,
    body: WishlistItemRequest,
    idempotency_key: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = idempotency_key

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/rooms/{room_id}/wishlist/items".format(
            room_id=quote(str(room_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ValidationError | WishlistItem | None:
    if response.status_code == 201:
        response_201 = WishlistItem.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = ValidationError.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ValidationError | WishlistItem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    room_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WishlistItemRequest,
    idempotency_key: str | Unset = UNSET,
) -> Response[Error | ValidationError | WishlistItem]:
    """Add wishlist item

     Reusing a creation key returns the current item if the actor still has access.

    Args:
        room_id (UUID):
        idempotency_key (str | Unset):
        body (WishlistItemRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ValidationError | WishlistItem]
    """

    kwargs = _get_kwargs(
        room_id=room_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    room_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WishlistItemRequest,
    idempotency_key: str | Unset = UNSET,
) -> Error | ValidationError | WishlistItem | None:
    """Add wishlist item

     Reusing a creation key returns the current item if the actor still has access.

    Args:
        room_id (UUID):
        idempotency_key (str | Unset):
        body (WishlistItemRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ValidationError | WishlistItem
    """

    return sync_detailed(
        room_id=room_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    room_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WishlistItemRequest,
    idempotency_key: str | Unset = UNSET,
) -> Response[Error | ValidationError | WishlistItem]:
    """Add wishlist item

     Reusing a creation key returns the current item if the actor still has access.

    Args:
        room_id (UUID):
        idempotency_key (str | Unset):
        body (WishlistItemRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ValidationError | WishlistItem]
    """

    kwargs = _get_kwargs(
        room_id=room_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    room_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WishlistItemRequest,
    idempotency_key: str | Unset = UNSET,
) -> Error | ValidationError | WishlistItem | None:
    """Add wishlist item

     Reusing a creation key returns the current item if the actor still has access.

    Args:
        room_id (UUID):
        idempotency_key (str | Unset):
        body (WishlistItemRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ValidationError | WishlistItem
    """

    return (
        await asyncio_detailed(
            room_id=room_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
