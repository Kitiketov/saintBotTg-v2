import hmac
import json
import os
from io import BytesIO
from secrets import randbelow
from time import time
from urllib.parse import urlencode, urlsplit
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.di import AppContainer
from app.main import create_app
from app.modules.notifications.domain.job import Event
from app.modules.notifications.infrastructure.persistence.models import NotificationJobModel

SERVICE = "synthetic-only-bot-credential-for-draw"
TOKEN = "12345:synthetic-draw-bot-token"
ORIGIN = "https://santa.test"
ROOMS = "/api/v1/rooms"


def bot_auth(client: TestClient, subject: int, username: str | None = None) -> dict[str, str]:
    body = {"telegram_user_id": str(subject)}
    if username is not None:
        body["username"] = username
    result = client.post(
        "/internal/v1/auth/telegram",
        headers={"Authorization": f"Bearer {SERVICE}"},
        json=body,
    )
    assert result.status_code == 200
    return {"Authorization": f"Bearer {result.json()['access_token']}"}


def mini_auth(client: TestClient, subject: int, username: str = "second_example") -> dict[str, str]:
    fields = {
        "auth_date": str(int(time())),
        "user": json.dumps({"id": subject, "first_name": "Guest", "username": username}),
    }
    key = hmac.digest(b"WebAppData", TOKEN.encode(), "sha256")
    message = "\n".join(f"{name}={value}" for name, value in sorted(fields.items()))
    fields["hash"] = hmac.digest(key, message.encode(), "sha256").hex()
    headers = {"Origin": ORIGIN}
    result = client.post(
        "/api/v1/auth/telegram",
        json={"init_data": urlencode(fields)},
        headers=headers,
    )
    assert result.status_code == 200
    return headers


