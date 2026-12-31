from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import Permission
from app.schemas.roles import PermissionResponse
from app.security.authorization import AuthenticatedUser, require_permission

router = APIRouter()


@router.get("", response_model=list[PermissionResponse])
def list_permissions(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("permissions.read"))],
) -> list[PermissionResponse]:
    permissions = db.scalars(
        select(Permission).where(Permission.deleted_at.is_(None)).order_by(Permission.code)
    )
    return [
        PermissionResponse.model_validate(permission, from_attributes=True)
        for permission in permissions
    ]
