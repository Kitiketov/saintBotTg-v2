import hashlib
import hmac
import json
import os
from secrets import randbelow
from time import time
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app

WEB_ORIGIN = "https://santa.test"
TG_TOKEN = "12345:synthetic-telegram-token"
SERVICE_TOKEN = "synthetic-only-bot-credential-0000000000"
LOGIN = "/api/v1/auth/telegram"
EXCHANGE = "/internal/v1/auth/telegram"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/users/me"
ORIGIN = {"Origin": WEB_ORIGIN}
SERVICE = {"Authorization": f"Bearer {SERVICE_TOKEN}"}


def settings(database_url: str, rate_limit: int = 120) -> Settings:
    return Settings(
        database_url=SecretStr(database_url),
        telegram_bot_token=SecretStr(TG_TOKEN),
        bot_service_token=SecretStr(SERVICE_TOKEN),
        web_origin=WEB_ORIGIN,
        auth_requests_per_minute=rate_limit,
    )


def sign_init_data(telegram_user_id: int, *, age: int = 0) -> str:
    fields = {
        "auth_date": str(int(time()) - age),
        "user": json.dumps({"id": telegram_user_id, "first_name": "Ада"}),
    }
    key = hmac.new(b"WebAppData", TG_TOKEN.encode(), hashlib.sha256).digest()
    message = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    fields["hash"] = hmac.new(key, message.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


@pytest.fixture
def rejected_client() -> TestClient:
    return TestClient(
        create_app(settings("postgresql+asyncpg://santa:private@127.0.0.1:1/santa")),
        base_url=WEB_ORIGIN,
    )


def test_rejects_untrusted_access_and_redacts_auth_validation_errors(
    rejected_client: TestClient,
) -> None:
    with rejected_client as client:
        assert client.get(ME).status_code == 401
        assert client.post(EXCHANGE, json={"telegram_user_id": "42"}).status_code == 401
        assert client.get(ME, headers=SERVICE).status_code == 401
        response = client.post(LOGIN, json={"init_data": sign_init_data(42)})
        assert response.status_code == 403
        assert response.json()["code"] == "invalid_origin"
        response = client.post(LOGIN, headers=ORIGIN, json={"init_data": "hash=forged"})
        assert response.status_code == 401
        assert "set-cookie" not in response.headers
        secret_input = "must-not-echo-this-password"
        response = client.post(LOGIN, headers=ORIGIN, json={"init_data": [secret_input]})
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["body", "init_data"]
        assert secret_input not in response.text


def test_rate_limit_applies_before_credential_checks() -> None:
    app = create_app(settings("postgresql+asyncpg://santa:private@127.0.0.1:1/santa", rate_limit=1))
    with TestClient(app, base_url=WEB_ORIGIN) as client:
        assert client.post(LOGIN, headers=ORIGIN, json={"init_data": "a=b"}).status_code == 401
        response = client.post(LOGIN, headers=ORIGIN, json={"init_data": "a=b"})
        assert response.status_code == 429
        assert response.json()["code"] == "rate_limited"
        assert 1 <= int(response.headers["Retry-After"]) <= 60
        assert client.post(EXCHANGE, json={"telegram_user_id": "42"}).status_code == 401


def test_both_channels_share_an_account_but_revoke_sessions_independently() -> None:
    database_url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL system tests")
    subject = randbelow(2**51) + 2**51
    app = create_app(settings(database_url))

    with TestClient(app, base_url=WEB_ORIGIN) as client:
        login = client.post(LOGIN, headers=ORIGIN, json={"init_data": sign_init_data(subject)})
        assert login.status_code == 200
        assert login.json()["display_name"] == "Ада"
        assert login.headers["Cache-Control"] == "no-store"
        attributes = login.headers["Set-Cookie"].lower()
        assert {"secure", "httponly", "samesite=lax"} <= set(attributes.split("; "))
        cookie = client.cookies["santa_session"]
        assert client.get(ME).json() == login.json()

        exchange = client.post(EXCHANGE, headers=SERVICE, json={"telegram_user_id": f"0{subject}"})
        assert exchange.status_code == 200
        bot_session = exchange.json()
        assert bot_session["user"] == login.json()
        assert bot_session["token_type"] == "bearer"
        assert bot_session["expires_in"] == 300
        bearer = {"Authorization": f"Bearer {bot_session['access_token']}"}

        assert client.get(ME, headers=bearer).json() == login.json()
        assert client.get(ME, headers={"Authorization": f"Bearer {cookie}"}).status_code == 401
        disguised_bearer = {"Cookie": f"santa_session={bot_session['access_token']}"}
        assert client.get(ME, headers=disguised_bearer).status_code == 401
        assert (
            client.post(EXCHANGE, headers=bearer, json={"telegram_user_id": "42"}).status_code
            == 401
        )

        response = client.post(LOGOUT, headers={"Origin": "https://evil.test"})
        assert response.status_code == 403
        assert client.get(ME).status_code == 200
        assert client.post(LOGOUT, headers=ORIGIN).status_code == 204
        assert client.get(ME, headers={"Cookie": f"santa_session={cookie}"}).status_code == 401
        assert client.get(ME, headers=bearer).status_code == 200
        assert client.post(LOGOUT, headers=bearer).status_code == 204
        assert client.get(ME, headers=bearer).status_code == 401


def test_bot_exchange_rate_limits_the_verified_subject_instead_of_the_bot_ip() -> None:
    database_url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL system tests")
    config = settings(database_url, rate_limit=1)
    config.bot_auth_requests_per_minute = 1
    app = create_app(config)
    first_subject = randbelow(2**50) + 2**50

    with TestClient(app, base_url=WEB_ORIGIN) as client:
        for _ in range(3):
            assert (
                client.post(EXCHANGE, json={"telegram_user_id": str(first_subject)}).status_code
                == 401
            )
        assert client.post(LOGIN, headers=ORIGIN, json={"init_data": "a=b"}).status_code == 401
        assert client.post(LOGIN, headers=ORIGIN, json={"init_data": "a=b"}).status_code == 429
        for subject in range(first_subject, first_subject + 130):
            response = client.post(
                EXCHANGE, headers=SERVICE, json={"telegram_user_id": str(subject)}
            )
            assert response.status_code == 200
        repeated = client.post(
            EXCHANGE, headers=SERVICE, json={"telegram_user_id": f"0{first_subject}"}
        )
        assert repeated.status_code == 429
        assert 1 <= int(repeated.headers["Retry-After"]) <= 60


def test_stale_signed_launch_can_only_resume_its_existing_cookie() -> None:
    database_url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL system tests")
    subject = randbelow(2**50) + 2**50
    stale = sign_init_data(subject, age=301)
    with TestClient(create_app(settings(database_url)), base_url=WEB_ORIGIN) as client:

        def login(init_data: str) -> Response:
            return client.post(LOGIN, headers=ORIGIN, json={"init_data": init_data})

        assert login(stale).status_code == 401
        fresh = login(sign_init_data(subject))
        assert fresh.status_code == 200
        resumed = login(stale)
        assert resumed.status_code == 200
        assert resumed.json() == fresh.json()
        assert "Set-Cookie" not in resumed.headers
        assert login(sign_init_data(subject + 1, age=301)).status_code == 401
        assert login(stale.replace("hash=", "hash=0")).status_code == 401
        assert client.post(LOGOUT, headers=ORIGIN).status_code == 204
        assert login(stale).status_code == 401
