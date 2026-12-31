from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.auth import (
    AuthenticatedUserResponse,
    LoginRequest,
    LogoutRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetResponse,
    RefreshRequest,
    TokenResponse,
)
from app.security.authorization import AuthenticatedUser, get_current_user
from app.services.auth import AuthService

router = APIRouter()


def client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else None


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    return AuthService(db).login(data, client_ip(request))


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    data: RefreshRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    return AuthService(db).refresh(data, client_ip(request))


@router.post("/logout", status_code=204)
def logout(
    data: LogoutRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    AuthService(db).logout(data.refresh_token, client_ip(request))


@router.get("/me", response_model=AuthenticatedUserResponse)
def me(
    current: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> AuthenticatedUserResponse:
    user = current.user
    return AuthenticatedUserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        mobile_number=user.mobile_number,
        is_active=user.is_active,
        role_code=current.role_code,
        permissions=sorted(current.permissions),
        jurisdiction_assignments=[
            {
                "id": assignment.id,
                "scope_type": assignment.scope_type,
                "jurisdiction_id": assignment.jurisdiction_id,
                "mandal_id": assignment.mandal_id,
                "gram_panchayat_id": assignment.gram_panchayat_id,
                "habitation_id": assignment.habitation_id,
            }
            for assignment in user.jurisdiction_assignments
            if assignment.deleted_at is None
        ],
        last_login_at=user.last_login_at,
    )


@router.post("/password-reset/request", response_model=PasswordResetResponse)
def password_reset_request(
    data: PasswordResetRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> PasswordResetResponse:
    return AuthService(db).request_password_reset(data, client_ip(request))


@router.post("/password-reset/confirm", status_code=204)
def password_reset_confirm(
    data: PasswordResetConfirm,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    AuthService(db).confirm_password_reset(data, client_ip(request))
