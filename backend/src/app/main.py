import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.api.health import router as health_router
from app.api.middleware import RequestMiddleware
from app.container_factory import create_container
from app.core.config import Settings
from app.infrastructure.observability.metrics import Metrics

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine: AsyncEngine = app.state.container.get(AsyncEngine)
    logger.info("api_started")
    try:
        yield
    finally:
        await engine.dispose()
        logger.info("api_stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    container = create_container(settings if settings is not None else Settings())
    app = FastAPI(title="Secret Santa API", version="0.1.0", lifespan=lifespan)
    app.state.container = container
    app.add_middleware(RequestMiddleware, metrics=container.get(Metrics))
    app.include_router(health_router)
    return app
