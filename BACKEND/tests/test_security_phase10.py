from datetime import UTC, datetime, timedelta

from jose import jwt

from app.config import get_settings
from app.security.passwords import hash_password, verify_password
from app.security.tokens import decode_token
from app.config import Settings


def test_password_hash_not_plaintext() -> None:
    hashed = hash_password("A-secure-password-123")
    assert hashed != "A-secure-password-123"
    assert verify_password("A-secure-password-123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_expired_jwt_rejected() -> None:
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000001",
            "type": "access",
            "exp": datetime.now(UTC) - timedelta(seconds=1),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    try:
        decode_token(token, "access")
        assert False
    except ValueError:
        pass


def test_cors_origins_are_environment_configured() -> None:
    settings = get_settings()
    assert isinstance(settings.allowed_origins, list)
    assert settings.allowed_origins


def test_sqlalchemy_parameterization() -> None:
    from sqlalchemy import select
    from app.db.models import User
    statement = select(User).where(User.username == "admin' OR 1=1 --")
    assert "admin' OR 1=1 --" not in str(statement.compile(compile_kwargs={"literal_binds": False}))


def test_production_jwt_secret_required() -> None:
    try:
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY="development-only-change-before-production",
        )
        assert False
    except ValueError:
        pass
