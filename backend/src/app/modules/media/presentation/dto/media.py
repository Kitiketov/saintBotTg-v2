from typing import Annotated, Self
from uuid import UUID

from pydantic import AnyUrl, BaseModel, Field

from app.modules.media.domain.entities.media import Media as MediaRecord
from app.modules.media.presentation.dependencies import MediaURL


class Media(BaseModel):
    id: UUID
    url: AnyUrl
    mime_type: str
    size_bytes: Annotated[int, Field(ge=0)]

    @classmethod
    def from_record(cls, media: MediaRecord, url_for: MediaURL) -> Self:
        return cls(
            id=media.id,
            url=url_for(media.id),
            mime_type=media.mime_type,
            size_bytes=media.size_bytes,
        )
