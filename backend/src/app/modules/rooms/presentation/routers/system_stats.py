from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from app.api.errors import Error
from app.di import inject
from app.modules.auth.domain.entities.session import AuthenticatedSession
from app.modules.auth.presentation.dependencies import current_user_bearer
from app.modules.rooms.application.use_cases.get_system_stats import GetSystemStats
from app.modules.rooms.presentation.dependencies import disable_caching

router = APIRouter(prefix="/internal/v1", dependencies=[Depends(disable_caching)])
Count = Annotated[int, Field(ge=0)]


class SystemStats(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    users: Count
    participants: Count
    rooms: Count
    started_games: Count


@router.get(
    "/stats",
    operation_id="get_system_stats",
    tags=["Internal"],
    responses={401: {"model": Error}, 403: {"model": Error}},
)
async def get_system_stats(
    actor: Annotated[AuthenticatedSession, Depends(current_user_bearer)],
    handler: Annotated[GetSystemStats, Depends(inject(GetSystemStats))],
) -> SystemStats:
    return SystemStats.model_validate(await handler.execute(actor.user.id))
