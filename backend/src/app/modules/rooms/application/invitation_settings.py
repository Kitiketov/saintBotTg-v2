from dataclasses import dataclass

from app.modules.rooms.domain.errors import InvitationUnavailable


@dataclass(frozen=True, slots=True)
class InvitationSettings:
    sharing_enabled: bool

    def require_sharing(self) -> None:
        if not self.sharing_enabled:
            raise InvitationUnavailable
