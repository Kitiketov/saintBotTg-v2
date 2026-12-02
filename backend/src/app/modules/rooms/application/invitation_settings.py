from dataclasses import dataclass
from datetime import datetime, timedelta

from app.modules.rooms.domain.errors import InvitationUnavailable


@dataclass(frozen=True, slots=True)
class InvitationSettings:
    sharing_enabled: bool
    ttl_seconds: int | None

    def expiry(self, now: datetime) -> datetime | None:
        return now + timedelta(seconds=self.ttl_seconds) if self.ttl_seconds else None

    def require_sharing(self) -> None:
        if not self.sharing_enabled:
            raise InvitationUnavailable
