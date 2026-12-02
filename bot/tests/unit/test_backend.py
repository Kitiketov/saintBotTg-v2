import asyncio
from uuid import uuid4

import httpx
import pytest

from bot.api_client.backend import Backend, BackendError, UserAPI
from bot.api_client.generated.api.users import get_me
from bot.api_client.generated.models import User


def session(subject: str, *, expires_in: int = 300) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "access_token": f"user-{subject}",
            "token_type": "bearer",
            "expires_in": expires_in,
            "user": {"id": str(uuid4()), "display_name": subject},
        },
    )


@pytest.mark.asyncio
async def test_backend_refreshes_only_on_401_and_propagates_request_id() -> None:
    auth: list[str] = []
    requests: list[tuple[str, str]] = []

    def respond(request: httpx.Request) -> httpx.Response:
        token = request.headers["Authorization"]
        requests.append((request.url.path, request.headers["X-Request-ID"]))
        if request.url.path == "/internal/v1/auth/telegram":
            assert token == "Bearer synthetic-service"
            auth.append(f"access-{len(auth) + 1}")
            return httpx.Response(
                200,
                json={
                    "access_token": auth[-1],
                    "token_type": "bearer",
                    "expires_in": 300,
                    "user": {"id": str(uuid4()), "display_name": "Actor"},
                },
            )
        if token == "Bearer access-1":
            return httpx.Response(401, json={"code": "unauthenticated", "message": "ignore"})
        assert token == "Bearer access-2"
        return httpx.Response(200, json={"id": str(uuid4()), "display_name": "Actor"})

    backend = Backend(
        "http://backend.test",
        "synthetic-service",
        5,
        transport=httpx.MockTransport(respond),
    )
    try:
        api = UserAPI(backend, 1001, "Actor")
        operation = get_me.asyncio_detailed
        assert (
            await api.model(lambda client: operation(client=client), User)
        ).display_name == "Actor"
        assert len(auth) == 2
        assert {request_id for _, request_id in requests} == {api.request_id}
        await api.model(lambda client: operation(client=client), User)
        assert len(auth) == 2
    finally:
        await backend.close()


@pytest.mark.asyncio
async def test_concurrent_users_keep_their_own_bearers_and_correlation_ids() -> None:
    reached = asyncio.Event()
    seen: dict[str, str] = {}

    async def respond(request: httpx.Request) -> httpx.Response:
        credential = request.headers["Authorization"]
        if request.url.path == "/internal/v1/auth/telegram":
            assert credential == "Bearer service"
            import json

            return session(json.loads(request.content)["telegram_user_id"])
        subject = credential.removeprefix("Bearer user-")
        seen[subject] = request.headers["X-Request-ID"]
        if len(seen) == 2:
            reached.set()
        await reached.wait()
        return httpx.Response(200, json={"id": str(uuid4()), "display_name": subject})

    backend = Backend("http://backend.test", "service", 5, transport=httpx.MockTransport(respond))
    try:
        first = UserAPI(backend, 1001, "First")
        second = UserAPI(backend, 1002, "Second")
        async with asyncio.timeout(2):
            a, b = await asyncio.gather(
                first.model(lambda client: get_me.asyncio_detailed(client=client), User),
                second.model(lambda client: get_me.asyncio_detailed(client=client), User),
            )
        assert (a.display_name, b.display_name) == ("1001", "1002")
        assert seen == {"1001": first.request_id, "1002": second.request_id}
    finally:
        await backend.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("failure", "status", "code"),
    [
        ("timeout", 503, "backend_unavailable"),
        ("malformed_json", 502, "invalid_backend_response"),
        ("forbidden", 403, "forbidden"),
        ("rate_limit", 429, "rate_limited"),
    ],
)
async def test_http_errors_are_classified_without_retrying_operations(
    failure: str,
    status: int,
    code: str,
) -> None:
    calls: list[str] = []
    upstream = str(uuid4())

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == "/internal/v1/auth/telegram":
            return session("1001")
        if failure == "timeout":
            raise httpx.ReadTimeout("sensitive transport details", request=request)
        if failure == "malformed_json":
            return httpx.Response(200, content=b"malformed backend response")
        return httpx.Response(
            status,
            json={"code": code, "message": "sensitive error details"},
            headers={"X-Request-ID": upstream},
        )

    backend = Backend("http://backend.test", "service", 5, transport=httpx.MockTransport(respond))
    try:
        api = UserAPI(backend, 1001, "Actor")
        with pytest.raises(BackendError) as error:
            await api.model(lambda client: get_me.asyncio_detailed(client=client), User)
        assert (error.value.status, error.value.code) == (status, code)
        assert error.value.request_id == (upstream if status in {403, 429} else api.request_id)
        assert "sensitive" not in str(error.value)
        assert calls == ["/internal/v1/auth/telegram", "/api/v1/users/me"]
    finally:
        await backend.close()
