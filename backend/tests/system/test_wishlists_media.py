import os
from io import BytesIO
from secrets import randbelow
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import AnyHttpUrl, SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine

from app.container_factory import create_container
from app.core.config import Settings
from app.main import create_app
from app.modules.media.application.ports.storage import MediaStorage
from app.modules.media.application.use_cases.cleanup_media import CleanupMedia
from app.modules.media.domain.errors import StorageUnavailable

SERVICE = "synthetic-only-bot-credential-for-wishlists"
ROOMS = "/api/v1/rooms"
MEDIA = "/api/v1/media"
RULES = {
    "budget_min": None,
    "budget_max": None,
    "currency": "RUB",
    "exchange_date": None,
    "exchange_type": "secret",
}


def auth(client: TestClient) -> dict[str, str]:
    result = client.post(
        "/internal/v1/auth/telegram",
        headers={"Authorization": f"Bearer {SERVICE}"},
        json={"telegram_user_id": str(randbelow(2**51) + 2**51)},
    )
    assert result.status_code == 200
    return {"Authorization": f"Bearer {result.json()['access_token']}"}


def jpeg(color: str) -> bytes:
    data = BytesIO()
    with Image.new("RGB", (32, 24), color) as image:
        exif = image.getexif()
        exif[315] = "remove me"
        image.save(data, "JPEG", exif=exif)
    return data.getvalue()


def test_s3_connection_failure_returns_a_sanitized_503() -> None:
    database = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for the S3 outage test")
    settings = Settings(
        database_url=SecretStr(database),
        bot_service_token=SecretStr(SERVICE),
        s3_bucket="synthetic-private-bucket",
        s3_endpoint_url=AnyHttpUrl("http://127.0.0.1:1"),
        s3_access_key_id=SecretStr("synthetic-storage-key"),
        s3_secret_access_key=SecretStr("synthetic-storage-secret"),
    )
    with TestClient(create_app(settings), base_url="https://santa.test") as client:
        result = client.post(
            MEDIA, headers=auth(client), files={"file": ("photo.jpg", jpeg("red"))}
        )
        assert result.status_code == 503
        assert result.json() == {
            "code": "storage_unavailable",
            "message": "Media storage unavailable",
        }


