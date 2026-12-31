from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import Role
from app.schemas.roles import RoleResponse
from app.security.authorization import AuthenticatedUser, require_permission

router = APIRouter()


@router.get("", response_model=list[RoleResponse])
def list_roles(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("roles.read"))],
) -> list[RoleResponse]:
    roles = db.scalars(select(Role).where(Role.deleted_at.is_(None)).order_by(Role.code))
    return [RoleResponse.model_validate(role, from_attributes=True) for role in roles]
