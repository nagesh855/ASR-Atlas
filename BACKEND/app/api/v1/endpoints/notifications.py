from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.notifications import (
    NotificationReadRequest,
    NotificationReadResponse,
    NotificationResponse,
)
from app.security.authorization import AuthenticatedUser, get_current_user
from app.services.notifications import NotificationService

router = APIRouter()


@router.get("", response_model=list[NotificationResponse])
def list_notifications(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(get_current_user)],
    unread_only: bool = Query(default=False),
) -> list[NotificationResponse]:
    items = NotificationService(db).list(current.user.id, unread_only)
    return [
        NotificationResponse.model_validate(item, from_attributes=True)
        for item in items
    ]


@router.post("/read", response_model=NotificationReadResponse)
def read_notifications(
    data: NotificationReadRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> NotificationReadResponse:
    count = NotificationService(db).read(current.user.id, data.notification_ids)
    return NotificationReadResponse(read_count=count)
