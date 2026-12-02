import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from time import perf_counter
from typing import Any, Literal, cast

from aiobotocore.session import get_session
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings
from app.infrastructure.observability.metrics import Metrics
from app.modules.media.application.ports.storage import MediaStorage
from app.modules.media.domain.entities.media import ImageContent
from app.modules.media.domain.errors import StorageUnavailable

logger = logging.getLogger(__name__)


class S3MediaStorage(MediaStorage):
    def __init__(self, settings: Settings, metrics: Metrics) -> None:
        self.settings = settings
        self.metrics = metrics
        self.session = get_session()
        self.config = Config(
            s3={"addressing_style": "path"},
            connect_timeout=3,
            read_timeout=8,
            retries={"total_max_attempts": 2},
        )

    def _client(self) -> AbstractAsyncContextManager[Any]:
        settings = self.settings
        client = self.session.create_client(
            "s3",
            region_name=settings.s3_region,
            endpoint_url=str(settings.s3_endpoint_url) if settings.s3_endpoint_url else None,
            aws_access_key_id=(
                settings.s3_access_key_id.get_secret_value() if settings.s3_access_key_id else None
            ),
            aws_secret_access_key=(
                settings.s3_secret_access_key.get_secret_value()
                if settings.s3_secret_access_key
                else None
            ),
            config=self.config,
        )
        return cast(AbstractAsyncContextManager[Any], client)

    @asynccontextmanager
    async def _observe(self, operation: Literal["put", "get", "delete"]) -> AsyncIterator[str]:
        start = perf_counter()
        outcome = "error"
        try:
            if self.settings.s3_bucket is None:
                raise StorageUnavailable
            async with asyncio.timeout(25):
                yield self.settings.s3_bucket
            outcome = "ok"
        except (StorageUnavailable, BotoCoreError, ClientError, TimeoutError, OSError):
            logger.warning("media_storage_failed operation=%s", operation)
            raise StorageUnavailable from None
        finally:
            self.metrics.media_operations.labels(operation, outcome).inc()
            self.metrics.media_duration.labels(operation).observe(perf_counter() - start)

    async def put(self, key: str, image: ImageContent) -> None:
        async with self._observe("put") as bucket, self._client() as client:
            await client.put_object(
                Bucket=bucket, Key=key, Body=image.data, ContentType=image.mime_type
            )

    async def get(self, key: str, size: int) -> bytes:
        async with self._observe("get") as bucket, self._client() as client:
            response = await client.get_object(Bucket=bucket, Key=key)
            async with response["Body"] as stream:
                if response["ContentLength"] != size:
                    raise StorageUnavailable
                payload = bytearray()
                while len(payload) <= size:
                    remaining = size + 1 - len(payload)
                    chunk = await stream.read(min(remaining, 64 * 1024))
                    if not chunk:
                        break
                    payload.extend(chunk)
            if len(payload) != size:
                raise StorageUnavailable
            return bytes(payload)

    async def delete(self, key: str) -> None:
        async with self._observe("delete") as bucket, self._client() as client:
            await client.delete_object(Bucket=bucket, Key=key)
