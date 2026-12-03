"""Explain ORM reads with the synthetic fixture from seed.sql."""

import hashlib
from uuid import UUID

from app.core.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine


def room_id(index):
    return str(
        UUID(hashlib.md5(f"room:{index}".encode(), usedforsecurity=False).hexdigest())
    )


settings = Settings()
if make_url(settings.database_url.get_secret_value()).database != "santa_benchmark":
    raise SystemExit("Use the dedicated santa_benchmark database")
app = create_app(settings)
engine = app.state.container.get(AsyncEngine)
queries = []


@event.listens_for(engine.sync_engine, "before_cursor_execute")
def capture(connection, cursor, statement, params, context, many):
    if statement.startswith("SELECT") and "sessions.token_hash" not in statement:
        queries.append((statement, params))


async def explain():
    async with engine.connect() as conn:
        for index, (statement, arguments) in enumerate(queries):
            result = await conn.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + statement, arguments
            )
            print("query", index + 1, " ".join(statement.split())[:260])
            print("\n".join(plan[0] for plan in result))


with TestClient(app) as client:
    subject = 1
    room = room_id(0)
    for endpoint, actor in (
        (f"/api/v1/rooms/{room}", subject),
        (f"/api/v1/rooms/{room}/members", subject),
        (f"/api/v1/rooms/{room}/wishlist/me", subject),
        ("/api/v1/rooms?scope=history", subject),
        (f"/api/v1/rooms/{room_id(200)}", 1001),
    ):
        before = len(queries)
        response = client.get(
            endpoint, headers={"Authorization": f"Bearer test:{actor:038}"}
        )
        print(
            "endpoint", endpoint, response.status_code, "queries", len(queries) - before
        )
    event.remove(engine.sync_engine, "before_cursor_execute", capture)
    client.portal.call(explain)
