from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from pydantic import AnyUrl

from app.core.config import Settings
from app.di import inject

MediaURL = Callable[[UUID], AnyUrl]


async def media_url_for(
    request: Request, settings: Annotated[Settings, Depends(inject(Settings))]
) -> MediaURL:
    def build_url(media_id: UUID) -> AnyUrl:
        url = request.url_for("get_media_content", media_id=str(media_id))
        if settings.web_origin:
            return AnyUrl(f"{settings.web_origin}{url.path}")
        return AnyUrl(str(url))

    return build_url


MediaLinks = Annotated[MediaURL, Depends(media_url_for)]