def test_draw_reveal_ready_history_and_mini_app_notification() -> None:
    database = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL system tests")
    subjects = [randbelow(2**51) + 2**51 for _ in range(3)]
    app = create_app(
        Settings(
            database_url=SecretStr(database),
            telegram_bot_token=SecretStr(TOKEN),
            bot_service_token=SecretStr(SERVICE),
            telegram_bot_username="SantaTestBot",
            web_origin=ORIGIN,
            system_admin_telegram_ids=str(subjects[0]),
        )
    )
    with TestClient(app, base_url=ORIGIN) as client:
        admin = bot_auth(client, subjects[0])
        first = bot_auth(client, subjects[1], "first_example")
        bot_auth(client, subjects[1])  # A legacy bot's omitted username keeps the known value.
        second = bot_auth(client, subjects[2])
        first_id = client.get("/api/v1/users/me", headers=first).json()["id"]
        second_id = client.get("/api/v1/users/me", headers=second).json()["id"]
        created = client.post(
            ROOMS,
            headers=admin,
            json={
                "name": "Draw",
                "participates": False,
                "settings": {
                    "budget_min": None,
                    "budget_max": None,
                    "currency": "RUB",
                    "exchange_date": None,
                    "exchange_type": "secret",
                },
            },
        )
        assert created.status_code == 201
        room_id = created.json()["id"]
        room = f"{ROOMS}/{room_id}"
        code = client.get(f"{room}/invitation", headers=admin).json()["code"]
        for headers in (first, second):
            assert (
                client.post(f"{ROOMS}/join", headers=headers, json={"code": code}).status_code
                == 200
            )

        wishlist = f"{room}/wishlist/me"
        photo_path = None
        if os.getenv("SANTA_TEST_S3"):
            image = BytesIO()
            with Image.new("RGB", (4, 4), "red") as canvas:
                canvas.save(image, "JPEG")
            photo = client.post(
                "/api/v1/media",
                headers=second,
                files={"file": ("test.jpg", image.getvalue())},
            )
            assert photo.status_code == 201
            media = photo.json()
            photo_path = urlsplit(media["url"]).path
            item = client.post(
                f"{room}/wishlist/items",
                headers=second,
                json={"title": "Book", "media_ids": [media["id"]]},
            )
            assert item.status_code == 201
            assert client.get(photo_path, headers=first).status_code == 404

        assert client.get(room, headers=admin).json()["capabilities"]["start_draw"]
        assert client.post(f"{room}/draw", headers=first).status_code == 403
        second_membership = client.get(room, headers=second).json()["my_membership"]["id"]
        assert client.put(f"{room}/admins/{second_membership}", headers=admin).status_code == 200
        started = client.post(f"{room}/draw", headers=admin)
        assert started.status_code == 200, started.text
        assert started.json()["assignment"] is None
        assert started.json()["status"] == "active"
        assert client.post(f"{room}/draw", headers=admin).status_code == 409
        assert client.post(f"{room}/leave", headers=first).status_code == 409
        assert client.get(f"{room}/assignment/recipient", headers=admin).status_code == 404
        assert client.get(f"{room}/assignment/recipient", headers=first).status_code == 409
        assert client.get(f"{room}/assignment/me", headers=first).json() == {
            "revealed": False,
            "gift_ready": False,
        }

        mini = mini_auth(client, subjects[2])
        members = client.get(f"{room}/members", headers=first).json()
        names = {member["user_id"]: member["telegram_username"] for member in members}
        assert names[first_id] == "first_example"
        assert names[second_id] == "second_example"
        assert (
            client.patch(wishlist, headers=mini, json={"comment": "Before reveal"}).status_code
            == 200
        )
        reveal = client.post(f"{room}/assignment/reveal", headers=first).json()
        assert reveal["recipient"]["id"] == second_id
        assert reveal["recipient_telegram_username"] == "second_example"
        assert reveal["wishlist"]["comment"] == "Before reveal"
        assert client.post(f"{room}/assignment/reveal", headers=first).json() == reveal
        if photo_path is not None:
            assert client.get(photo_path, headers=first).status_code == 200
            assert client.get(photo_path, headers=admin).status_code == 404

        assert (
            client.patch(wishlist, headers=mini, json={"comment": "Mini App update"}).status_code
            == 200
        )
        assert (
            client.patch(wishlist, headers=mini, json={"comment": "Mini App update"}).status_code
            == 200
        )
        assert (
            client.patch(wishlist, headers=second, json={"comment": "Chat update"}).status_code
            == 200
        )
        ready = f"{room}/assignment/gift-ready"
        assert client.put(ready, headers=first, json={"ready": True}).json()["gift_ready"]
        assert client.get(f"{room}/stats", headers=admin).json()["gifts_ready"] == 1
        assert not client.put(ready, headers=first, json={"ready": False}).json()["gift_ready"]
        assert client.get(f"{room}/stats", headers=admin).json()["gifts_ready"] == 0
        assert client.get("/internal/v1/stats", headers=first).status_code == 403
        assert client.get("/internal/v1/stats", headers=mini).status_code == 401
        stats = client.get("/internal/v1/stats", headers=admin)
        assert stats.status_code == 200 and stats.json()["started_games"] >= 1
        assert client.post(f"{room}/reminders", headers=admin).status_code == 202
        for organizer in (admin, second):
            limited = client.post(f"{room}/reminders", headers=organizer)
            assert limited.status_code == 429
            assert 0 < int(limited.headers["Retry-After"]) <= 900

        assert client.post(f"{room}/complete", headers=admin).status_code == 200
        assert client.put(ready, headers=first, json={"ready": True}).status_code == 409
        assert (
            client.get(f"{room}/assignment/recipient", headers=first).json()["recipient"]["id"]
            == second_id
        )
        if photo_path is not None:
            assert client.get(photo_path, headers=first).status_code == 200

        async def verify_jobs() -> None:
            container: AppContainer = app.state.container
            async with container.get(AsyncEngine).connect() as conn:
                rows = (
                    await conn.execute(
                        select(
                            NotificationJobModel.event,
                            NotificationJobModel.user_id,
                        ).where(NotificationJobModel.room_id == UUID(room_id))
                    )
                ).all()
            assert [str(user) for event, user in rows if event == Event.WISHLIST_CHANGED] == [
                first_id
            ]
            assert {str(user) for event, user in rows if event == Event.DRAW_STARTED} == {
                first_id,
                second_id,
            }
            assert sum(event == Event.REMINDER for event, _ in rows) == 2

        assert client.portal is not None
        client.portal.call(verify_jobs)
