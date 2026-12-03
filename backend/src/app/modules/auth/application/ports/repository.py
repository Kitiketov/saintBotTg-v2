from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from app.modules.auth.domain.entities.session import AuthenticatedSession, SessionKind
from app.modules.auth.domain.entities.telegram_identity import TelegramIdentity
from app.modules.users.domain.entities.user import User


class AuthRepository(ABC):
    @abstractmethod
    async def resolve_user(self, identity: TelegramIdentity, now: datetime) -> User:
        """Find or create the account for a verified identity."""

    @abstractmethod
    async def add_session(
        self, user_id: UUID, kind: SessionKind, token_hash: str, expires_at: datetime
    ) -> None:
        """Store the digest and expiry of the new session."""

    @abstractmethod
    async def find_session(
        self,
        token_hash: str,
        kind: SessionKind,
        now: datetime,
        *,
        telegram_subject: str | None = None,
    ) -> AuthenticatedSession | None:
        """Find an active session of the expected kind."""

    @abstractmethod
    async def revoke_session(self, session_id: UUID, now: datetime) -> None:
        """Revoke an authenticated session."""

    @abstractmethod
    async def remove_inactive_sessions(self, now: datetime, limit: int) -> int:
        """Remove at most limit expired or revoked sessions."""
