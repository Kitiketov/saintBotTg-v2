from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import disable_caching
from app.api.errors import Error
from app.api.idempotency import CreateKey, creation_attempt
from app.di import inject
from app.modules.auth.presentation.dependencies import Actor
from app.modules.rooms.application.use_cases.cancel_room import CancelRoom
from app.modules.rooms.application.use_cases.complete_room import CompleteRoom
from app.modules.rooms.application.use_cases.create_room import CreateRoom
from app.modules.rooms.application.use_cases.get_room import GetRoom
from app.modules.rooms.application.use_cases.list_rooms import ListRooms
from app.modules.rooms.application.use_cases.update_room import UpdateRoom
from app.modules.rooms.domain.entities.room import RoomScope
from app.modules.rooms.presentation.dependencies import InviteSettings
from app.modules.rooms.presentation.dto.room import (
    CreateRoomRequest,
    RoomDetail,
    RoomSummary,
    UpdateRoomRequest,
)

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


@router.get("/rooms", operation_id="list_rooms", tags=["Rooms"])
async def list_rooms(
    actor: Actor,
    handler: Annotated[ListRooms, Depends(inject(ListRooms))],
    scope: RoomScope | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[RoomSummary]:
    rooms = await handler.execute(actor.user.id, scope, limit, offset)
    return [RoomSummary.from_domain(room) for room in rooms]


@router.post(
    "/rooms",
    status_code=201,
    operation_id="create_room",
    tags=["Rooms"],
    responses={413: {"model": Error}},
)
async def create_room(
    actor: Actor,
    settings: InviteSettings,
    body: CreateRoomRequest,
    handler: Annotated[CreateRoom, Depends(inject(CreateRoom))],
    idempotency_key: CreateKey = None,
) -> RoomDetail:
    room = await handler.execute(
        actor.user,
        body.name,
        body.participates,
        body.settings.to_domain(),
        attempt=creation_attempt(idempotency_key, body),
    )
    return RoomDetail.from_room(room, actor.user.id, settings.sharing_enabled)


@router.get("/rooms/{room_id}", operation_id="get_room", tags=["Rooms"])
async def get_room(
    room_id: UUID,
    actor: Actor,
    settings: InviteSettings,
    handler: Annotated[GetRoom, Depends(inject(GetRoom))],
) -> RoomDetail:
    room = await handler.execute(actor.user.id, room_id)
    return RoomDetail.from_room(room, actor.user.id, settings.sharing_enabled)


@router.patch(
    "/rooms/{room_id}",
    operation_id="update_room",
    tags=["Rooms"],
    responses={413: {"model": Error}},
)
async def update_room(
    room_id: UUID,
    actor: Actor,
    settings: InviteSettings,
    body: UpdateRoomRequest,
    handler: Annotated[UpdateRoom, Depends(inject(UpdateRoom))],
) -> RoomDetail:
    updated_settings = body.get("settings")
    room = await handler.execute(
        actor.user.id,
        room_id,
        body.get("name"),
        updated_settings.to_domain() if updated_settings is not None else None,
    )
    return RoomDetail.from_room(room, actor.user.id, settings.sharing_enabled)


@router.post("/rooms/{room_id}/complete", operation_id="complete_room", tags=["Rooms"])
async def complete_room(
    room_id: UUID,
    actor: Actor,
    settings: InviteSettings,
    handler: Annotated[CompleteRoom, Depends(inject(CompleteRoom))],
) -> RoomDetail:
    room = await handler.execute(actor.user.id, room_id)
    return RoomDetail.from_room(room, actor.user.id, settings.sharing_enabled)


@router.post("/rooms/{room_id}/cancel", operation_id="cancel_room", tags=["Rooms"])
async def cancel_room(
    room_id: UUID,
    actor: Actor,
    settings: InviteSettings,
    handler: Annotated[CancelRoom, Depends(inject(CancelRoom))],
) -> RoomDetail:
    room = await handler.execute(actor.user.id, room_id)
    return RoomDetail.from_room(room, actor.user.id, settings.sharing_enabled)
