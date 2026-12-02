from abc import ABC, abstractmethod

from app.modules.media.domain.entities.media import ImageContent


class MediaStorage(ABC):
    @abstractmethod
    async def put(self, key: str, image: ImageContent) -> None: ...

    @abstractmethod
    async def get(self, key: str, size: int) -> bytes: ...

    @abstractmethod
    async def delete(self, key: str) -> None: ...


class ImageProcessor(ABC):
    @abstractmethod
    async def process(self, data: bytes) -> ImageContent: ...
