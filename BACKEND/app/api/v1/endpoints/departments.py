from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import Department
from app.schemas.sidebar import DepartmentCreate, DepartmentResponse, DepartmentUpdate
from app.security.authorization import AuthenticatedUser, require_permission

router = APIRouter()


@router.get("", response_model=list[DepartmentResponse])
def list_departments(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("departments.read"))],
) -> list[DepartmentResponse]:
    items = db.scalars(
        select(Department).where(Department.deleted_at.is_(None)).order_by(Department.code)
    )
    return [DepartmentResponse.model_validate(item, from_attributes=True) for item in items]


@router.post("", response_model=DepartmentResponse)
def create_department(
    data: DepartmentCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("departments.update"))],
) -> DepartmentResponse:
    item = Department(**data.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Department code exists") from exc
    db.refresh(item)
    return DepartmentResponse.model_validate(item, from_attributes=True)


@router.get("/{department_id}", response_model=DepartmentResponse)
def get_department(
    department_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("departments.read"))],
) -> DepartmentResponse:
    item = db.get(Department, department_id)
    if item is None or item.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Department not found")
    return DepartmentResponse.model_validate(item, from_attributes=True)


@router.delete("/{department_id}", status_code=204)
def delete_department(
    department_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("departments.update"))],
) -> None:
    item = db.get(Department, department_id)
    if item is None or item.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Department not found")
    from datetime import UTC, datetime
    item.deleted_at = datetime.now(UTC)
    db.commit()


@router.put("/{department_id}", response_model=DepartmentResponse)
def update_department(
    department_id: UUID,
    data: DepartmentUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("departments.update"))],
) -> DepartmentResponse:
    item = db.get(Department, department_id)
    if item is None or item.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Department not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return DepartmentResponse.model_validate(item, from_attributes=True)
