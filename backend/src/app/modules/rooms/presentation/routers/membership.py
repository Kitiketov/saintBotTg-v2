from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import disable_caching
from app.api.errors import Error
from app.di import inject
from app.modules.auth.presentation.dependencies import Actor
from app.modules.rooms.application.use_cases.demote_admin import DemoteAdmin
from app.modules.rooms.application.use_cases.leave_room import LeaveRoom
from app.modules.rooms.application.use_cases.list_members import ListMembers
from app.modules.rooms.application.use_cases.promote_member import PromoteMember
from app.modules.rooms.application.use_cases.remove_member import RemoveMember
from app.modules.rooms.application.use_cases.set_participation import SetParticipation
from app.modules.rooms.presentation.dto.room import Membership, ParticipationRequest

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


@router.post("/rooms/{room_id}/leave", status_code=204, operation_id="leave_room", tags=["Rooms"])
async def leave_room(
    room_id: UUID, actor: Actor, handler: Annotated[LeaveRoom, Depends(inject(LeaveRoom))]
) -> None:
    await handler.execute(actor.user.id, room_id)


@router.get("/rooms/{room_id}/members", operation_id="list_members", tags=["Rooms"])
async def list_members(
    room_id: UUID, actor: Actor, handler: Annotated[ListMembers, Depends(inject(ListMembers))]
) -> list[Membership]:
    members = await handler.execute(actor.user.id, room_id)
    return [Membership.from_domain(member) for member in members]


@router.delete(
    "/rooms/{room_id}/members/{member_id}",
    status_code=204,
    operation_id="remove_member",
    tags=["Rooms"],
)
async def remove_member(
    room_id: UUID,
    member_id: UUID,
    actor: Actor,
    handler: Annotated[RemoveMember, Depends(inject(RemoveMember))],
) -> None:
    await handler.execute(actor.user.id, room_id, member_id)


@router.put("/rooms/{room_id}/admins/{member_id}", operation_id="promote_member", tags=["Rooms"])
async def promote_member(
    room_id: UUID,
    member_id: UUID,
    actor: Actor,
    handler: Annotated[PromoteMember, Depends(inject(PromoteMember))],
) -> Membership:
    member = await handler.execute(actor.user.id, room_id, member_id)
    return Membership.from_domain(member)


@router.delete("/rooms/{room_id}/admins/{member_id}", operation_id="demote_admin", tags=["Rooms"])
async def demote_admin(
    room_id: UUID,
    member_id: UUID,
    actor: Actor,
    handler: Annotated[DemoteAdmin, Depends(inject(DemoteAdmin))],
) -> Membership:
    member = await handler.execute(actor.user.id, room_id, member_id)
    return Membership.from_domain(member)


@router.patch(
    "/rooms/{room_id}/participation",
    operation_id="set_participation",
    tags=["Rooms"],
    responses={413: {"model": Error}},
)
async def set_participation(
    room_id: UUID,
    actor: Actor,
    body: ParticipationRequest,
    handler: Annotated[SetParticipation, Depends(inject(SetParticipation))],
) -> Membership:
    member = await handler.execute(actor.user.id, room_id, body.participates)
    return Membership.from_domain(member)
