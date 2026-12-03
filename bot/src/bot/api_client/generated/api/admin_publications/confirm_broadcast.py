from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.broadcast_audience import BroadcastAudience
from ...models.confirm_broadcast_request import ConfirmBroadcastRequest
from ...models.error import Error
from ...models.validation_error import ValidationError
from ...types import Response


def _get_kwargs(
    publication_id: UUID,
    *,
    body: ConfirmBroadcastRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/internal/v1/admin/broadcasts/{publication_id}/confirm".format(
            publication_id=quote(str(publication_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BroadcastAudience | Error | ValidationError | None:
    if response.status_code == 202:
        response_202 = BroadcastAudience.from_dict(response.json())

        return response_202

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BroadcastAudience | Error | ValidationError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    publication_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ConfirmBroadcastRequest,
) -> Response[BroadcastAudience | Error | ValidationError]:
    """Confirm Broadcast

    Args:
        publication_id (UUID):
        body (ConfirmBroadcastRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BroadcastAudience | Error | ValidationError]
    """

    kwargs = _get_kwargs(
        publication_id=publication_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    publication_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ConfirmBroadcastRequest,
) -> BroadcastAudience | Error | ValidationError | None:
    """Confirm Broadcast

    Args:
        publication_id (UUID):
        body (ConfirmBroadcastRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BroadcastAudience | Error | ValidationError
    """

    return sync_detailed(
        publication_id=publication_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    publication_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ConfirmBroadcastRequest,
) -> Response[BroadcastAudience | Error | ValidationError]:
    """Confirm Broadcast

    Args:
        publication_id (UUID):
        body (ConfirmBroadcastRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BroadcastAudience | Error | ValidationError]
    """

    kwargs = _get_kwargs(
        publication_id=publication_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    publication_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ConfirmBroadcastRequest,
) -> BroadcastAudience | Error | ValidationError | None:
    """Confirm Broadcast

    Args:
        publication_id (UUID):
        body (ConfirmBroadcastRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BroadcastAudience | Error | ValidationError
    """

    return (
        await asyncio_detailed(
            publication_id=publication_id,
            client=client,
            body=body,
        )
    ).parsed
