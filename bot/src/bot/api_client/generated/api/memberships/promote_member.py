from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.membership import Membership
from ...models.validation_error import ValidationError
from ...types import Response


def _get_kwargs(
    room_id: UUID,
    member_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/api/v1/rooms/{room_id}/admins/{member_id}".format(
            room_id=quote(str(room_id), safe=""),
            member_id=quote(str(member_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | Membership | ValidationError | None:
    if response.status_code == 200:
        response_200 = Membership.from_dict(response.json())

        return response_200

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
) -> Response[Error | Membership | ValidationError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    room_id: UUID,
    member_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Membership | ValidationError]:
    """Promote member

    Args:
        room_id (UUID):
        member_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Membership | ValidationError]
    """

    kwargs = _get_kwargs(
        room_id=room_id,
        member_id=member_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    room_id: UUID,
    member_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Membership | ValidationError | None:
    """Promote member

    Args:
        room_id (UUID):
        member_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Membership | ValidationError
    """

    return sync_detailed(
        room_id=room_id,
        member_id=member_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    room_id: UUID,
    member_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Membership | ValidationError]:
    """Promote member

    Args:
        room_id (UUID):
        member_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Membership | ValidationError]
    """

    kwargs = _get_kwargs(
        room_id=room_id,
        member_id=member_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    room_id: UUID,
    member_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Membership | ValidationError | None:
    """Promote member

    Args:
        room_id (UUID):
        member_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Membership | ValidationError
    """

    return (
        await asyncio_detailed(
            room_id=room_id,
            member_id=member_id,
            client=client,
        )
    ).parsed
