from datetime import UTC, datetime, timedelta

from jose import jwt

from app.config import get_settings
from app.security.passwords import hash_password, verify_password
from app.security.tokens import create_access_token, create_refresh_token, decode_token


def test_password_hash_and_verify() -> None:
    password_hash = hash_password("A-secure-password-123")
    assert password_hash != "A-secure-password-123"
    assert verify_password("A-secure-password-123", password_hash)
    assert not verify_password("wrong-password-123", password_hash)


def test_access_and_refresh_tokens() -> None:
    access, expires_in = create_access_token("00000000-0000-0000-0000-000000000001", "super_admin")
    payload = decode_token(access, "access")
    assert payload["type"] == "access"
    assert payload["role"] == "super_admin"
    assert expires_in > 0
    refresh, jti, expires = create_refresh_token("00000000-0000-0000-0000-000000000001")
    payload = decode_token(refresh, "refresh")
    assert payload["jti"] == str(jti)
    assert expires > datetime.now(UTC)


def test_expired_access_token() -> None:
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000001",
            "type": "access",
            "jti": "00000000-0000-0000-0000-000000000002",
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    try:
        decode_token(expired, "access")
        assert False, "expired token should fail"
    except ValueError:
        pass
