from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import disable_caching
from app.api.errors import Error
from app.di import inject
from app.infrastructure.telegram_links import TelegramIdentity
from app.modules.auth.presentation.dependencies import Actor
from app.modules.rooms.application.use_cases.get_invitation import GetInvitation
from app.modules.rooms.application.use_cases.get_room import GetRoom
from app.modules.rooms.application.use_cases.join_room import JoinRoom
from app.modules.rooms.application.use_cases.preview_invitation import PreviewInvitation
from app.modules.rooms.application.use_cases.revoke_invitation import RevokeInvitation
from app.modules.rooms.application.use_cases.rotate_invitation import RotateInvitation
from app.modules.rooms.presentation.dependencies import (
    InviteSettings,
    limit_invitation_attempts,
)
from app.modules.rooms.presentation.dto.invitation import (
    Invitation,
    InvitationPreview,
    JoinRoomRequest,
)
from app.modules.rooms.presentation.dto.room import RoomDetail

router = APIRouter(
    prefix="/api/v1",
    dependencies=[Depends(disable_caching)],
    responses={
        401: {"model": Error},
        403: {"model": Error},
        404: {"model": Error},
        409: {"model": Error},
    },
)


@router.post(
    "/rooms/join",
    operation_id="join_room",
    tags=["Rooms"],
    dependencies=[Depends(limit_invitation_attempts)],
    responses={413: {"model": Error}, 429: {"model": Error}},
)
async def join_room(
    actor: Actor,
    settings: InviteSettings,
    body: JoinRoomRequest,
    handler: Annotated[JoinRoom, Depends(inject(JoinRoom))],
) -> RoomDetail:
    room = await handler.execute(actor.user.id, body.code)
    return RoomDetail.from_room(room, actor.user.id, settings.sharing_enabled)


@router.get(
    "/invitations/{code}/preview",
    operation_id="preview_invitation",
    tags=["Invitations"],
    dependencies=[Depends(limit_invitation_attempts)],
    responses={429: {"model": Error}},
)
async def preview_invitation(
    code: str,
    actor: Actor,
    handler: Annotated[PreviewInvitation, Depends(inject(PreviewInvitation))],
) -> InvitationPreview:
    preview = await handler.execute(actor.user.id, code)
    return InvitationPreview.from_domain(preview)


@router.get(
    "/rooms/{room_id}/invitation",
    operation_id="get_invitation",
    tags=["Invitations"],
    responses={503: {"model": Error}},
)
async def get_invitation(
    room_id: UUID,
    actor: Actor,
    identity: Annotated[TelegramIdentity, Depends(inject(TelegramIdentity))],
    handler: Annotated[GetInvitation, Depends(inject(GetInvitation))],
) -> Invitation:
    invitation = await handler.execute(actor.user.id, room_id)
    return Invitation.from_domain(invitation, await identity.get())


@router.post(
    "/rooms/{room_id}/invitation/rotate",
    operation_id="rotate_invitation",
    tags=["Invitations"],
    responses={503: {"model": Error}},
)
async def rotate_invitation(
    room_id: UUID,
    actor: Actor,
    identity: Annotated[TelegramIdentity, Depends(inject(TelegramIdentity))],
    handler: Annotated[RotateInvitation, Depends(inject(RotateInvitation))],
    access: Annotated[GetRoom, Depends(inject(GetRoom))],
) -> Invitation:
    room = await access.execute(actor.user.id, room_id)
    room.require_registration_admin(actor.user.id)
    links = await identity.get()
    invitation = await handler.execute(actor.user.id, room_id)
    return Invitation.from_domain(invitation, links)


@router.delete(
    "/rooms/{room_id}/invitation",
    status_code=204,
    operation_id="revoke_invitation",
    tags=["Invitations"],
)
async def revoke_invitation(
    room_id: UUID,
    actor: Actor,
    handler: Annotated[RevokeInvitation, Depends(inject(RevokeInvitation))],
) -> None:
    await handler.execute(actor.user.id, room_id)
