import logging
import os
import re
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.logging import RequestContextFilter
from app.main import create_app


@pytest.fixture
def unavailable_database() -> Settings:
    return Settings(
        database_url=SecretStr("postgresql+asyncpg://santa:private@127.0.0.1:1/santa"),
        readiness_timeout_seconds=0.25,
    )


def test_liveness_and_operational_routes_are_excluded_from_openapi(
    unavailable_database: Settings,
) -> None:
    with TestClient(create_app(unavailable_database)) as client:
        response = client.get("/health/live")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        documented_routes = client.get("/openapi.json").json()["paths"]
        assert {"/health/live", "/health/ready", "/metrics"}.isdisjoint(documented_routes)


def test_readiness_returns_503_with_correlation_id_on_database_failure(
    unavailable_database: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    correlation_id = str(uuid4())
    with TestClient(create_app(unavailable_database)) as client:
        response = client.get("/health/ready", headers={"X-Request-ID": correlation_id})

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert response.headers["X-Request-ID"] == correlation_id
    assert "database_readiness_failed" in caplog.messages
    assert "private" not in caplog.text


def test_error_boundary_redacts_response_and_logs(
    unavailable_database: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    app = create_app(unavailable_database)

    @app.get("/test/{parameter}")
    async def failing_endpoint(parameter: str) -> None:
        raise RuntimeError(f"private {parameter}")

    logger = logging.getLogger("app.api.middleware")
    context_filter = RequestContextFilter()
    logger.addFilter(context_filter)
    try:
        with TestClient(app) as client:
            response = client.get("/test/hidden", headers={"X-Request-ID": "private"})
            generated_id = response.headers["X-Request-ID"]
            UUID(generated_id)
            assert response.status_code == 500
            assert response.json()["code"] == "internal_error"
            assert response.headers["Cache-Control"] == "no-store"
            assert "private" not in response.text

            client.request("CUSTOM", "/unknown/hidden")
            body = client.get("/metrics").text
    finally:
        logger.removeFilter(context_filter)

    records = [
        record for record in caplog.records if record.message.startswith("http_request_failed")
    ]
    assert len(records) == 1
    assert records[0].__dict__["request_id"] == generated_id
    assert "type=RuntimeError route=/test/{parameter}" in records[0].message
    assert "frames=app.api.middleware." in records[0].message
    assert "private" not in caplog.text
    assert 'method="GET",route_template="/test/{parameter}",status_class="5xx"' in body
    assert 'method="OTHER",route_template="unmatched",status_class="4xx"' in body
    assert "/test/hidden" not in body
    assert "/unknown/hidden" not in body


def test_postgres_readiness_and_metrics() -> None:
    database_url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL smoke tests")

    with TestClient(create_app(Settings(database_url=SecretStr(database_url)))) as client:
        response = client.get("/health/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        metrics = client.get("/metrics")

    assert metrics.status_code == 200
    assert "text/plain" in metrics.headers["Content-Type"]
    assert 'santa_db_query_duration_seconds_count{operation="select"}' in metrics.text
    assert 'santa_notification_jobs{status="pending"}' in metrics.text
    assert 'santa_rooms{status="registration"} ' in metrics.text
    for name in ("santa_active_participants", "santa_wishlists_filled", "santa_gifts_ready"):
        assert f"\n{name} " in metrics.text
        assert f"\n{name} NaN" not in metrics.text
    assert 'santa_db_pool_checked_out{service="api"} 0.0' in metrics.text
    assert 'method="GET",route_template="/health/ready",status_class="2xx"' in metrics.text


@pytest.mark.parametrize("streamed", [False, True])
def test_json_requests_are_limited_before_validation(
    unavailable_database: Settings, streamed: bool
) -> None:
    headers = {"Content-Type": "application/json"}
    chunks = [b'{"init_data":"', b"x" * (128 * 1024), b"x" * (128 * 1024), b'"}']
    with TestClient(create_app(unavailable_database)) as client:
        response = client.post(
            "/api/v1/auth/telegram",
            headers=headers,
            content=iter(chunks) if streamed else b"".join(chunks),
        )
    assert response.status_code == 413
    assert response.json()["code"] == "request_too_large"
    assert response.headers["Cache-Control"] == "no-store"
    UUID(response.headers["X-Request-ID"])


def test_all_documented_routes_require_their_configured_credentials(
    unavailable_database: Settings,
) -> None:
    config = Settings(
        database_url=unavailable_database.database_url,
        bot_service_token=SecretStr("synthetic-service-token-for-route-audit"),
    )
    app = create_app(config)
    with TestClient(app) as client:
        for path, methods in app.openapi()["paths"].items():
            if path == "/api/v1/auth/telegram":
                continue  # Covered by signed initData and Origin tests.
            concrete_path = re.sub(r"{[^{}]+}", str(uuid4()), path)
            for method in methods:
                response = client.request(method, concrete_path)
                assert response.status_code == 401, (method, path, response.json())
