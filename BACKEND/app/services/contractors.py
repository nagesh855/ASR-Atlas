from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Contractor
from app.schemas.contractors import ContractorCreate, ContractorUpdate


class ContractorService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, data: ContractorCreate) -> Contractor:
        item = Contractor(**data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Contractor uniqueness conflict") from exc
        self.db.refresh(item)
        return item

    def list(self, skip: int, limit: int) -> tuple[list[Contractor], int]:
        statement = select(Contractor).where(Contractor.deleted_at.is_(None))
        items = list(self.db.scalars(statement.order_by(Contractor.code)))
        return items[skip : skip + limit], len(items)

    def get(self, item_id: UUID) -> Contractor:
        item = self.db.get(Contractor, item_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Contractor not found")
        return item

    def update(self, item_id: UUID, data: ContractorUpdate) -> Contractor:
        item = self.get(item_id)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Contractor uniqueness conflict") from exc
        self.db.refresh(item)
        return item

    def delete(self, item_id: UUID) -> None:
        item = self.get(item_id)
        item.deleted_at = datetime.now(UTC)
        self.db.commit()
