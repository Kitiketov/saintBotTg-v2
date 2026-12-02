from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe

from app.modules.auth.application.ports.unit_of_work import AuthUnitOfWork
from app.modules.auth.application.session_policy import SessionPolicy, session_token_hash
from app.modules.auth.domain.entities.session import IssuedSession, SessionKind
from app.modules.auth.domain.entities.telegram_identity import TelegramIdentity


class IssueSession:
    def __init__(self, uow: AuthUnitOfWork, policy: SessionPolicy) -> None:
        self.uow = uow
        self.policy = policy

    async def execute(self, identity: TelegramIdentity, kind: SessionKind) -> IssuedSession:
        ttl = (
            self.policy.cookie_ttl_seconds
            if kind is SessionKind.COOKIE
            else self.policy.bearer_ttl_seconds
        )
        token = token_urlsafe(32)
        now = datetime.now(UTC)
        async with self.uow:
            user = await self.uow.auth.resolve_user(identity, now)
            await self.uow.auth.add_session(
                user.id, kind, session_token_hash(token), now + timedelta(seconds=ttl)
            )
            await self.uow.commit()
        return IssuedSession(token=token, expires_in=ttl, user=user)
