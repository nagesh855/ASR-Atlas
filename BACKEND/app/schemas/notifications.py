from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    notification_type: str
    title: str
    message: str
    read_at: datetime | None
    payload: dict | None
    created_at: datetime


class NotificationReadRequest(BaseModel):
    notification_ids: list[UUID]


class NotificationReadResponse(BaseModel):
    read_count: int
