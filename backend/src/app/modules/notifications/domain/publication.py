from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

type PublicationKind = Literal["invite", "broadcast"]


@dataclass(frozen=True, slots=True)
class Publication:
    id: UUID
    revision: int
    kind: PublicationKind
    room_id: UUID | None
    content: dict[str, Any] = field(repr=False)
    confirmed_at: datetime | None = None
    total: int = 0


class PublicationNotFound(Exception):
    pass


class PublicationConflict(Exception):
    pass
