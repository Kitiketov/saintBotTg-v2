from fastapi import APIRouter, Depends

from app.api.dependencies import disable_caching
from app.api.errors import Error
from app.modules.auth.presentation.dependencies import Actor
from app.modules.users.presentation.dto.user import User

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


@router.get(
    "/me",
    operation_id="get_me",
    responses={401: {"model": Error}},
    dependencies=[Depends(disable_caching)],
)
async def get_me(session: Actor) -> User:
    return User.model_validate(session.user)
