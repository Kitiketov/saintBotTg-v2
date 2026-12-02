import asyncio
import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.container_factory import create_container
from app.core.config import Settings
from app.core.logging import configure_logging
from app.modules.media.application.use_cases.cleanup_media import CleanupMedia
from app.modules.media.domain.errors import StorageUnavailable

logger = logging.getLogger(__name__)


async def run(settings: Settings) -> None:
    container = create_container(settings)
    logger.info("worker_started")
    try:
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
    finally:
        await container.get(AsyncEngine).dispose()
        logger.info("worker_stopped")


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    if settings.s3_bucket is None:
        raise SystemExit("Set SANTA_S3_BUCKET to run the media worker")
    asyncio.run(run(settings))


if __name__ == "__main__":
    main()
