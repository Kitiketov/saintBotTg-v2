from uuid import uuid4

import httpx
import pytest

from bot.api_client.backend import Backend, UserAPI
from bot.api_client.generated.api.users import get_me
from bot.api_client.generated.models import User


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
