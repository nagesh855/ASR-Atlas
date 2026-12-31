from base64 import b64decode
from binascii import Error as BinasciiError
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import UUID

from PIL import Image, UnidentifiedImageError
from pydantic import ValidationError

from app.schemas.inspections import InspectionSubmit


MAX_IMAGE_BYTES = 20 * 1024 * 1024
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}


def validate_gps(latitude: float, longitude: float, accuracy: float | None) -> None:
    if not -90 <= latitude <= 90:
        raise ValueError("Latitude outside WGS84 bounds")
    if not -180 <= longitude <= 180:
        raise ValueError("Longitude outside WGS84 bounds")
    if accuracy is not None and not 0 <= accuracy <= 10000:
        raise ValueError("GPS accuracy outside supported range")


def decode_and_validate_image(
    content: bytes,
    *,
    mime_type: str,
    filename: str,
    expected_checksum: str | None,
) -> tuple[str, int, int, int, str]:
    if mime_type not in ALLOWED_MIME_TYPES:
        raise ValueError("Only JPEG and PNG images are accepted")
    if len(content) == 0:
        raise ValueError("Empty image")
    if len(content) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds 20 MB")
    suffix = Path(filename).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("Invalid image filename extension")
    checksum = sha256(content).hexdigest()
    if expected_checksum and expected_checksum.lower() != checksum:
        raise ValueError("Image checksum mismatch")
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
        with Image.open(BytesIO(content)) as image:
            image_format = image.format
            width, height = image.size
            if image_format not in {"JPEG", "PNG"}:
                raise ValueError("Unsupported image format")
            if width < 1 or height < 1:
                raise ValueError("Invalid image dimensions")
    except UnidentifiedImageError as exc:
        raise ValueError("Invalid image data") from exc
    except OSError as exc:
        raise ValueError("Invalid image data") from exc
    return checksum, len(content), width, height, image_format.lower()


def decode_base64_image(
    value: str,
    *,
    mime_type: str,
    filename: str,
    expected_checksum: str | None,
) -> tuple[bytes, str, int, int, int, str]:
    try:
        content = b64decode(value, validate=True)
    except (BinasciiError, ValueError) as exc:
        raise ValueError("Invalid base64 image") from exc
    checksum, size, width, height, image_format = decode_and_validate_image(
        content,
        mime_type=mime_type,
        filename=filename,
        expected_checksum=expected_checksum,
    )
    return content, checksum, size, width, height, image_format


def parse_submit_metadata(value: str) -> InspectionSubmit:
    try:
        return InspectionSubmit.model_validate_json(value)
    except ValidationError as exc:
        raise ValueError("Invalid inspection metadata") from exc


def payload_hash(data: dict) -> str:
    import json
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), default=str)
    return sha256(canonical.encode("utf-8")).hexdigest()
