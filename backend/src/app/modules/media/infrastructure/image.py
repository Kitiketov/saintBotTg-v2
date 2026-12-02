import asyncio
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from app.modules.media.application.ports.storage import ImageProcessor
from app.modules.media.domain.entities.media import ImageContent
from app.modules.media.domain.errors import ImageTooLarge, InvalidImage

MAX_PIXELS = 20_000_000
MAX_SIDE = 2048


class PillowImageProcessor(ImageProcessor):
    def __init__(self, max_bytes: int) -> None:
        self.max_bytes = max_bytes
        self.slots = asyncio.Semaphore(2)

    async def process(self, data: bytes) -> ImageContent:
        if len(data) > self.max_bytes:
            raise ImageTooLarge
        # Keep the slot occupied until decoding finishes, even if the request is cancelled.
        await self.slots.acquire()
        task = asyncio.create_task(asyncio.to_thread(self._decode, data))

        def release(completed: asyncio.Task[ImageContent]) -> None:
            self.slots.release()
            if not completed.cancelled():
                completed.exception()

        task.add_done_callback(release)
        return await asyncio.shield(task)

    def _decode(self, data: bytes) -> ImageContent:
        try:
            with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise ImageTooLarge
                if getattr(image, "n_frames", 1) != 1:
                    raise InvalidImage
                upright = ImageOps.exif_transpose(image)
                upright.thumbnail((MAX_SIDE, MAX_SIDE))
                rgba = upright.convert("RGBA")
                clean = Image.new("RGB", rgba.size, "white")
                clean.paste(rgba, mask=rgba.getchannel("A"))
                output = BytesIO()
                clean.save(output, "JPEG", quality=85)
        except Image.DecompressionBombError:
            raise ImageTooLarge from None
        except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
            raise InvalidImage from None
        encoded = output.getvalue()
        if len(encoded) > self.max_bytes:
            raise ImageTooLarge
        return ImageContent(encoded)
