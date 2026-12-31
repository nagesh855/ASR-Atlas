from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import PasswordResetToken, RefreshToken, User
from app.repositories.security import PasswordResetRepository, RefreshTokenRepository
from app.repositories.users import UserRepository
from app.schemas.auth import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetResponse,
    RefreshRequest,
    TokenResponse,
)
from app.security.audit import record_audit
from app.security.passwords import hash_password, verify_password
from app.security.rate_limit import login_rate_limiter
from app.security.tokens import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
)
from app.services.password_reset_delivery import deliver_reset_email


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.refresh = RefreshTokenRepository(db)
        self.reset = PasswordResetRepository(db)

    def _audit(
        self,
        action: str,
        *,
        user_id: UUID | None,
        ip_address: str | None,
        reason: str | None = None,
        identifier: str | None = None,
    ) -> None:
        values = {"reason": reason} if reason else {}
        if identifier:
            values["identifier_hash"] = sha256(identifier.encode()).hexdigest()
        record_audit(
            self.db,
            action=action,
            entity_type="user",
            entity_id=user_id,
            actor_user_id=user_id,
            ip_address=ip_address,
            new_values=values,
        )

    def _issue_tokens(self, user: User) -> TokenResponse:
        access, expires_in = create_access_token(user.id, user.role.code)
        raw_refresh, jti, expires = create_refresh_token(user.id)
        self.refresh.create(
            RefreshToken(
                jti=jti,
                user_id=user.id,
                token_hash=hash_token(raw_refresh),
                expires_at=expires,
            )
        )
        return TokenResponse(
            access_token=access,
            refresh_token=raw_refresh,
            expires_in=expires_in,
        )

    def login(self, data: LoginRequest, ip_address: str | None) -> TokenResponse:
        settings = get_settings()
        identifier = data.identifier.strip()
        if not login_rate_limiter.check(ip_address or "unknown", identifier):
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Try later")
        user = self.users.get_by_identifier(identifier)
        if user is None:
            self._audit("login_failed", user_id=None, ip_address=ip_address, reason="unknown_user", identifier=identifier)
            self.db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        if not user.is_active or user.deleted_at is not None:
            self._audit("login_disabled", user_id=user.id, ip_address=ip_address, reason="disabled")
            self.db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        now = datetime.now(UTC)
        if user.locked_until and user.locked_until > now:
            self._audit("login_locked", user_id=user.id, ip_address=ip_address, reason="locked")
            self.db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        if not user.password_hash or not verify_password(data.password, user.password_hash):
            user.failed_login_count += 1
            if user.failed_login_count >= settings.failed_login_limit:
                user.locked_until = now + timedelta(minutes=settings.account_lock_minutes)
            self._audit("login_failed", user_id=user.id, ip_address=ip_address, reason="bad_password")
            self.db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user.failed_login_count = 0
        user.locked_until = None
        user.last_login_at = now
        tokens = self._issue_tokens(user)
        self._audit("login_success", user_id=user.id, ip_address=ip_address)
        self.db.commit()
        return tokens

    def refresh(self, data: RefreshRequest, ip_address: str | None) -> TokenResponse:
        try:
            payload = decode_token(data.refresh_token, "refresh")
            jti = UUID(payload["jti"])
            user_id = UUID(payload["sub"])
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc
        stored = self.refresh.get_by_jti(jti)
        if (
            stored is None
            or stored.user_id != user_id
            or stored.token_hash != hash_token(data.refresh_token)
            or stored.revoked_at is not None
            or stored.expires_at <= datetime.now(UTC)
        ):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Revoked refresh token")
        user = self.users.get_by_id(user_id)
        if user is None or user.deleted_at is not None or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive user")
        old_jti = stored.jti
        stored.revoked_at = datetime.now(UTC)
        tokens = self._issue_tokens(user)
        stored.replaced_by_jti = UUID(decode_token(tokens.refresh_token, "refresh")["jti"])
        self._audit("refresh_rotated", user_id=user.id, ip_address=ip_address)
        self.db.commit()
        return tokens

    def logout(self, refresh_token: str, ip_address: str | None) -> None:
        try:
            payload = decode_token(refresh_token, "refresh")
            jti = UUID(payload["jti"])
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc
        stored = self.refresh.get_by_jti(jti)
        if (
            stored is None
            or stored.token_hash != hash_token(refresh_token)
            or stored.revoked_at is not None
        ):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Revoked refresh token")
        stored.revoked_at = datetime.now(UTC)
        self._audit("logout", user_id=stored.user_id, ip_address=ip_address)
        self.db.commit()

    def request_password_reset(
        self, data: PasswordResetRequest, ip_address: str | None
    ) -> PasswordResetResponse:
        user = self.users.get_by_identifier(data.identifier)
        raw_token = token_urlsafe(32)
        if user is not None:
            settings = get_settings()
            expires = datetime.now(UTC) + timedelta(minutes=settings.password_reset_minutes)
            self.reset.create(
                PasswordResetToken(
                    user_id=user.id,
                    token_hash=hash_token(raw_token),
                    expires_at=expires,
                )
            )
            self._audit(
                "password_reset_requested",
                user_id=user.id,
                ip_address=ip_address,
                identifier=data.identifier,
            )
            self.db.commit()
        response = PasswordResetResponse(message="If the account exists, reset instructions were sent.")
        if user is not None and get_settings().password_reset_return_token:
            response.reset_token = raw_token
        elif user is not None:
            try:
                deliver_reset_email(user.email, raw_token)
            except RuntimeError:
                self._audit(
                    "password_reset_delivery_failed",
                    user_id=user.id,
                    ip_address=ip_address,
                    identifier=data.identifier,
                )
                self.db.commit()
        return response

    def confirm_password_reset(
        self, data: PasswordResetConfirm, ip_address: str | None
    ) -> None:
        token = self.reset.get_by_hash(hash_token(data.token))
        now = datetime.now(UTC)
        if token is None or token.used_at is not None or token.expires_at <= now:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token")
        user = self.users.get_by_id(token.user_id)
        if user is None or user.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token")
        user.password_hash = hash_password(data.new_password)
        user.password_changed_at = now
        user.failed_login_count = 0
        user.locked_until = None
        token.used_at = now
        self.refresh.revoke_all(user.id, now)
        self._audit("password_reset_completed", user_id=user.id, ip_address=ip_address)
        self.db.commit()
