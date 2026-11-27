from pathlib import Path
import warnings

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".log", ".json"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
IMAGE_MIMES = {"PNG": "image/png", "JPEG": "image/jpeg", "GIF": "image/gif", "WEBP": "image/webp"}
TEXT_LIMIT = 64 * 1024
IMAGE_LIMIT = 10 * 1024 * 1024


def preview_kind(file):
    extension = Path(file.original_name).suffix.lower()
    if extension in TEXT_EXTENSIONS:
        return "text"
    if extension in IMAGE_EXTENSIONS:
        return "image"
    return "unsupported"


def image_mime(file):
    if preview_kind(file) != "image" or file.size_bytes > IMAGE_LIMIT:
        raise ValidationError("Image previews support PNG, JPEG, GIF and WebP files up to 10 MiB.")
    with file.blob.open("rb") as stream:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(stream, formats=list(IMAGE_MIMES)) as image:
                    if image.width * image.height > 25_000_000:
                        raise ValidationError("This image is too large to preview. Download it to view it locally.")
                    mime = IMAGE_MIMES[image.format]
                    image.verify()
                    return mime
        except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise ValidationError("This file does not contain a valid supported image. You can download the original.") from None


def text_preview(file):
    with file.blob.open("rb") as stream:
        data = stream.read(TEXT_LIMIT + 1)
    return data[:TEXT_LIMIT].decode("utf-8-sig", errors="replace"), len(data) > TEXT_LIMIT
