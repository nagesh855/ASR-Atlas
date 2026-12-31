from hashlib import sha256
from io import BytesIO

import numpy as np
from PIL import Image


def _pil_image(content: bytes) -> Image.Image:
    with Image.open(BytesIO(content)) as image:
        return image.convert("RGB")


def image_quality(content: bytes) -> dict:
    image = _pil_image(content)
    array = np.asarray(image)
    gray = np.dot(array[..., :3], [0.299, 0.587, 0.114])
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))
    try:
        import cv2
        blur_variance = float(cv2.Laplacian(gray.astype(np.uint8), cv2.CV_64F).var())
    except ImportError:
        laplacian = np.abs(np.diff(gray, n=2, axis=0)).mean()
        blur_variance = float(laplacian)
    blur_ok = blur_variance >= 80
    brightness_ok = 35 <= brightness <= 220
    contrast_ok = contrast >= 15
    quality_score = max(
        0,
        min(
            100,
            round(
                100
                * (
                    0.45 * min(blur_variance / 300, 1)
                    + 0.30 * min(contrast / 60, 1)
                    + 0.25 * (1 - abs(brightness - 127) / 127)
                ),
                2,
            ),
        ),
    )
    return {
        "sha256": sha256(content).hexdigest(),
        "width": image.width,
        "height": image.height,
        "blur_variance": round(blur_variance, 2),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "blur_ok": blur_ok,
        "brightness_ok": brightness_ok,
        "contrast_ok": contrast_ok,
        "suitable": blur_ok and brightness_ok and contrast_ok,
        "quality_score": quality_score,
    }


def perceptual_hash(content: bytes) -> str:
    try:
        import imagehash
        image = _pil_image(content).convert("L").resize((32, 32))
        return str(imagehash.phash(image))
    except ImportError:
        image = _pil_image(content).convert("L").resize((8, 8))
        array = np.asarray(image)
        mean = float(array.mean())
        bits = "".join("1" if value >= mean else "0" for value in array.ravel())
        return f"{int(bits, 2):016x}"


def hash_distance(left: str, right: str) -> int:
    try:
        return (int(left, 16) ^ int(right, 16)).bit_count()
    except ValueError:
        return max(len(left), len(right))
