import asyncio
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.infrastructure.observability.metrics import Metrics
from app.modules.notifications.domain.job import JobStatus
from app.modules.notifications.infrastructure.persistence.models import NotificationJobModel


async def collect_notification_gauges(engine: AsyncEngine, metrics: Metrics) -> None:
    try:
        async with asyncio.timeout(1), engine.connect() as conn:
            rows = (
                await conn.execute(
                    select(
                        NotificationJobModel.status,
                        func.count(),
                        func.min(NotificationJobModel.created_at),
                    ).group_by(NotificationJobModel.status)
                )
            ).all()
    except (TimeoutError, SQLAlchemyError, OSError):
        return

    counts = {status: (count, oldest) for status, count, oldest in rows}
    for status in JobStatus:
        metrics.notification_jobs.labels(status).set(counts.get(status, (0, None))[0])
    _, oldest = counts.get(JobStatus.PENDING, (0, None))
    age = max(0.0, (datetime.now(UTC) - oldest).total_seconds()) if oldest else 0.0
    metrics.notification_oldest_pending_age.set(age)
