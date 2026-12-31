from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Notification
from app.services.event_bus import publish_event


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self, user_id: UUID, unread_only: bool) -> list[Notification]:
        statement = select(Notification).where(
            Notification.user_id == user_id,
            Notification.deleted_at.is_(None),
        )
        if unread_only:
            statement = statement.where(Notification.read_at.is_(None))
        return list(
            self.db.scalars(statement.order_by(Notification.created_at.desc()))
        )

    def read(self, user_id: UUID, notification_ids: list[UUID]) -> int:
        items = list(
            self.db.scalars(
                select(Notification).where(
                    Notification.user_id == user_id,
                    Notification.id.in_(notification_ids),
                    Notification.read_at.is_(None),
                )
            )
        )
        now = datetime.now(UTC)
        for item in items:
            item.read_at = now
        self.db.commit()
        publish_event({
            "type": "notification",
            "user_id": str(user_id),
            "notification_ids": [str(value) for value in notification_ids],
            "read_count": len(items),
        })
        return len(items)
