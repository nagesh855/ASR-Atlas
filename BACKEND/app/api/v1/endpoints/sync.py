from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import SyncRecord
from app.schemas.inspections import SyncStatusResponse
from app.security.authorization import AuthenticatedUser, require_permission

router = APIRouter()


@router.get("/status", response_model=list[SyncStatusResponse])
def sync_status(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("sync.read"))],
    request_uuid: UUID | None = Query(default=None),
) -> list[SyncStatusResponse]:
    statement = select(SyncRecord).where(SyncRecord.user_id == current.user.id)
    if request_uuid:
        statement = statement.where(SyncRecord.request_uuid == request_uuid)
    items = db.scalars(statement.order_by(SyncRecord.created_at.desc()))
    return [SyncStatusResponse.model_validate(item, from_attributes=True) for item in items]
