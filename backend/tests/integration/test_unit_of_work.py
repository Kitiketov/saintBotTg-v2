import os
from uuid import uuid4

import pytest
from pydantic import SecretStr
from sqlalchemy import Column, Integer, MetaData, Table, insert, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.container_factory import create_container
from app.core.config import Settings
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork


class TableUnitOfWork(SqlAlchemyUnitOfWork):
    session: AsyncSession

    def _init_repositories(self, session: AsyncSession) -> None:
        self.session = session


@pytest.mark.asyncio
async def test_unit_of_work_commits_explicitly_and_rolls_back_uncommitted_writes() -> None:
    database_url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL integration tests")

    container = create_container(Settings(database_url=SecretStr(database_url)))
    container.register(TableUnitOfWork)
    first = container.get(TableUnitOfWork)
    second = container.get(TableUnitOfWork)
    engine = container.get(AsyncEngine)
    table = Table(f"uow_smoke_{uuid4().hex}", MetaData(), Column("id", Integer, primary_key=True))

    try:
        async with engine.begin() as connection:
            await connection.run_sync(table.create)

        assert first is not second
        async with first:
            await first.session.execute(insert(table).values(id=1))
            await first.commit()

        with pytest.raises(RuntimeError, match="abort transaction"):
            async with second:
                await second.session.execute(insert(table).values(id=2))
                raise RuntimeError("abort transaction")

        async with second:
            await second.session.execute(insert(table).values(id=3))

        async with second:
            assert second.session is not first.session
            ids = await second.session.scalars(select(table.c.id))
            assert ids.all() == [1]
    finally:
        try:
            async with engine.begin() as connection:
                await connection.run_sync(table.drop, checkfirst=True)
        finally:
            await engine.dispose()
