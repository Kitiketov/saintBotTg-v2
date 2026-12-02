from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID


class MediaStatus(StrEnum):
    UPLOADING = "uploading"
    READY = "ready"
    PENDING_DELETE = "pending_delete"


@dataclass(frozen=True, slots=True)
class Media:
    id: UUID
    mime_type: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class StoredMedia:
    media: Media
    key: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class ImageContent:
    data: bytes = field(repr=False)
    mime_type: str = "image/jpeg"
