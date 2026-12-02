from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.modules.auth.application.errors import AuthUnavailable, InvalidCredentials
from app.modules.rooms.domain.errors import (
    InvitationNotFound,
    InvitationUnavailable,
    RoomConflict,
    RoomForbidden,
    RoomNotFound,
)


class Error(BaseModel):
    code: str
    message: str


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
