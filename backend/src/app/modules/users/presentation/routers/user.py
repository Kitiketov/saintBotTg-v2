from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.errors import Error
from app.modules.auth.domain.entities.session import AuthenticatedSession
from app.modules.auth.presentation.dependencies import current_session
from app.modules.users.presentation.dto.user import User

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


@router.get("/me", operation_id="get_me", responses={401: {"model": Error}})
async def get_me(
    response: Response, session: Annotated[AuthenticatedSession, Depends(current_session)]
) -> User:
    response.headers["Cache-Control"] = "no-store"
    return User.model_validate(session.user)
