import asyncio
import os
from datetime import UTC, datetime, timedelta
from secrets import randbelow
from uuid import uuid4

import pytest
from pydantic import SecretStr
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.container_factory import create_container
from app.core.config import Settings
from app.modules.auth.application.errors import InvalidCredentials
from app.modules.auth.application.session_policy import session_token_hash
from app.modules.auth.application.use_cases.authenticate_session import AuthenticateSession
from app.modules.auth.application.use_cases.cleanup_sessions import CleanupSessions
from app.modules.auth.application.use_cases.issue_session import IssueSession
from app.modules.auth.domain.entities.session import SessionKind
from app.modules.auth.domain.entities.telegram_identity import TelegramIdentity
from app.modules.auth.infrastructure.persistence.models import SessionModel, UserIdentityModel
from app.modules.users.infrastructure.persistence.models import UserModel


@pytest.mark.asyncio
async def test_concurrent_login_creates_one_user_and_stores_only_session_digests() -> None:
    database_url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for PostgreSQL integration tests")
    container = create_container(Settings(database_url=SecretStr(database_url)))
    engine = container.get(AsyncEngine)
    identity = TelegramIdentity(str(randbelow(2**51) + 2**51), f"Concurrent {uuid4()}")
    kinds = [SessionKind.COOKIE, SessionKind.BEARER] * 4
    try:
        sessions = await asyncio.gather(
            *(container.get(IssueSession).execute(identity, kind) for kind in kinds)
        )
        user_ids = {session.user.id for session in sessions}
        assert len(user_ids) == 1
        (user_id,) = user_ids
        expected_digests = {session_token_hash(session.token) for session in sessions}

        async with engine.begin() as conn:
            user_count = await conn.scalar(
                select(func.count(UserModel.id)).where(
                    UserModel.display_name == identity.display_name
                )
            )
            identity_count = await conn.scalar(
                select(func.count(UserIdentityModel.id)).where(UserIdentityModel.user_id == user_id)
            )
            digests = await conn.scalars(
                select(SessionModel.token_hash).where(SessionModel.user_id == user_id)
            )
            assert user_count == identity_count == 1
            assert set(digests) == expected_digests
            assert len(expected_digests) == len(kinds)
            await conn.execute(
                update(SessionModel)
                .where(SessionModel.user_id == user_id, SessionModel.kind == SessionKind.BEARER)
                .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
            )
            await conn.execute(
                update(SessionModel)
                .where(SessionModel.token_hash == session_token_hash(sessions[2].token))
                .values(revoked_at=datetime.now(UTC))
            )

        with pytest.raises(InvalidCredentials):
            await container.get(AuthenticateSession).execute(sessions[1].token, SessionKind.BEARER)
        with pytest.raises(InvalidCredentials):
            await container.get(AuthenticateSession).execute(sessions[2].token, SessionKind.COOKIE)
        removed = await asyncio.gather(
            *(container.get(CleanupSessions).execute() for _ in range(2))
        )
        assert sum(removed) >= 5
        async with engine.connect() as conn:
            retained = await conn.scalars(
                select(SessionModel.token_hash).where(SessionModel.user_id == user_id)
            )
            assert set(retained) == {session_token_hash(sessions[i].token) for i in (0, 4, 6)}
        actor = await container.get(AuthenticateSession).execute(
            sessions[0].token, SessionKind.COOKIE
        )
        assert actor.user.id == user_id
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(
                    delete(UserModel).where(UserModel.display_name == identity.display_name)
                )
        finally:
            await engine.dispose()
