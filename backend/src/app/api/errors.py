from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from app.core.idempotency import IdempotencyConflict
from app.modules.auth.application.errors import AuthUnavailable, InvalidCredentials
from app.modules.media.domain.errors import (
    ImageTooLarge,
    InvalidImage,
    MediaAttached,
    MediaNotFound,
    StorageUnavailable,
)
from app.modules.notifications.domain.publication import PublicationConflict, PublicationNotFound
from app.modules.rooms.domain.errors import (
    InvitationNotFound,
    InvitationUnavailable,
    ReminderLimited,
    RoomConflict,
    RoomForbidden,
    RoomNotFound,
)


class Error(BaseModel):
    code: str
    message: str


class ValidationErrorBody(BaseModel):
    detail: list[dict[str, object]]


class RequestBodyTooLarge(HTTPException):
    def __init__(self) -> None:
        super().__init__(413)


class ApiError(Exception):
    def __init__(
        self, status: int, code: str, message: str, headers: dict[str, str] | None = None
    ) -> None:
        self.status = status
        self.code = code
        self.message = message
        self.headers = headers or {}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            {"code": exc.code, "message": exc.message},
            status_code=exc.status,
            headers={"Cache-Control": "no-store", **exc.headers},
        )

    @app.exception_handler(PublicationNotFound)
    async def publication_not_found(request: Request, exc: PublicationNotFound) -> JSONResponse:
        return await api_error(request, ApiError(404, "publication_not_found", "Draft not found"))

    @app.exception_handler(RequestBodyTooLarge)
    async def body_too_large(request: Request, exc: RequestBodyTooLarge) -> JSONResponse:
        return await api_error(
            request, ApiError(413, "request_too_large", "Request body exceeds 256 KiB")
        )

    @app.exception_handler(PublicationConflict)
    async def publication_conflict(request: Request, exc: PublicationConflict) -> JSONResponse:
        return await api_error(request, ApiError(409, "publication_conflict", "Draft changed"))

    @app.exception_handler(IdempotencyConflict)
    async def idempotency_conflict(request: Request, exc: IdempotencyConflict) -> JSONResponse:
        return await api_error(
            request, ApiError(409, "idempotency_conflict", "Key was used with a different request")
        )

    @app.exception_handler(InvalidCredentials)
    async def invalid_credentials(request: Request, exc: InvalidCredentials) -> JSONResponse:
        return await api_error(request, ApiError(401, "unauthenticated", "Authentication failed"))

    @app.exception_handler(AuthUnavailable)
    async def auth_unavailable(request: Request, exc: AuthUnavailable) -> JSONResponse:
        return await api_error(
            request, ApiError(503, "auth_unavailable", "Authentication is unavailable")
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        detail = [
            {"loc": error["loc"], "type": error["type"], "msg": error["msg"]}
            for error in exc.errors()
        ]
        return JSONResponse(
            {"detail": detail}, status_code=422, headers={"Cache-Control": "no-store"}
        )

    @app.exception_handler(RoomNotFound)
    async def room_not_found(request: Request, exc: RoomNotFound) -> JSONResponse:
        return await api_error(request, ApiError(404, "room_not_found", "Room or member not found"))

    @app.exception_handler(RoomForbidden)
    async def room_forbidden(request: Request, exc: RoomForbidden) -> JSONResponse:
        return await api_error(request, ApiError(403, "forbidden", "Action is not allowed"))

    @app.exception_handler(RoomConflict)
    async def room_conflict(request: Request, exc: RoomConflict) -> JSONResponse:
        return await api_error(request, ApiError(409, exc.code, exc.message))

    @app.exception_handler(ReminderLimited)
    async def reminder_limited(request: Request, exc: ReminderLimited) -> JSONResponse:
        return await api_error(
            request,
            ApiError(
                429,
                "rate_limited",
                "A reminder was recently queued",
                headers={"Retry-After": str(exc.retry_after)},
            ),
        )

    @app.exception_handler(InvitationNotFound)
    async def invitation_not_found(request: Request, exc: InvitationNotFound) -> JSONResponse:
        return await api_error(
            request, ApiError(404, "invitation_not_found", "Invitation not found")
        )

    @app.exception_handler(InvitationUnavailable)
    async def invitation_unavailable(request: Request, exc: InvitationUnavailable) -> JSONResponse:
        return await api_error(
            request, ApiError(503, "invitation_unavailable", "Invitation sharing is unavailable")
        )

    @app.exception_handler(MediaNotFound)
    async def media_not_found(request: Request, exc: MediaNotFound) -> JSONResponse:
        return await api_error(request, ApiError(404, "media_not_found", "Media not found"))

    @app.exception_handler(MediaAttached)
    async def media_attached(request: Request, exc: MediaAttached) -> JSONResponse:
        return await api_error(request, ApiError(409, "media_attached", "Detach the image first"))

    @app.exception_handler(ImageTooLarge)
    async def image_too_large(request: Request, exc: ImageTooLarge) -> JSONResponse:
        return await api_error(request, ApiError(413, "image_too_large", "Image is too large"))

    @app.exception_handler(InvalidImage)
    async def invalid_image(request: Request, exc: InvalidImage) -> JSONResponse:
        return await api_error(
            request, ApiError(415, "invalid_image", "Unsupported or invalid image")
        )

    @app.exception_handler(StorageUnavailable)
    async def storage_unavailable(request: Request, exc: StorageUnavailable) -> JSONResponse:
        return await api_error(
            request, ApiError(503, "storage_unavailable", "Media storage unavailable")
        )
