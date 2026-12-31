from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from jose import JWTError, jwt

from app.config import get_settings


def create_voice_session_token(
    user_id: UUID,
    *,
    role_code: str,
    language: str,
) -> tuple[str, UUID, datetime]:
    settings = get_settings()
    session_id = uuid4()
    expires = datetime.now(UTC) + timedelta(minutes=settings.voice_session_minutes)
    payload = {
        "sub": str(user_id),
        "session_id": str(session_id),
        "role": role_code,
        "language": language,
        "type": "voice_session",
        "exp": expires,
        "iat": datetime.now(UTC),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, session_id, expires


def decode_voice_session_token(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError("Invalid voice session") from exc
    if payload.get("type") != "voice_session":
        raise ValueError("Invalid voice session type")
    return payload
