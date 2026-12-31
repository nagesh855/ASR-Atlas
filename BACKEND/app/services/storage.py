from pathlib import Path
from datetime import UTC, datetime
from hashlib import sha256
import hmac
from uuid import uuid4

from app.config import get_settings


class StorageError(RuntimeError):
    pass


class LocalStorage:
    def __init__(self, directory: str) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def put(self, content: bytes, *, suffix: str) -> str:
        key = f"{uuid4().hex}.{suffix}"
        (self.directory / key).write_bytes(content)
        return f"local://{key}"

    def get(self, storage_uri: str) -> bytes:
        if not storage_uri.startswith("local://"):
            raise StorageError("Invalid local storage URI")
        path = self.directory / storage_uri.removeprefix("local://")
        if not path.exists():
            raise StorageError("Stored image not found")
        return path.read_bytes()

    def signed_url(self, storage_uri: str, seconds: int) -> str:
        if not storage_uri.startswith("local://"):
            raise StorageError("Invalid local storage URI")
        key = storage_uri.removeprefix("local://")
        expires = int(datetime.now(UTC).timestamp()) + seconds
        signature = hmac.new(
            get_settings().jwt_secret_key.encode(),
            f"{key}:{expires}".encode(),
            sha256,
        ).hexdigest()
        return f"/api/v1/ai/image/{key}?expires={expires}&signature={signature}"


class S3Storage:
    def __init__(self) -> None:
        settings = get_settings()
        try:
            import boto3
            from botocore.config import Config
        except ImportError as exc:
            raise StorageError("boto3 is required for S3 storage") from exc
        if not settings.s3_bucket:
            raise StorageError("S3_BUCKET is required")
        kwargs = {
            "region_name": settings.s3_region,
            "endpoint_url": settings.s3_endpoint_url,
            "config": Config(
                s3={"addressing_style": settings.s3_addressing_style},
                signature_version="s3v4",
            ),
        }
        if settings.s3_access_key and settings.s3_secret_key:
            kwargs["aws_access_key_id"] = settings.s3_access_key
            kwargs["aws_secret_access_key"] = settings.s3_secret_key
        self.client = boto3.client("s3", **kwargs)
        self.bucket = settings.s3_bucket

    def put(self, content: bytes, *, suffix: str) -> str:
        key = f"inspections/{uuid4().hex}.{suffix}"
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ACL="private",
            ServerSideEncryption="AES256",
            ContentType=f"image/{suffix}",
        )
        return f"s3://{self.bucket}/{key}"

    def get(self, storage_uri: str) -> bytes:
        key = storage_uri.removeprefix(f"s3://{self.bucket}/")
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()

    def signed_url(self, storage_uri: str, seconds: int) -> str:
        key = storage_uri.removeprefix(f"s3://{self.bucket}/")
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=seconds,
        )


def get_storage():
    settings = get_settings()
    if settings.storage_backend == "s3":
        return S3Storage()
    if settings.storage_backend == "local":
        if settings.environment == "production":
            raise StorageError("Local storage is not allowed in production")
        return LocalStorage(settings.inspection_storage_dir)
    raise StorageError("Unsupported storage backend")


def validate_local_signed_url(key: str, expires: int, signature: str) -> bool:
    if expires < int(datetime.now(UTC).timestamp()):
        return False
    expected = hmac.new(
        get_settings().jwt_secret_key.encode(),
        f"{key}:{expires}".encode(),
        sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
