"""Claim and explain an unsent job on the isolated queue fixture."""

import argparse
import asyncio
from datetime import UTC, datetime

from app.container_factory import create_container
from app.core.config import Settings
from app.modules.notifications.application.ports.jobs import JobsUnitOfWork
from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine


async def run(expected: str) -> None:
    settings = Settings()
    if make_url(settings.database_url.get_secret_value()).database != "santa_benchmark":
        raise SystemExit("Use the dedicated santa_benchmark database")
    container = create_container(settings)
    engine = container.get(AsyncEngine)
    queries = []

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def capture(connection, cursor, statement, params, context, many):
        if "FOR UPDATE OF notification_jobs SKIP LOCKED" in statement:
            queries.append((statement, params))

    try:
        uow = container.get(JobsUnitOfWork)
        async with uow:
            job = await uow.queue.claim(datetime.now(UTC))
            if job is None or job.event != expected:
                raise RuntimeError(
                    f"Expected {expected}, received {job.event if job else 'no job'}"
                )
            print(f"First job: {job.event}")
            # Leaving without a commit rolls back the claim.

        event.remove(engine.sync_engine, "before_cursor_execute", capture)
        ((query, params),) = queries
        async with engine.connect() as conn:
            plan = await conn.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + query, params
            )
            print("\n".join(row[0] for row in plan))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected", choices=["broadcast", "draw_started"])
    asyncio.run(run(parser.parse_args().expected))
