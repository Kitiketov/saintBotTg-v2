from io import BytesIO

import pytest
from PIL import Image

from app.modules.media.domain.errors import ImageTooLarge, InvalidImage
from app.modules.media.infrastructure.image import PillowImageProcessor


@pytest.mark.asyncio
async def test_image_removes_metadata_and_applies_exif_orientation() -> None:
    source = BytesIO()
    with Image.new("RGB", (40, 20), "red") as image:
        exif = image.getexif()
        exif[274] = 6
        exif[315] = "private metadata"
        image.save(source, "JPEG", exif=exif)

    sanitized = await PillowImageProcessor(4096).process(source.getvalue())

    with Image.open(BytesIO(sanitized.data)) as result:
        assert result.size == (20, 40)
        assert result.format == "JPEG"
        assert not result.getexif()
    assert b"private metadata" not in sanitized.data


@pytest.mark.asyncio
async def test_image_rejects_nonimages_and_oversize_payloads() -> None:
    processor = PillowImageProcessor(1024)
    with pytest.raises(InvalidImage):
        await processor.process(b"<svg xmlns='http://www.w3.org/2000/svg'/>")
    with pytest.raises(ImageTooLarge):
        await processor.process(b"x" * 1025)
