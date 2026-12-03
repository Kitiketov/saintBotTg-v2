import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from secrets import randbelow
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, async_sessionmaker

from app.core.config import Settings
from app.main import create_app
from app.modules.notifications.application.ports.jobs import JobsUnitOfWork
from app.modules.notifications.bootstrap import SqlAlchemyJobsUnitOfWork
from app.modules.notifications.domain.job import Delivery, Event, Job
from app.modules.notifications.infrastructure.channels.telegram import telegram_payload
from app.modules.notifications.infrastructure.persistence.models import (
    NotificationJobModel,
    PublicationModel,
)

ADMIN = "/internal/v1/admin"
SERVICE = "synthetic-bot-service-token-for-publication-tests"


def bearer(client: TestClient, subject: int) -> dict[str, str]:
    result = client.post(
        "/internal/v1/auth/telegram",
        headers={"Authorization": f"Bearer {SERVICE}"},
        json={"telegram_user_id": str(subject), "display_name": "Fixture"},
    )
    assert result.status_code == 200
    return {"Authorization": f"Bearer {result.json()['access_token']}"}


def test_publication_privacy_concurrent_confirmation_and_delivery_report() -> None:
    db = os.getenv("SANTA_TEST_DATABASE_URL")
    if not db:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for publications system tests")
    first, second, outsider = (randbelow(2**51) + 2**51 for _ in range(3))
    app = create_app(
        Settings(
            database_url=SecretStr(db),
            telegram_bot_token=SecretStr("12345:synthetic-only-get-me"),
            bot_service_token=SecretStr(SERVICE),
            web_origin="https://santa.test",
            system_admin_telegram_ids=str(second),
            telegram_publication_owner_id=first,
        )
    )
    campaign_id = uuid4()
    game_room_id: UUID
    photo = {
        "text": "Hi",
        "photo_id": "fake-photo",
        "entities": [{"type": "bold", "offset": 0, "length": 2}],
    }

    async def simulate(total: int) -> None:
        engine: AsyncEngine = app.state.container.get(AsyncEngine)
        async with engine.connect() as conn:
            transaction = await conn.begin()
            try:
                await verify_worker(conn, total)
            finally:
                # The synthetic clock and delivery adapter must leave existing jobs untouched.
                await transaction.rollback()
                async with conn.begin():
                    await conn.execute(
                        delete(NotificationJobModel).where(
                            NotificationJobModel.publication_id == campaign_id
                        )
                    )
                    await conn.execute(
                        delete(PublicationModel).where(PublicationModel.id == campaign_id)
                    )

    async def verify_worker(conn: AsyncConnection, total: int) -> None:
        ids = set(
            await conn.scalars(
                select(NotificationJobModel.id).where(
                    NotificationJobModel.publication_id == campaign_id
                )
            )
        )
        assert len(ids) == total
        now = datetime.now(UTC) + timedelta(seconds=2)
        observed: set[UUID] = set()
        game_claimed = False
        lease_recovered = False
        interrupted: Job | None = None
        retries = 0
        uow: JobsUnitOfWork = SqlAlchemyJobsUnitOfWork(
            async_sessionmaker(
                conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
        )
        for _ in range(total * 3 + 100):
            now += timedelta(seconds=10)
            async with uow:
                job = await uow.queue.claim(now)
                await uow.commit()
            if job is None:
                continue
            delivery = Delivery()
            if job.room_id == game_room_id and job.event is Event.DRAW_STARTED:
                game_claimed = True
                if interrupted is None:
                    # The worker stops after claiming and never acknowledges delivery.
                    interrupted = job
                    now += timedelta(seconds=61)
                    continue
                if job.id == interrupted.id:
                    assert job.attempts == 2
                    assert job.lease_token != interrupted.lease_token
                    async with uow:
                        assert not await uow.queue.finish(interrupted, Delivery(), now)
                    lease_recovered = True
            if job.id in ids:
                assert game_claimed, "An older broadcast must yield to a due draw notification"
                assert job.event is Event.BROADCAST
                method, payload = telegram_payload(job)
                assert method == "sendPhoto"
                assert payload["photo"] == "fake-photo"
                assert payload["caption_entities"] == photo["entities"]
                assert (
                    payload["reply_markup"]["inline_keyboard"][0][0]["url"] == "https://santa.test"
                )
                if not retries:
                    retries += 1
                    delivery = Delivery("telegram_rate_limited", retryable=True, retry_after=1)
                elif not observed:
                    delivery = Delivery("chat_unavailable")
                    observed.add(job.id)
                else:
                    observed.add(job.id)
            if job.event is Event.BROADCAST_REPORT and len(observed) == total:
                assert lease_recovered
                assert job.chat_id == first
                assert job.content is not None
                assert f"{total - 1}." in job.content["text"]
                assert job.content["text"].endswith("1.")
                async with uow:
                    assert await uow.queue.finish(job, delivery, now)
                    await uow.commit()
                return
            async with uow:
                assert await uow.queue.finish(job, delivery, now)
                await uow.commit()
        pytest.fail("The worker never generated the broadcast report")

    with TestClient(app) as client:
        owner_headers, other_admin, unauthorized = (
            bearer(client, subject) for subject in (first, second, outsider)
        )
        invite = f"{ADMIN}/publications/{uuid4()}"
        body = {"kind": "invite", "revision": 0, "content": photo}
        assert client.put(invite, headers=unauthorized, json=body).status_code == 403
        assert client.put(invite, headers=other_admin, json=body).status_code == 403
        result = client.put(invite, headers=owner_headers, json=body)
        assert result.status_code == 200, result.text
        preview = result.json()
        assert preview["content"]["button_url"] == "https://t.me/SantaTestBot?startapp"
        assert preview["content"]["entities"] == photo["entities"]
        assert client.get("/internal/v1/stats", headers=other_admin).status_code == 200
        assert client.get(invite, headers=other_admin).status_code == 403
        assert client.get(f"{ADMIN}/broadcast-audience", headers=other_admin).status_code == 403
        assert client.get(invite, headers=unauthorized).status_code == 403
        room = client.post(
            "/api/v1/rooms",
            headers=owner_headers,
            json={
                "name": "Advent",
                "participates": True,
                "settings": {
                    "budget_min": None,
                    "budget_max": None,
                    "currency": "RUB",
                    "exchange_date": None,
                    "exchange_type": "secret",
                },
            },
        )
        assert room.status_code == 201
        room_id = room.json()["id"]
        invitation = client.get(f"/api/v1/rooms/{room_id}/invitation", headers=owner_headers).json()
        linked = client.put(
            invite, headers=owner_headers, json={**body, "room_id": room_id, "revision": 1}
        )
        assert linked.status_code == 200
        assert linked.json()["content"]["button_url"] == (
            f"https://t.me/SantaTestBot?startapp={invitation['code']}"
        )
        assert (
            client.post(
                f"{ADMIN}/broadcasts/{preview['id']}/confirm",
                headers=owner_headers,
                json={"revision": 2},
            ).status_code
            == 409
        )
        assert (
            client.delete(invite, headers=owner_headers, params={"revision": 2}).status_code == 204
        )
        assert client.get(invite, headers=owner_headers).status_code == 404

        path = f"{ADMIN}/publications/{campaign_id}"
        confirm_path = f"{ADMIN}/broadcasts/{campaign_id}/confirm"
        body = {
            "kind": "broadcast",
            "revision": 0,
            "content": {**photo, "button_text": "Open", "button_url": "https://santa.test"},
        }
        assert client.put(path, headers=owner_headers, json=body).status_code == 200
        edited = client.put(path, headers=owner_headers, json={**body, "revision": 1})
        assert edited.status_code == 200
        assert (
            client.post(confirm_path, headers=owner_headers, json={"revision": 1}).status_code
            == 409
        )
        assert (
            client.post(confirm_path, headers=other_admin, json={"revision": 2}).status_code == 403
        )

        def confirm(_: int) -> dict[str, Any]:
            response = client.post(confirm_path, headers=owner_headers, json={"revision": 2})
            assert response.status_code == 202, response.text
            return dict(response.json())

        count = client.get(f"{ADMIN}/broadcast-audience", headers=owner_headers).json()["count"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert list(pool.map(confirm, range(2))) == [{"count": count}] * 2
        assert count >= 3
        assert (
            client.put(path, headers=owner_headers, json={**body, "revision": 2}).status_code == 409
        )
        game_room_id = UUID(room_id)
        assert (
            client.post(
                "/api/v1/rooms/join", headers=unauthorized, json={"code": invitation["code"]}
            ).status_code
            == 200
        )
        assert (
            client.post(f"/api/v1/rooms/{room_id}/draw", headers=owner_headers).status_code == 200
        )
        assert client.portal is not None
        client.portal.call(simulate, count)

    disabled = create_app(
        Settings(
            database_url=SecretStr(db),
            bot_service_token=SecretStr(SERVICE),
            system_admin_telegram_ids=str(first),
        )
    )
    with TestClient(disabled) as client:
        headers = bearer(client, first)
        assert client.get("/internal/v1/stats", headers=headers).status_code == 200
        assert client.get(f"{ADMIN}/broadcast-audience", headers=headers).status_code == 403
