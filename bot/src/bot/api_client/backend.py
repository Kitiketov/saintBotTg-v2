from collections import OrderedDict
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from time import monotonic
from uuid import UUID, uuid4

import httpx

from bot.api_client.generated.api.internal import exchange_bot_session
from bot.api_client.generated.client import AuthenticatedClient
from bot.api_client.generated.models import BotSessionRequest, BotSessionResponse, Error
from bot.api_client.generated.types import Response

type Operation[T] = Callable[[AuthenticatedClient], Awaitable[Response[T]]]


class BackendError(Exception):
    def __init__(
        self, status: int, code: str, request_id: str, retry_after: int | None = None
    ) -> None:
        self.status = status
        self.code = code
        self.request_id = request_id
        self.retry_after = retry_after


@dataclass(frozen=True, slots=True)
class CachedSession:
    token: str = field(repr=False)
    expires_at: float
    username: str | None = None


class Backend:
    def __init__(
        self,
        base_url: str,
        service_token: str,
        timeout: float,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._service_token = service_token
        self._identity: ContextVar[tuple[str, str]] = ContextVar("backend_identity")
        self._sessions: OrderedDict[int, CachedSession] = OrderedDict()
        self._http = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            transport=transport,
            follow_redirects=False,
            trust_env=False,
            event_hooks={"request": [self._authorize_request]},
        )
        # The request hook attaches a per-operation credential on the shared HTTP client.
        self._client = AuthenticatedClient(
            base_url=base_url,
            token="",
        ).set_async_httpx_client(self._http)

    async def close(self) -> None:
        await self._http.aclose()

    async def _authorize_request(self, request: httpx.Request) -> None:
        credential, request_id = self._identity.get()
        request.headers["Authorization"] = f"Bearer {credential}"
        request.headers["X-Request-ID"] = request_id

    async def _request[T](
        self,
        operation: Operation[T],
        credential: str,
        request_id: str,
    ) -> Response[T]:
        marker = self._identity.set((credential, request_id))
        try:
            return await operation(self._client)
        except httpx.RequestError:
            raise BackendError(503, "backend_unavailable", request_id) from None
        except (ValueError, KeyError, TypeError):
            raise BackendError(502, "invalid_backend_response", request_id) from None
        finally:
            self._identity.reset(marker)

    async def _session(
        self, user_id: int, display_name: str, request_id: str, username: str | None
    ) -> str:
        cached = self._sessions.get(user_id)
        if cached is not None and cached.expires_at > monotonic() and cached.username == username:
            self._sessions.move_to_end(user_id)
            return cached.token
        # Measure from before the exchange so a slow response cannot extend the cached TTL.
        started = monotonic()
        response = await self._request(
            lambda client: exchange_bot_session.asyncio_detailed(
                client=client,
                body=BotSessionRequest(str(user_id), display_name=display_name, username=username),
            ),
            self._service_token,
            request_id,
        )
        self._check(response, request_id)
        session = response.parsed
        if not isinstance(session, BotSessionResponse):
            raise BackendError(502, "invalid_backend_response", request_id)
        self._sessions[user_id] = CachedSession(
            session.access_token, started + session.expires_in - 3, username
        )
        self._sessions.move_to_end(user_id)
        if len(self._sessions) > 4096:
            self._sessions.popitem(last=False)
        return session.access_token

    async def as_user[T](
        self,
        operation: Operation[T],
        user_id: int,
        display_name: str,
        request_id: str,
        username: str | None,
    ) -> Response[T]:
        credential = await self._session(user_id, display_name, request_id, username)
        response = await self._request(operation, credential, request_id)
        if response.status_code == 401:
            existing = self._sessions.get(user_id)
            if existing is not None and existing.token == credential:
                self._sessions.pop(user_id)
            credential = await self._session(user_id, display_name, request_id, username)
            response = await self._request(operation, credential, request_id)
        self._check(response, request_id)
        return response

    @staticmethod
    def _check[T](response: Response[T], request_id: str) -> None:
        if 200 <= response.status_code < 300:
            return
        code = response.parsed.code if isinstance(response.parsed, Error) else "backend_error"
        remote_id = response.headers.get("X-Request-ID")
        if remote_id is not None:
            try:
                request_id = str(UUID(remote_id))
            except ValueError:
                pass
        wait = response.headers.get("Retry-After", "")
        retry_after = int(wait) if wait.isascii() and wait.isdecimal() and len(wait) < 10 else None
        raise BackendError(response.status_code, code, request_id, retry_after)


class UserAPI:
    def __init__(
        self, backend: Backend, user_id: int, display_name: str, username: str | None = None
    ) -> None:
        self.backend = backend
        self.user_id = user_id
        self.display_name = display_name
        self.username = username
        self.request_id = str(uuid4())

    async def _call[T](self, operation: Operation[T]) -> Response[T]:
        return await self.backend.as_user(
            operation,
            self.user_id,
            self.display_name,
            self.request_id,
            self.username,
        )

    async def model[R, T](self, operation: Operation[R], kind: type[T]) -> T:
        result = (await self._call(operation)).parsed
        if not isinstance(result, kind):
            raise BackendError(502, "invalid_backend_response", self.request_id)
        return result

    async def list_of[R, T](self, operation: Operation[R], kind: type[T]) -> list[T]:
        result = (await self._call(operation)).parsed
        if not isinstance(result, list) or not all(isinstance(item, kind) for item in result):
            raise BackendError(502, "invalid_backend_response", self.request_id)
        return [item for item in result if isinstance(item, kind)]

    async def command[T](self, operation: Operation[T]) -> None:
        await self._call(operation)