def test_ordered_wishlist_with_private_images_on_s3() -> None:
    database = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database or not os.getenv("SANTA_TEST_S3"):
        pytest.skip("S3 test Compose overlay and PostgreSQL are required")
    settings = Settings(
        database_url=SecretStr(database),
        bot_service_token=SecretStr(SERVICE),
        telegram_bot_username="SantaTestBot",
        media_max_bytes=4096,
    )
    with TestClient(create_app(settings), base_url="https://santa.test") as client:
        owner, other = auth(client), auth(client)
        created = client.post(
            ROOMS,
            headers=owner,
            json={"name": "Wishlist", "participates": True, "settings": RULES},
        )
        assert created.status_code == 201
        room = f"{ROOMS}/{created.json()['id']}"
        wishlist = f"{room}/wishlist/me"
        items = f"{room}/wishlist/items"
        assert created.json()["capabilities"]["edit_wishlist"]
        assert client.get(wishlist, headers=owner).json() == {"comment": None, "items": []}
        assert (
            client.patch(wishlist, headers=owner, json={"comment": "🎁" * 200}).status_code == 200
        )
        assert (
            client.patch(wishlist, headers=owner, json={"comment": "🎁" * 201}).status_code == 422
        )
        assert client.get(wishlist, headers=owner).json()["comment"] == "🎁" * 200
        too_many = {"title": "Слишком много фото", "media_ids": [str(uuid4()) for _ in range(6)]}
        assert client.post(items, headers=owner, json=too_many).status_code == 422
        assert client.get(wishlist, headers=other).status_code == 404
        assert client.post(MEDIA, headers=owner, json={}).status_code == 422
        assert (
            client.post(
                MEDIA,
                headers=owner,
                files={"file": ("large.jpg", b"x" * 5000)},
            ).status_code
            == 413
        )
        assert (
            client.post(
                MEDIA,
                headers=owner,
                files={"file": ("fake.jpg", b"no image")},
            ).status_code
            == 415
        )

        photos = []
        for color in ("red", "blue"):
            uploaded = client.post(
                MEDIA,
                headers=owner,
                files={"file": (f"{color}.jpg", jpeg(color))},
            )
            assert uploaded.status_code == 201, uploaded.text
            photos.append(uploaded.json())
        first, second = [photo["id"] for photo in photos]
        content = urlsplit(photos[0]["url"]).path
        assert client.get(content).status_code == 401
        assert client.get(content, headers=other).status_code == 404
        assert client.delete(f"{MEDIA}/{first}", headers=other).status_code == 404
        image = client.get(content, headers=owner)
        assert image.status_code == 200
        assert image.headers["cache-control"] == "private, no-store"
        assert "image/jpeg" in image.headers["content-type"]
        assert b"remove me" not in image.content

        assert (
            client.patch(wishlist, headers=owner, json={"comment": "Общий текст"}).status_code
            == 200
        )
        assert (
            client.post(
                items, headers=owner, json={"title": "Bad", "url": "javascript:alert(1)"}
            ).status_code
            == 422
        )
        assert (
            client.post(
                items, headers=owner, json={"title": "Bad", "media_ids": [first, first]}
            ).status_code
            == 422
        )
        invite = client.get(f"{room}/invitation", headers=owner).json()["code"]
        assert client.post(f"{ROOMS}/join", headers=other, json={"code": invite}).status_code == 200
        assert (
            client.post(
                items,
                headers=other,
                json={"title": "Stolen photo", "media_ids": [first]},
            ).status_code
            == 404
        )

        added = client.post(
            items,
            headers=owner,
            json={
                "title": "Книга",
                "comment": "Твёрдый переплёт",
                "url": "https://example.test/book",
                "media_ids": [second, first],
                "position": 2,
            },
        )
        assert added.status_code == 201, added.text
        item = added.json()
        item_url = f"/api/v1/wishlist/items/{item['id']}"
        assert client.patch(item_url, headers=owner, json=too_many).status_code == 422
        assert client.patch(item_url, headers=other, json={"title": "Tamper"}).status_code == 404
        assert client.delete(f"{MEDIA}/{first}", headers=owner).status_code == 409
        assert (
            client.post(items, headers=owner, json={"title": "Чай", "position": 0}).status_code
            == 201
        )

        fetched = client.get(wishlist, headers=owner).json()
        assert fetched["comment"] == "Общий текст"
        assert [card["title"] for card in fetched["items"]] == ["Чай", "Книга"]
        assert [photo["id"] for photo in fetched["items"][1]["media"]] == [second, first]
        assert client.get(room, headers=owner).json()["stats"]["wishlists_filled"] == 1
        assert client.get(room, headers=other).json()["my_membership"]["wishlist_filled"] is False

        edited = client.patch(
            item_url, headers=owner, json={"media_ids": [second], "comment": None}
        )
        assert edited.status_code == 200
        assert edited.json()["comment"] is None
        assert [photo["id"] for photo in edited.json()["media"]] == [second]
        assert client.delete(f"{MEDIA}/{first}", headers=owner).status_code == 204
        assert client.get(content, headers=owner).status_code == 404
        still_attached = urlsplit(photos[1]["url"]).path

        async def verify_worker_cleanup() -> None:
            worker = create_container(settings)
            storage = worker.get(MediaStorage)  # type: ignore[type-abstract]
            try:
                for _ in range(20):
                    if not await worker.get(CleanupMedia).execute():
                        break
                key = f"wishlist/{first.replace('-', '')}.jpg"
                with pytest.raises(StorageUnavailable):
                    await storage.get(key, photos[0]["size_bytes"])
            finally:
                await worker.get(AsyncEngine).dispose()

        assert client.portal is not None
        client.portal.call(verify_worker_cleanup)
        assert client.get(still_attached, headers=owner).status_code == 200
        assert client.delete(item_url, headers=owner).status_code == 204
        assert client.post(f"{room}/cancel", headers=owner).status_code == 200
        assert client.get(wishlist, headers=owner).status_code == 200
        assert client.patch(wishlist, headers=owner, json={"comment": None}).status_code == 409
