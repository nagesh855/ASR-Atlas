from datetime import UTC, datetime
from io import BytesIO
from unittest.mock import Mock

import numpy as np
from PIL import Image

from app.security.image_analysis import (
    hash_distance,
    image_quality,
    perceptual_hash,
)
from app.services.ai_comparison import (
    AIComparisonService,
    _haversine_meters,
    _local_category,
)
from app.services.storage import LocalStorage, validate_local_signed_url


def image_bytes(color: tuple[int, int, int], size: tuple[int, int] = (256, 256)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def test_quality_and_phash() -> None:
    content = image_bytes((127, 127, 127))
    quality = image_quality(content)
    assert quality["sha256"]
    assert quality["width"] == 256
    assert quality["height"] == 256
    assert perceptual_hash(content)
    assert hash_distance("0000", "0000") == 0


def test_local_categories() -> None:
    previous = image_bytes((100, 100, 100))
    current = image_bytes((100, 100, 100))
    quality = {
        "previous": {"brightness": 100, "contrast": 30},
        "current": {"brightness": 100, "contrast": 30},
    }
    assert _local_category(previous, current, quality)[0] == "no_visible_change"
    current = image_bytes((180, 100, 100))
    quality["current"] = {"brightness": 100, "contrast": 30, "suitable": True}
    assert _local_category(previous, current, quality)[0] == "visible_progress"
    current = image_bytes((20, 20, 20))
    quality["current"] = {"brightness": 20, "contrast": 30, "suitable": True}
    assert _local_category(previous, current, quality)[0] == "possible_damage"
    quality["current"] = {"brightness": 20, "contrast": 30, "suitable": False}
    assert _local_category(previous, current, quality)[0] == "cannot_compare"
    assert _local_category(previous, current, quality)[0] in {
        "visible_progress",
        "possible_damage",
        "no_visible_change",
        "cannot_compare",
    }


def test_local_signed_url_validation(tmp_path) -> None:
    storage = LocalStorage(str(tmp_path))
    uri = storage.put(b"image", suffix="png")
    url = storage.signed_url(uri, 300)
    assert "expires=" in url
    assert "signature=" in url
    expires = int(url.split("expires=")[1].split("&")[0])
    signature = url.split("signature=")[1]
    assert validate_local_signed_url(uri.removeprefix("local://"), expires, signature)
    assert not validate_local_signed_url(
        uri.removeprefix("local://"),
        1,
        signature,
    )


def test_s3_private_acl() -> None:
    from app.services.storage import S3Storage
    storage = S3Storage.__new__(S3Storage)
    storage.bucket = "private-bucket"
    storage.client = Mock()
    storage.client.put_object.return_value = {}
    uri = storage.put(b"image", suffix="jpeg")
    assert uri.startswith("s3://private-bucket/")
    kwargs = storage.client.put_object.call_args.kwargs
    assert kwargs["ACL"] == "private"
    assert kwargs["ServerSideEncryption"] == "AES256"


def test_missing_baseline_and_previous() -> None:
    db = Mock()
    db.scalars.return_value.first.return_value = None
    service = AIComparisonService.__new__(AIComparisonService)
    service.db = db
    current = Mock()
    current.work_id = "work"
    current.device_timestamp = datetime.now(UTC)
    assert service._baseline("work") is None
    assert service._previous_image(current) is None


def test_viewpoint_mismatch() -> None:
    distance = _haversine_meters((18.0, 82.0), (18.001, 82.0))
    assert distance > 50
