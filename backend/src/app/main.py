import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.api.errors import register_error_handlers
from app.api.health import router as health_router
from app.api.middleware import RequestMiddleware
from app.container_factory import create_container
from app.core.config import Settings
from app.infrastructure.observability.metrics import Metrics
from app.modules.auth.presentation.routers.session import router as auth_router
from app.modules.media.presentation.routers.media import router as media_router
from app.modules.notifications.presentation.publications import router as publications_router
from app.modules.rooms.presentation.routers.draw import router as draw_router
from app.modules.rooms.presentation.routers.invitation import router as invitation_router
from app.modules.rooms.presentation.routers.membership import router as membership_router
from app.modules.rooms.presentation.routers.room import router as room_router
from app.modules.rooms.presentation.routers.system_stats import router as system_stats_router
from app.modules.users.presentation.routers.user import router as users_router
from app.modules.wishlists.presentation.routers.wishlist import router as wishlist_router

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
    register_error_handlers(app)
    app.add_middleware(RequestMiddleware, metrics=container.get(Metrics))
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(publications_router)
    app.include_router(users_router)
    app.include_router(invitation_router)
    app.include_router(membership_router)
    app.include_router(room_router)
    app.include_router(draw_router)
    app.include_router(system_stats_router)
    app.include_router(media_router)
    app.include_router(wishlist_router)
    return app
