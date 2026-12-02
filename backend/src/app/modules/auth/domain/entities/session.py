from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID

from app.modules.users.domain.entities.user import User


class SessionKind(StrEnum):
    COOKIE = "cookie"
    BEARER = "bearer"


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    id: UUID
    user: User
    kind: SessionKind


@dataclass(frozen=True, slots=True)
class IssuedSession:
    token: str = field(repr=False)
    expires_in: int
    user: User
