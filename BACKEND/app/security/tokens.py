from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID, uuid4

from jose import JWTError, jwt

from app.config import get_settings


def hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def create_access_token(user_id: UUID, role_code: str) -> tuple[str, int]:
    settings = get_settings()
    expires = datetime.now(UTC) + timedelta(minutes=settings.access_token_minutes)
    payload = {
        "sub": str(user_id),
        "role": role_code,
        "type": "access",
        "jti": str(uuid4()),
        "exp": expires,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm), int(
        settings.access_token_minutes * 60
    )


def create_refresh_token(user_id: UUID) -> tuple[str, UUID, datetime]:
    settings = get_settings()
    jti = uuid4()
    expires = datetime.now(UTC) + timedelta(days=settings.refresh_token_days)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": str(jti),
        "exp": expires,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm), jti, expires


def decode_token(token: str, expected_type: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError("invalid or expired token") from exc
    if payload.get("type") != expected_type:
        raise ValueError("invalid token type")
    return payload
