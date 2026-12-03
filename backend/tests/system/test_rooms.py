import hmac
import json
import os
import re
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from secrets import randbelow
from time import time
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app

ORIGIN = "https://santa.test"
TG_TOKEN = "12345:synthetic-rooms-token"
SERVICE_TOKEN = "synthetic-only-bot-credential-for-rooms"
ROOMS = "/api/v1/rooms"
RULES = {
    "budget_min": 15.25,
    "budget_max": None,
    "currency": "RUB",
    "exchange_date": None,
    "exchange_type": "secret",
}


@pytest.fixture
def client() -> Iterator[TestClient]:
    url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for rooms system tests")
    settings = Settings(
        database_url=SecretStr(url),
        telegram_bot_token=SecretStr(TG_TOKEN),
        bot_service_token=SecretStr(SERVICE_TOKEN),
        web_origin=ORIGIN,
        telegram_bot_username="SantaTestBot",
        invitation_requests_per_minute=8,
    )
    with TestClient(create_app(settings), base_url=ORIGIN) as testing_client:
        yield testing_client


def bot_auth(client: TestClient, subject: int | None = None) -> dict[str, str]:
    user_id = subject if subject is not None else randbelow(2**51) + 2**51
    response = client.post(
        "/internal/v1/auth/telegram",
        headers={"Authorization": f"Bearer {SERVICE_TOKEN}"},
        json={"telegram_user_id": str(user_id), "display_name": "Участник"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def mini_app_auth(client: TestClient, subject: int) -> None:
    fields = {
        "auth_date": str(int(time())),
        "user": json.dumps({"id": subject, "first_name": "Организатор"}),
    }
    key = hmac.digest(b"WebAppData", TG_TOKEN.encode(), "sha256")
    message = "\n".join(f"{name}={value}" for name, value in sorted(fields.items()))
    fields["hash"] = hmac.digest(key, message.encode(), "sha256").hex()
    response = client.post(
        "/api/v1/auth/telegram",
        json={"init_data": urlencode(fields)},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 200


def test_create_update_and_cancel_room_visible_via_both_clients(client: TestClient) -> None:
    subject = randbelow(2**51) + 2**51
    owner = bot_auth(client, subject)
    outsider = bot_auth(client)
    request = {"name": "  Декабрь  ", "participates": False, "settings": RULES}
    assert client.post(ROOMS, json=request).status_code == 401
    invalid = {**request, "settings": {**RULES, "budget_max": 10}}
    assert client.post(ROOMS, headers=owner, json=invalid).status_code == 422

    assert client.post(ROOMS, headers=owner, json={**request, "name": "a" * 16}).status_code == 422

    created = client.post(ROOMS, headers=owner, json=request)
    assert created.status_code == 201
    room = created.json()
    room_url = f"{ROOMS}/{room['id']}"
    assert room["name"] == "Декабрь"
    assert room["settings"] == RULES
    assert room["stats"]["participants"] == 0
    assert room["capabilities"]["cancel_room"]
    assert not room["capabilities"]["start_draw"]
    assert room["assignment"] is None
    assert client.get(room_url, headers=outsider).status_code == 404
    assert client.get(f"{room_url}/members", headers=outsider).status_code == 404
    assert client.post(f"{room_url}/complete", headers=owner).status_code == 409
    assert client.patch(room_url, headers=owner, json={"name": None}).status_code == 422

    mini_app_auth(client, subject)
    summary = client.get(ROOMS, params={"scope": "active", "limit": 1}).json()[0]
    assert summary["id"] == room["id"]
    assert summary["my_membership"]["id"] == room["my_membership"]["id"]
    assert client.patch(room_url, json={"name": "Январь"}).status_code == 403
    origin = {"Origin": ORIGIN}
    assert client.patch(room_url, json={"name": "a" * 16}, headers=origin).status_code == 422
    updated = client.patch(room_url, json={"name": "a" * 15}, headers=origin)
    assert updated.status_code == 200
    assert client.get(room_url, headers=owner).json()["name"] == "a" * 15

    cancelled = client.post(f"{room_url}/cancel", headers=owner)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert not cancelled.json()["capabilities"]["edit_settings"]
    assert client.get(ROOMS, params={"scope": "active"}).json() == []
    assert [r["id"] for r in client.get(ROOMS, params={"scope": "history"}).json()] == [room["id"]]


def test_concurrent_creation_retries_reuse_room_and_gift_ids(client: TestClient) -> None:
    owner = bot_auth(client)
    outsider = bot_auth(client)
    keyed = {**owner, "Idempotency-Key": str(uuid4())}
    room_body = {"name": "Retry", "participates": True, "settings": RULES}

    def create_room(_: int) -> str:
        response = client.post(ROOMS, headers=keyed, json=room_body)
        assert response.status_code == 201
        return str(response.json()["id"])

    with ThreadPoolExecutor(max_workers=4) as executor:
        (room_id,) = set(executor.map(create_room, range(4)))
    assert [room["id"] for room in client.get(ROOMS, headers=owner).json()] == [room_id]
    assert (
        client.post(ROOMS, headers=keyed, json={**room_body, "name": "Changed"}).json()["code"]
        == "idempotency_conflict"
    )
    independently_created = client.post(ROOMS, headers={**keyed, **outsider}, json=room_body)
    assert independently_created.status_code == 201
    assert independently_created.json()["id"] != room_id

    room = f"{ROOMS}/{room_id}"
    items = f"{room}/wishlist/items"
    assert (
        client.post(
            items, headers=keyed, json={"title": "Gift", "media_ids": [str(uuid4())]}
        ).status_code
        == 404
    )

    def add_gift(_: int) -> str:
        response = client.post(items, headers=keyed, json={"title": "Gift"})
        assert response.status_code == 201
        return str(response.json()["id"])

    with ThreadPoolExecutor(max_workers=4) as executor:
        (item_id,) = set(executor.map(add_gift, range(4)))
    wishlist = client.get(f"{room}/wishlist/me", headers=owner).json()
    assert [item["id"] for item in wishlist["items"]] == [item_id]
    conflict = client.post(items, headers=keyed, json={"title": "Changed"})
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "idempotency_conflict"
    assert (
        client.post(items, headers={**keyed, **outsider}, json={"title": "Gift"}).status_code == 404
    )

    item_path = f"/api/v1/wishlist/items/{item_id}"
    assert client.patch(item_path, headers=outsider, json={"title": "Stolen"}).status_code == 404
    assert client.patch(item_path, headers=owner, json={"title": "Updated"}).status_code == 200
    replay = client.post(items, headers=keyed, json={"title": "Gift"})
    assert replay.status_code == 201
    assert replay.json()["title"] == "Updated"
    assert client.delete(item_path, headers=outsider).status_code == 404
    assert client.delete(item_path, headers=owner).status_code == 204
    assert client.post(items, headers=keyed, json={"title": "Gift"}).status_code == 404
    assert client.get(f"{room}/wishlist/me", headers=owner).json()["items"] == []


def test_concurrent_gifts_respect_wishlist_capacity(client: TestClient) -> None:
    owner = bot_auth(client)
    created = client.post(
        ROOMS, headers=owner, json={"name": "Wishlist", "participates": True, "settings": RULES}
    )
    assert created.status_code == 201
    room_url = f"{ROOMS}/{created.json()['id']}"
    items = f"{room_url}/wishlist/items"
    for index in range(19):
        assert client.post(items, headers=owner, json={"title": f"Gift {index}"}).status_code == 201

    keys = [{**owner, "Idempotency-Key": str(uuid4())} for _ in range(4)]

    def add_gift(headers: dict[str, str]) -> tuple[int, str]:
        response = client.post(items, headers=headers, json={"title": "Last gift"})
        return response.status_code, str(response.json().get("id") or response.json()["code"])

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(add_gift, keys))
    assert sum(status == 201 for status, _ in results) == 1
    assert [code for status, code in results if status == 409] == ["wishlist_full"] * 3
    assert len(client.get(f"{room_url}/wishlist/me", headers=owner).json()["items"]) == 20
    winner = next(i for i, (status, _) in enumerate(results) if status == 201)
    assert add_gift(keys[winner]) == results[winner]
    assert (
        client.delete(f"/api/v1/wishlist/items/{results[winner][1]}", headers=owner).status_code
        == 204
    )
    assert add_gift(keys[(winner + 1) % len(keys)])[0] == 201


def test_outsider_cannot_read_or_change_room_resources_by_id(client: TestClient) -> None:
    owner, outsider = bot_auth(client), bot_auth(client)
    created = client.post(
        ROOMS, headers=owner, json={"name": "Private", "participates": True, "settings": RULES}
    ).json()
    room = f"{ROOMS}/{created['id']}"
    member = created["my_membership"]["id"]
    for method, suffix, body in (
        ("GET", "", None),
        ("GET", "/members", None),
        ("GET", "/stats", None),
        ("GET", "/invitation", None),
        ("GET", "/assignment/me", None),
        ("GET", "/assignment/recipient", None),
        ("GET", "/wishlist/me", None),
        ("PATCH", "", {"name": "Intruder"}),
        ("PATCH", "/participation", {"participates": False}),
        ("PATCH", "/wishlist/me", {"comment": "Intruder"}),
        ("PUT", f"/admins/{member}", None),
        ("DELETE", f"/admins/{member}", None),
        ("DELETE", f"/members/{member}", None),
        ("DELETE", "/invitation", None),
        ("PUT", "/assignment/gift-ready", {"ready": True}),
        ("POST", "/invitation/rotate", None),
        ("POST", "/assignment/reveal", None),
        ("POST", "/draw", None),
        ("POST", "/complete", None),
        ("POST", "/cancel", None),
        ("POST", "/leave", None),
        ("POST", "/reminders", None),
    ):
        response = client.request(method, room + suffix, headers=outsider, json=body)
        assert response.status_code == 404, (method, suffix, response.json())
    assert client.get(room, headers=owner).json() == created


def test_invitation_rotation_and_revocation_and_admin_transfer(client: TestClient) -> None:
    owner, guest, outsider = (bot_auth(client) for _ in range(3))
    payload = {"name": "Обмен", "participates": False, "settings": RULES}
    created = client.post(ROOMS, headers=owner, json=payload).json()
    url = f"{ROOMS}/{created['id']}"
    owner_member = created["my_membership"]["id"]
    invitation = f"{url}/invitation"
    previous = client.get(invitation, headers=owner).json()
    code = previous["code"]
    assert re.fullmatch(r"[A-Z2-7]{8}", code)
    assert urlsplit(previous["share_url"]).query == f"startapp={code}"
    preview = client.get(f"/api/v1/invitations/{code.lower()}/preview", headers=guest)
    assert preview.json() == {"name": "Обмен", "settings": RULES, "can_join": True}
    assert preview.headers["Cache-Control"] == "no-store"
    owner_preview = client.get(f"/api/v1/invitations/{code}/preview", headers=owner)
    assert owner_preview.json() == {"name": "Обмен", "settings": RULES, "can_join": False}
    assert client.get(invitation, headers=outsider).status_code == 404

    rotated = client.post(f"{invitation}/rotate", headers=owner)
    assert rotated.status_code == 200
    new_code = rotated.json()["code"]
    assert re.fullmatch(r"[A-Z2-7]{8}", new_code)
    assert new_code != code
    assert client.get(f"/api/v1/invitations/{code}/preview", headers=guest).status_code == 404
    assert client.post(f"{ROOMS}/join", headers=guest, json={"code": code}).status_code == 404
    joined = client.post(f"{ROOMS}/join", headers=guest, json={"code": new_code})
    guest_member = joined.json()["my_membership"]["id"]
    repeated = client.post(f"{ROOMS}/join", headers=guest, json={"code": new_code})
    assert repeated.json()["my_membership"]["id"] == guest_member
    assert joined.json()["stats"]["participants"] == 1
    assert not joined.json()["capabilities"]["manage_admins"]
    assert client.post(f"{url}/leave", headers=owner).json()["code"] == "last_admin"
    assert client.get(invitation, headers=guest).status_code == 403

    assert client.put(f"{url}/admins/{guest_member}", headers=guest).status_code == 403
    assert client.put(f"{url}/admins/{guest_member}", headers=owner).json()["role"] == "admin"
    demoted = client.delete(f"{url}/admins/{owner_member}", headers=guest)
    assert demoted.json()["role"] == "member"
    assert not demoted.json()["participates"]
    assert (
        client.delete(f"{url}/admins/{guest_member}", headers=guest).json()["code"] == "last_admin"
    )
    participation = client.patch(f"{url}/participation", headers=owner, json={"participates": True})
    assert participation.json()["participates"]
    assert client.delete(f"{url}/members/{owner_member}", headers=guest).status_code == 204
    assert client.get(url, headers=owner).status_code == 404
    assert client.post(f"{ROOMS}/join", headers=owner, json={"code": new_code}).status_code == 403

    assert client.delete(invitation, headers=guest).status_code == 204
    assert client.get(invitation, headers=guest).status_code == 404
    assert (
        client.post(f"{ROOMS}/join", headers=outsider, json={"code": new_code}).status_code == 404
    )


def test_preview_and_join_share_a_rate_limit_without_revealing_room_ids(client: TestClient) -> None:
    actor = bot_auth(client)
    for _ in range(8):
        response = client.get("/api/v1/invitations/NOT-A-CODE/preview", headers=actor)
        assert response.status_code == 404
    result = client.post(f"{ROOMS}/join", headers=actor, json={"code": "NOT-A-CODE"})
    assert result.status_code == 429
    assert result.json()["code"] == "rate_limited"
    assert 1 <= int(result.headers["Retry-After"]) <= 60
