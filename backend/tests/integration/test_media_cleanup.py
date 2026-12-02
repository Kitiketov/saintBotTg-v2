import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import SecretStr
from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.container_factory import create_container
from app.core.config import Settings
from app.modules.media.application.ports.repository import MediaUnitOfWork
from app.modules.media.application.ports.storage import MediaStorage
from app.modules.media.application.use_cases.cleanup_media import CleanupMedia
from app.modules.media.domain.entities.media import ImageContent, Media, MediaStatus, StoredMedia
from app.modules.media.domain.errors import StorageUnavailable
from app.modules.media.infrastructure.persistence.models import MediaFileModel
from app.modules.rooms.application.use_cases.create_room import CreateRoom
from app.modules.rooms.domain.entities.room import ExchangeType, RoomSettings, RoomStatus
from app.modules.rooms.infrastructure.persistence.models import RoomModel
from app.modules.users.domain.entities.user import User
from app.modules.users.infrastructure.persistence.models import UserModel
from app.modules.wishlists.application.use_cases.update_my_wishlist import UpdateMyWishlist


class RetryStorage(MediaStorage):
    def __init__(self) -> None:
        self.fail_once = True
        self.deleted: list[str] = []

    async def put(self, key: str, image: ImageContent) -> None:
        raise AssertionError("Unexpected upload")

    async def get(self, key: str, size: int) -> bytes:
        raise AssertionError("Unexpected download")

    async def delete(self, key: str) -> None:
        if self.fail_once:
            self.fail_once = False
            raise StorageUnavailable
        self.deleted.append(key)


@pytest.mark.asyncio
async def test_worker_retries_expired_upload_and_wishlist_remains_editable_after_draw() -> None:
    database = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL integration tests")
    container = create_container(Settings(database_url=SecretStr(database)))
    engine = container.get(AsyncEngine)
    owner = User(uuid4(), "Media test")
    now = datetime.now(UTC)
    media_id = uuid4()
    media = StoredMedia(Media(media_id, "image/jpeg", 500), f"test/{media_id.hex}.jpg")
    storage = RetryStorage()
    uow = container.get(MediaUnitOfWork)  # type: ignore[type-abstract]
    try:
        async with engine.begin() as conn:
            await conn.execute(
                insert(UserModel).values(
                    id=owner.id,
                    display_name=owner.display_name,
                    created_at=now,
                    updated_at=now,
                )
            )
        room = await container.get(CreateRoom).execute(
            owner,
            "Test",
            True,
            RoomSettings(None, None, "RUB", None, ExchangeType.SECRET),
        )
        async with engine.begin() as conn:
            await conn.execute(
                update(RoomModel)
                .where(RoomModel.id == room.id)
                .values(
                    status=RoomStatus.ACTIVE,
                    started_at=now,
                )
            )
        updated = await container.get(UpdateMyWishlist).execute(
            owner.id, room.id, " Still editable "
        )
        assert updated.comment == "Still editable"
        async with uow:
            await uow.media.reserve(
                owner.id, media, now - timedelta(hours=2), now - timedelta(hours=1)
            )
            await uow.commit()

        with pytest.raises(StorageUnavailable):
            await CleanupMedia(uow, storage).execute()

        async with engine.begin() as conn:
            status, attempts, retry_at = (
                await conn.execute(
                    select(
                        MediaFileModel.status,
                        MediaFileModel.cleanup_attempts,
                        MediaFileModel.cleanup_at,
                    ).where(MediaFileModel.id == media_id)
                )
            ).one()
            assert status == MediaStatus.PENDING_DELETE
            assert attempts == 1
            assert retry_at > datetime.now(UTC)
            await conn.execute(
                update(MediaFileModel)
                .where(MediaFileModel.id == media_id)
                .values(
                    cleanup_at=now,
                )
            )

        assert await CleanupMedia(uow, storage).execute()
        assert storage.deleted == [media.key]
        async with engine.connect() as conn:
            assert (
                await conn.scalar(select(MediaFileModel.id).where(MediaFileModel.id == media_id))
                is None
            )
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(delete(RoomModel).where(RoomModel.created_by == owner.id))
                await conn.execute(
                    delete(MediaFileModel).where(MediaFileModel.owner_id == owner.id)
                )
                await conn.execute(delete(UserModel).where(UserModel.id == owner.id))
        finally:
            await engine.dispose()
