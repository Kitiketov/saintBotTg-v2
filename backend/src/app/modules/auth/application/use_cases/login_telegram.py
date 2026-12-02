from datetime import UTC, datetime

from app.modules.auth.application.ports.telegram_verifier import TelegramVerifier
from app.modules.auth.application.use_cases.issue_session import IssueSession
from app.modules.auth.domain.entities.session import IssuedSession, SessionKind


class LoginTelegram:
    def __init__(self, verifier: TelegramVerifier, issuer: IssueSession) -> None:
        self.verifier = verifier
        self.issuer = issuer

    async def execute(self, init_data: str) -> IssuedSession:
        identity = self.verifier.verify(init_data, datetime.now(UTC))
        return await self.issuer.execute(identity, SessionKind.COOKIE)
