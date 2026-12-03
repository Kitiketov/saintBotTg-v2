from datetime import UTC, datetime

from app.modules.auth.application.errors import InvalidCredentials
from app.modules.auth.application.ports.unit_of_work import AuthUnitOfWork
from app.modules.auth.application.session_policy import session_token_hash
from app.modules.auth.domain.entities.session import AuthenticatedSession, SessionKind


class AuthenticateSession:
    def __init__(self, uow: AuthUnitOfWork) -> None:
        self.uow = uow

    async def execute(
        self, token: str, kind: SessionKind, *, telegram_subject: str | None = None
    ) -> AuthenticatedSession:
        if len(token) != 43 or not token.isascii():
            raise InvalidCredentials
        async with self.uow:
            session = await self.uow.auth.find_session(
                session_token_hash(token),
                kind,
                datetime.now(UTC),
                telegram_subject=telegram_subject,
            )
        if session is None:
            raise InvalidCredentials
        return session
