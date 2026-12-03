from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import disable_caching
from app.api.errors import Error
from app.di import inject
from app.infrastructure.observability.metrics import Metrics
from app.modules.auth.presentation.dependencies import Actor
from app.modules.media.presentation.dependencies import MediaLinks
from app.modules.rooms.application.use_cases.get_assignment import GetAssignment
from app.modules.rooms.application.use_cases.get_recipient import GetRecipient
from app.modules.rooms.application.use_cases.get_room import GetRoom
from app.modules.rooms.application.use_cases.request_reminder import RequestReminder
from app.modules.rooms.application.use_cases.reveal_recipient import RevealRecipient
from app.modules.rooms.application.use_cases.set_gift_ready import SetGiftReady
from app.modules.rooms.application.use_cases.start_draw import StartDraw
from app.modules.rooms.presentation.dependencies import InviteSettings
from app.modules.rooms.presentation.dto.assignment import (
    GiftReadyRequest,
    JobAccepted,
    RevealedAssignment,
)
from app.modules.rooms.presentation.dto.room import AssignmentState, RoomDetail, RoomStats

router = APIRouter(
    prefix="/api/v1/rooms/{room_id}",
    dependencies=[Depends(disable_caching)],
    responses={
        401: {"model": Error},
        403: {"model": Error},
        404: {"model": Error},
        409: {"model": Error},
    },
)


@router.post("/draw", operation_id="start_draw", tags=["Draw"])
async def start_draw(
    room_id: UUID,
    actor: Actor,
    settings: InviteSettings,
    handler: Annotated[StartDraw, Depends(inject(StartDraw))],
    metrics: Annotated[Metrics, Depends(inject(Metrics))],
) -> RoomDetail:
    outcome = "error"
    try:
        with metrics.draw_duration.time():
            room = await handler.execute(actor.user.id, room_id)
        outcome = "ok"
    finally:
        metrics.draws.labels(outcome).inc()
    return RoomDetail.from_room(room, actor.user.id, settings.sharing_enabled)


@router.get("/assignment/me", operation_id="get_assignment", tags=["Draw"])
async def get_assignment(
    room_id: UUID,
    actor: Actor,
    handler: Annotated[GetAssignment, Depends(inject(GetAssignment))],
) -> AssignmentState:
    state = await handler.execute(actor.user.id, room_id)
    return AssignmentState(revealed=state.revealed, gift_ready=state.gift_ready)


@router.post("/assignment/reveal", operation_id="reveal_recipient", tags=["Draw"])
async def reveal_recipient(
    room_id: UUID,
    actor: Actor,
    links: MediaLinks,
    handler: Annotated[RevealRecipient, Depends(inject(RevealRecipient))],
) -> RevealedAssignment:
    record = await handler.execute(actor.user.id, room_id)
    return RevealedAssignment.from_record(record, links)


@router.get("/assignment/recipient", operation_id="get_recipient", tags=["Draw"])
async def get_recipient(
    room_id: UUID,
    actor: Actor,
    links: MediaLinks,
    handler: Annotated[GetRecipient, Depends(inject(GetRecipient))],
) -> RevealedAssignment:
    record = await handler.execute(actor.user.id, room_id)
    return RevealedAssignment.from_record(record, links)


@router.put(
    "/assignment/gift-ready",
    operation_id="set_gift_ready",
    tags=["Draw"],
    responses={413: {"model": Error}},
)
async def set_gift_ready(
    room_id: UUID,
    actor: Actor,
    body: GiftReadyRequest,
    handler: Annotated[SetGiftReady, Depends(inject(SetGiftReady))],
) -> AssignmentState:
    state = await handler.execute(actor.user.id, room_id, body.ready)
    return AssignmentState(revealed=state.revealed, gift_ready=state.gift_ready)


@router.get("/stats", operation_id="get_room_stats", tags=["Rooms"])
async def get_room_stats(
    room_id: UUID,
    actor: Actor,
    handler: Annotated[GetRoom, Depends(inject(GetRoom))],
) -> RoomStats:
    return RoomStats.from_room(await handler.execute(actor.user.id, room_id))


@router.post(
    "/reminders",
    status_code=202,
    operation_id="request_reminder",
    tags=["Notifications"],
    responses={429: {"model": Error}},
)
async def request_reminder(
    room_id: UUID,
    actor: Actor,
    handler: Annotated[RequestReminder, Depends(inject(RequestReminder))],
) -> JobAccepted:
    await handler.execute(actor.user.id, room_id)
    return JobAccepted(accepted=True)
