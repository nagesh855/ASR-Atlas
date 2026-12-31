from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Officer
from app.schemas.officers import OfficerCreate, OfficerUpdate


class OfficerService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, data: OfficerCreate) -> Officer:
        item = Officer(**data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Officer uniqueness conflict") from exc
        self.db.refresh(item)
        return item

    def list(self, skip: int, limit: int) -> tuple[list[Officer], int]:
        statement = select(Officer).where(Officer.deleted_at.is_(None))
        items = list(self.db.scalars(statement.order_by(Officer.employee_code)))
        return items[skip : skip + limit], len(items)

    def get(self, item_id: UUID) -> Officer:
        item = self.db.get(Officer, item_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Officer not found")
        return item

    def update(self, item_id: UUID, data: OfficerUpdate) -> Officer:
        item = self.get(item_id)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Officer uniqueness conflict") from exc
        self.db.refresh(item)
        return item

    def delete(self, item_id: UUID) -> None:
        item = self.get(item_id)
        item.deleted_at = datetime.now(UTC)
        self.db.commit()
