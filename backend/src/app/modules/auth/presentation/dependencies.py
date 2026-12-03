from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, Request, Security
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer

from app.api.errors import ApiError
from app.core.config import Settings
from app.di import inject
from app.infrastructure.rate_limit import RequestRateLimiter
from app.modules.auth.application.errors import AuthUnavailable, InvalidCredentials
from app.modules.auth.application.use_cases.authenticate_session import AuthenticateSession
from app.modules.auth.domain.entities.session import AuthenticatedSession, SessionKind

SESSION_COOKIE = "santa_session"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
cookie_scheme = APIKeyCookie(name=SESSION_COOKIE, scheme_name="CookieSession", auto_error=False)
user_bearer_scheme = HTTPBearer(scheme_name="UserBearer", auto_error=False)
bot_service_scheme = HTTPBearer(scheme_name="BotServiceToken", auto_error=False)


def require_cookie_origin(
    request: Request, settings: Annotated[Settings, Depends(inject(Settings))]
) -> None:
    if settings.web_origin is None:
        raise AuthUnavailable
    if request.headers.getlist("origin") != [settings.web_origin]:
        raise ApiError(403, "invalid_origin", "Origin is not allowed")


async def require_bot_service(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bot_service_scheme)],
    settings: Annotated[Settings, Depends(inject(Settings))],
) -> None:
    if settings.bot_service_token is None:
        raise AuthUnavailable
    supplied = credentials.credentials if credentials else ""
    if not supplied.isascii() or not compare_digest(
        supplied, settings.bot_service_token.get_secret_value()
    ):
        raise InvalidCredentials


async def current_session(
    request: Request,
    cookie: Annotated[str | None, Security(cookie_scheme)],
    bearer: Annotated[HTTPAuthorizationCredentials | None, Security(user_bearer_scheme)],
    authenticate: Annotated[AuthenticateSession, Depends(inject(AuthenticateSession))],
    settings: Annotated[Settings, Depends(inject(Settings))],
) -> AuthenticatedSession:
    if bearer is not None:
        return await authenticate.execute(bearer.credentials, SessionKind.BEARER)
    if "authorization" in request.headers or cookie is None:
        raise InvalidCredentials
    if request.method not in SAFE_METHODS:
        require_cookie_origin(request, settings)
    return await authenticate.execute(cookie, SessionKind.COOKIE)


async def current_user_bearer(
    bearer: Annotated[HTTPAuthorizationCredentials | None, Security(user_bearer_scheme)],
    authenticate: Annotated[AuthenticateSession, Depends(inject(AuthenticateSession))],
) -> AuthenticatedSession:
    if bearer is None:
        raise InvalidCredentials
    return await authenticate.execute(bearer.credentials, SessionKind.BEARER)


Actor = Annotated[AuthenticatedSession, Depends(current_session)]
BearerActor = Annotated[AuthenticatedSession, Depends(current_user_bearer)]


async def rate_limit_login(
    request: Request,
    limiter: Annotated[RequestRateLimiter, Depends(inject(RequestRateLimiter))],
    settings: Annotated[Settings, Depends(inject(Settings))],
) -> None:
    peer = request.client.host if request.client else "unknown"
    retry_after = limiter.retry_after(request.url.path, peer, settings.auth_requests_per_minute)
    if retry_after:
        raise ApiError(
            429,
            "rate_limited",
            "Too many authentication attempts",
            headers={"Retry-After": str(retry_after)},
        )
