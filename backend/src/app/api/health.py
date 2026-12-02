import asyncio
import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import literal, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.di import inject
from app.infrastructure.observability.metrics import Metrics
from app.modules.notifications.infrastructure.persistence.metrics import collect_notification_gauges
from app.modules.rooms.infrastructure.persistence.metrics import collect_room_gauges

router = APIRouter(include_in_schema=False)
logger = logging.getLogger(__name__)


@router.get("/health/live")
async def live() -> dict[str, Literal["ok"]]:
    return {"status": "ok"}


@router.get("/health/ready")
async def ready(
    response: Response,
    engine: Annotated[AsyncEngine, Depends(inject(AsyncEngine))],
    settings: Annotated[Settings, Depends(inject(Settings))],
) -> dict[str, Literal["ok", "unavailable"]]:
    try:
        async with asyncio.timeout(settings.readiness_timeout_seconds), engine.connect() as conn:
            await conn.execute(select(literal(1)))
    except (TimeoutError, SQLAlchemyError, OSError):
        logger.warning("database_readiness_failed")
        response.status_code = 503
        return {"status": "unavailable"}
    return {"status": "ok"}


@router.get("/metrics")
async def metrics(
    metrics: Annotated[Metrics, Depends(inject(Metrics))],
    engine: Annotated[AsyncEngine, Depends(inject(AsyncEngine))],
) -> Response:
    await collect_notification_gauges(engine, metrics)
    await collect_room_gauges(engine, metrics)
    return Response(generate_latest(metrics.registry), media_type=CONTENT_TYPE_LATEST)
