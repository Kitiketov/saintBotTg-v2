from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.exceptions import RequestValidationError
from python_multipart.exceptions import MultipartParseError
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartException
from starlette.types import Message

from app.api.dependencies import disable_caching
from app.api.errors import ApiError, Error, ValidationErrorBody
from app.core.config import Settings
from app.di import inject
from app.infrastructure.rate_limit import RequestRateLimiter
from app.modules.auth.presentation.dependencies import Actor
from app.modules.media.application.use_cases.delete_media import DeleteMedia
from app.modules.media.application.use_cases.read_media import ReadMedia
from app.modules.media.application.use_cases.upload_media import UploadMedia
from app.modules.media.domain.errors import ImageTooLarge, StorageUnavailable
from app.modules.media.presentation.dependencies import MediaLinks
from app.modules.media.presentation.dto.media import Media

router = APIRouter(
    prefix="/api/v1/media",
    tags=["Media"],
    dependencies=[Depends(disable_caching)],
    responses={401: {"model": Error}, 403: {"model": Error}, 404: {"model": Error}},
)

BODY_TOO_LARGE = "Media upload exceeds body size limit"


async def multipart_image(request: Request, limit: int) -> bytes:
    remaining = limit + 16 * 1024

    async def limited_receive() -> Message:
        nonlocal remaining
        message = await request.receive()
        if message["type"] == "http.request":
            remaining -= len(message.get("body", b""))
            if remaining < 0:
                # The multipart parser closes its temporary files on this exception.
                raise MultiPartException(BODY_TOO_LARGE)
        return message

    try:
        parsed = Request(request.scope, limited_receive)
        async with parsed.form(max_files=1, max_fields=0) as form:
            file = form.get("file")
            if isinstance(file, UploadFile):
                data = await file.read(limit + 1)
                if len(data) > limit:
                    raise ImageTooLarge
                return data
    except HTTPException as error:
        if error.detail == BODY_TOO_LARGE:
            raise ImageTooLarge from None
    except MultipartParseError:
        pass
    raise RequestValidationError(
        [{"type": "value_error", "loc": ("body", "file"), "msg": "Expected one multipart image"}]
    )


@router.post(
    "",
    status_code=201,
    operation_id="upload_media",
    responses={
        413: {"model": Error},
        415: {"model": Error},
        429: {"model": Error},
        422: {"model": ValidationErrorBody},
        503: {"model": Error},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "file": {"type": "string", "format": "binary"},
                        },
                        "required": ["file"],
                    }
                },
            },
        }
    },
)
async def upload_media(
    request: Request,
    actor: Actor,
    links: MediaLinks,
    settings: Annotated[Settings, Depends(inject(Settings))],
    limiter: Annotated[RequestRateLimiter, Depends(inject(RequestRateLimiter))],
    handler: Annotated[UploadMedia, Depends(inject(UploadMedia))],
) -> Media:
    retry = limiter.retry_after(
        "media_upload", str(actor.user.id), settings.media_upload_requests_per_minute
    )
    if retry:
        raise ApiError(429, "rate_limited", "Too many uploads", headers={"Retry-After": str(retry)})
    if settings.s3_bucket is None:
        raise StorageUnavailable
    data = await multipart_image(request, settings.media_max_bytes)
    return Media.from_record(await handler.execute(actor.user.id, data), links)


@router.get(
    "/{media_id}/content",
    operation_id="get_media_content",
    response_class=Response,
    responses={
        200: {"content": {"image/jpeg": {"schema": {"type": "string", "format": "binary"}}}},
        503: {"model": Error},
    },
)
async def get_media_content(
    media_id: UUID,
    actor: Actor,
    handler: Annotated[ReadMedia, Depends(inject(ReadMedia))],
) -> Response:
    image = await handler.execute(actor.user.id, media_id)
    return Response(
        image.data,
        media_type=image.mime_type,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.delete(
    "/{media_id}",
    status_code=204,
    operation_id="delete_media",
    responses={409: {"model": Error}},
)
async def delete_media(
    media_id: UUID,
    actor: Actor,
    handler: Annotated[DeleteMedia, Depends(inject(DeleteMedia))],
) -> None:
    await handler.execute(actor.user.id, media_id)
