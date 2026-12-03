from typing import Annotated

from fastapi import Depends

from app.api.errors import ApiError
from app.core.config import Settings
from app.di import inject
from app.infrastructure.rate_limit import RequestRateLimiter
from app.modules.auth.presentation.dependencies import Actor
from app.modules.rooms.application.invitation_settings import InvitationSettings

InviteSettings = Annotated[InvitationSettings, Depends(inject(InvitationSettings))]


async def limit_invitation_attempts(
    actor: Actor,
    limiter: Annotated[RequestRateLimiter, Depends(inject(RequestRateLimiter))],
    settings: Annotated[Settings, Depends(inject(Settings))],
) -> None:
    retry_after = limiter.retry_after(
        "invitation_attempt", str(actor.user.id), settings.invitation_requests_per_minute
    )
    if retry_after:
        raise ApiError(
            429,
            "rate_limited",
            "Too many invitation attempts",
            headers={"Retry-After": str(retry_after)},
        )
