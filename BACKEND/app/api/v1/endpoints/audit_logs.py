from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import AuditLog, Inspection, User, Work
from app.schemas.sidebar import AuditLogResponse
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.jurisdiction import user_has_jurisdiction_access
from app.security.work_scope import work_in_scope

router = APIRouter()


@router.get("", response_model=list[AuditLogResponse])
def list_audit_logs(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("audit.read"))],
    action: str | None = None,
    entity_type: str | None = None,
    actor_user_id: UUID | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[AuditLogResponse]:
    statement = select(AuditLog)
    if action:
        statement = statement.where(AuditLog.action == action)
    if entity_type:
        statement = statement.where(AuditLog.entity_type == entity_type)
    if actor_user_id:
        statement = statement.where(AuditLog.actor_user_id == actor_user_id)
    items = list(db.scalars(statement.order_by(AuditLog.created_at.desc())))
    if current.role_code == "super_admin":
        result = items
    else:
        result = []
        for item in items:
            allowed = False
            if item.actor_user_id:
                actor = db.get(User, item.actor_user_id)
                allowed = bool(actor and user_has_jurisdiction_access(db, current.user, actor))
            if item.entity_type == "work" and item.entity_id:
                work = db.get(Work, item.entity_id)
                allowed = bool(work and work_in_scope(db, current.user, work))
            if item.entity_type == "inspection" and item.entity_id:
                inspection = db.get(Inspection, item.entity_id)
                allowed = bool(
                    inspection
                    and work_in_scope(db, current.user, inspection.work)
                )
            if item.entity_type == "user" and item.entity_id:
                target = db.get(User, item.entity_id)
                allowed = bool(
                    target
                    and user_has_jurisdiction_access(db, current.user, target)
                )
            if allowed:
                result.append(item)
    return [
        AuditLogResponse.model_validate(item, from_attributes=True)
        for item in result[skip : skip + limit]
    ]
