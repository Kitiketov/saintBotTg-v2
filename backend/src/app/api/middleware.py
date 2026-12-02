import logging
import re
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import request_id
from app.infrastructure.observability.metrics import Metrics

logger = logging.getLogger(__name__)
REQUEST_ID_PATTERN = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.IGNORECASE)
HTTP_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"})


class RequestMiddleware:
    def __init__(self, app: ASGIApp, metrics: Metrics) -> None:
        self.app = app
        self.metrics = metrics

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope).getlist("x-request-id")
        supplied = headers[0] if len(headers) == 1 else ""
        correlation_id = (
            supplied.lower() if REQUEST_ID_PATTERN.fullmatch(supplied) else str(uuid4())
        )
        token = request_id.set(correlation_id)
        started = perf_counter()
        status = 500
        response_started = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["x-request-id"] = correlation_id
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            logger.error("http_request_failed")
            if response_started:
                raise RuntimeError("HTTP response interrupted") from None
            response = JSONResponse(
                {"code": "internal_error", "message": "Internal server error"}, status_code=500
            )
            await response(scope, receive, send_with_request_id)
        finally:
            request_id.reset(token)
            route = scope.get("route")
            route_template = route.path if isinstance(route, Route) else "unmatched"
            method = scope["method"] if scope["method"] in HTTP_METHODS else "OTHER"
            self.metrics.http_requests.labels(method, route_template, f"{status // 100}xx").inc()
            self.metrics.http_duration.labels(method, route_template).observe(
                perf_counter() - started
            )
