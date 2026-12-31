from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import User
from app.security.jurisdiction import user_has_jurisdiction_access
from app.security.tokens import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthenticatedUser:
    user: User
    role_code: str
    permissions: set[str]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    try:
        payload = decode_token(credentials.credentials, "access")
        user_id = UUID(payload["sub"])
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive user")
    role_code = user.role.code
    permissions = {permission.code for permission in user.role.permissions}
    return AuthenticatedUser(user=user, role_code=role_code, permissions=permissions)


def require_permission(permission_code: str):
    def dependency(
        current: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        if current.role_code != "super_admin" and permission_code not in current.permissions:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return current

    return dependency


def require_role(role_code: str):
    def dependency(
        current: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        if current.role_code != role_code:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role denied")
        return current

    return dependency


def require_user_jurisdiction(
    target_user: User,
    current: AuthenticatedUser,
    db: Session,
) -> None:
    if not user_has_jurisdiction_access(db, current.user, target_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Target user is outside your jurisdiction",
        )
