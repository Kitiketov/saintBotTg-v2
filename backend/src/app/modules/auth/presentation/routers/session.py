from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.api.errors import ApiError, Error
from app.core.config import Settings
from app.di import inject
from app.infrastructure.rate_limit import BotSessionRateLimiter
from app.modules.auth.application.use_cases.issue_session import IssueSession
from app.modules.auth.application.use_cases.login_telegram import LoginTelegram
from app.modules.auth.application.use_cases.revoke_session import RevokeSession
from app.modules.auth.domain.entities.session import IssuedSession, SessionKind
from app.modules.auth.domain.entities.telegram_identity import (
    TelegramIdentity,
    clean_profile_text,
    public_telegram_username,
)
from app.modules.auth.presentation.dependencies import (
    SESSION_COOKIE,
    Actor,
    rate_limit_login,
    require_bot_service,
    require_cookie_origin,
)
from app.modules.auth.presentation.dto.session import (
    BotSessionRequest,
    BotSessionResponse,
    TelegramLoginRequest,
)
from app.modules.users.presentation.dto.user import User

router = APIRouter()


@router.post(
    "/api/v1/auth/telegram",
    operation_id="login_telegram",
    tags=["Auth"],
    dependencies=[Depends(rate_limit_login), Depends(require_cookie_origin)],
    responses={
        413: {"model": Error},
        401: {"model": Error},
        403: {"model": Error},
        429: {"model": Error},
        503: {"model": Error},
    },
)
async def login_telegram(
    body: TelegramLoginRequest,
    request: Request,
    response: Response,
    login: Annotated[LoginTelegram, Depends(inject(LoginTelegram))],
) -> User:
    session = await login.execute(body.init_data, request.cookies.get(SESSION_COOKIE))
    if isinstance(session, IssuedSession):
        response.set_cookie(
            SESSION_COOKIE,
            session.token,
            max_age=session.expires_in,
            secure=True,
            httponly=True,
            samesite="lax",
        )
    response.headers["Cache-Control"] = "no-store"
    return User.model_validate(session.user)


@router.post(
    "/internal/v1/auth/telegram",
    operation_id="exchange_bot_session",
    tags=["Internal"],
    dependencies=[Depends(require_bot_service)],
    responses={
        413: {"model": Error},
        401: {"model": Error},
        429: {"model": Error},
        503: {"model": Error},
    },
)
async def exchange_bot_session(
    body: BotSessionRequest,
    request: Request,
    response: Response,
    issuer: Annotated[IssueSession, Depends(inject(IssueSession))],
    limiter: Annotated[BotSessionRateLimiter, Depends(inject(BotSessionRateLimiter))],
    settings: Annotated[Settings, Depends(inject(Settings))],
) -> BotSessionResponse:
    retry_after = limiter.retry_after(
        request.url.path, body.telegram_user_id, settings.bot_auth_requests_per_minute
    )
    if retry_after:
        raise ApiError(
            429,
            "rate_limited",
            "Too many authentication attempts",
            headers={"Retry-After": str(retry_after)},
        )
    profile = (
        {"username": public_telegram_username(body.username) or ""}
        if "username" in body.model_fields_set
        else None
    )
    identity = TelegramIdentity(
        body.telegram_user_id, clean_profile_text(body.display_name), profile
    )
    session = await issuer.execute(identity, SessionKind.BEARER)
    response.headers["Cache-Control"] = "no-store"
    return BotSessionResponse(
        access_token=session.token,
        token_type="bearer",
        expires_in=session.expires_in,
        user=User.model_validate(session.user),
    )


@router.post(
    "/api/v1/auth/logout",
    operation_id="logout",
    tags=["Auth"],
    status_code=204,
    responses={401: {"model": Error}, 403: {"model": Error}, 503: {"model": Error}},
)
async def logout(
    session: Actor,
    revoke: Annotated[RevokeSession, Depends(inject(RevokeSession))],
) -> Response:
    await revoke.execute(session.id)
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    if session.kind is SessionKind.COOKIE:
        response.delete_cookie(SESSION_COOKIE, secure=True, httponly=True, samesite="lax")
    return response
