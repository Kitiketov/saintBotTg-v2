from datetime import UTC, datetime

from app.modules.auth.application.errors import ExpiredTelegramLaunch
from app.modules.auth.application.ports.telegram_verifier import TelegramVerifier
from app.modules.auth.application.use_cases.authenticate_session import AuthenticateSession
from app.modules.auth.application.use_cases.issue_session import IssueSession
from app.modules.auth.domain.entities.session import (
    AuthenticatedSession,
    IssuedSession,
    SessionKind,
)


class LoginTelegram:
    def __init__(
        self, verifier: TelegramVerifier, issuer: IssueSession, authenticate: AuthenticateSession
    ) -> None:
        self.verifier = verifier
        self.issuer = issuer
        self.authenticate = authenticate

    async def execute(
        self, init_data: str, cookie: str | None = None
    ) -> IssuedSession | AuthenticatedSession:
        try:
            identity = self.verifier.verify(init_data, datetime.now(UTC))
        except ExpiredTelegramLaunch as error:
            if cookie is None:
                raise
            return await self.authenticate.execute(
                cookie, SessionKind.COOKIE, telegram_subject=error.subject
            )
        return await self.issuer.execute(identity, SessionKind.COOKIE)
