import asyncio
import logging

from aiohttp import ClientSession, ClientTimeout, web
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.container_factory import create_container
from app.core.config import Settings
from app.core.logging import configure_logging
from app.di import AppContainer
from app.infrastructure.observability.metrics import Metrics
from app.modules.auth.application.use_cases.cleanup_sessions import (
    SESSION_CLEANUP_BATCH_SIZE,
    CleanupSessions,
)
from app.modules.media.application.use_cases.cleanup_media import CleanupMedia
from app.modules.media.domain.errors import StorageUnavailable
from app.modules.notifications.application.ports.jobs import JobsUnitOfWork
from app.modules.notifications.application.use_cases.deliver_notification import DeliverNotification
from app.modules.notifications.infrastructure.channels.telegram import TelegramSender

logger = logging.getLogger(__name__)


async def clean_sessions(container: AppContainer) -> None:
    while True:
        try:
            if await container.get(CleanupSessions).execute() == SESSION_CLEANUP_BATCH_SIZE:
                continue
        except (SQLAlchemyError, OSError):
            logger.warning("session_cleanup_database_failed")
        await asyncio.sleep(60)


async def clean_media(container: AppContainer) -> None:
    while True:
        try:
            if await container.get(CleanupMedia).execute():
                continue
        except StorageUnavailable:
            # The claim has already committed the next attempt time.
            pass
        except (SQLAlchemyError, OSError):
            logger.warning("media_cleanup_database_failed")
        await asyncio.sleep(5)


async def deliver_notifications(
    container: AppContainer, token: str, web_origin: str | None
) -> None:
    async with ClientSession(timeout=ClientTimeout(total=15)) as session:
        sender = TelegramSender(token, session, container.get(Metrics), web_origin)
        while True:
            try:
                uow = container.get(JobsUnitOfWork)  # type: ignore[type-abstract]
                if await DeliverNotification(uow, sender).execute():
                    continue
            except (SQLAlchemyError, OSError):
                logger.warning("notification_queue_database_failed")
            await asyncio.sleep(0.25)


async def run(settings: Settings) -> None:
    container = create_container(settings)
    app = web.Application()

    async def metrics(request: web.Request) -> web.Response:
        return web.Response(
            body=generate_latest(container.get(Metrics).registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )

    app.router.add_get("/metrics", metrics)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    try:
        await web.TCPSite(runner, "0.0.0.0", 8001).start()
        logger.info("worker_started")
        async with asyncio.TaskGroup() as group:
            group.create_task(clean_sessions(container))
            if settings.s3_bucket is not None:
                group.create_task(clean_media(container))
            if settings.telegram_bot_token is not None:
                group.create_task(
                    deliver_notifications(
                        container,
                        settings.telegram_bot_token.get_secret_value(),
                        settings.web_origin,
                    )
                )
    finally:
        await runner.cleanup()
        await container.get(AsyncEngine).dispose()
        logger.info("worker_stopped")


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    asyncio.run(run(settings))


if __name__ == "__main__":
    main()
