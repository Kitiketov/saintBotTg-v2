from typing import cast

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import AsyncAdaptedQueuePool

from app.core.config import Settings
from app.di import AppContainer
from app.infrastructure.db.engine import create_engine
from app.infrastructure.observability.metrics import Metrics


def attach_database(container: AppContainer, settings: Settings, metrics: Metrics) -> None:
    engine = create_engine(settings)
    container.share(AsyncEngine, engine)
    container.share(
        async_sessionmaker[AsyncSession], async_sessionmaker(engine, expire_on_commit=False)
    )
    metrics.instrument_database(engine)
    pool = cast(AsyncAdaptedQueuePool, engine.pool)
    metrics.db_pool_checked_out.labels(service="api").set_function(pool.checkedout)
