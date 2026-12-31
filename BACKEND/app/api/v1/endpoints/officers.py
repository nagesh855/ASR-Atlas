from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.officers import OfficerCreate, OfficerResponse, OfficerUpdate
from app.security.authorization import AuthenticatedUser, require_permission
from app.services.officers import OfficerService

router = APIRouter()


@router.post("", response_model=OfficerResponse)
def create_officer(
    data: OfficerCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("officers.create"))],
) -> OfficerResponse:
    return OfficerResponse.model_validate(OfficerService(db).create(data), from_attributes=True)


@router.get("", response_model=list[OfficerResponse])
def list_officers(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("officers.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[OfficerResponse]:
    items, _ = OfficerService(db).list(skip, limit)
    return [OfficerResponse.model_validate(item, from_attributes=True) for item in items]


@router.get("/{officer_id}", response_model=OfficerResponse)
def get_officer(
    officer_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("officers.read"))],
) -> OfficerResponse:
    return OfficerResponse.model_validate(
        OfficerService(db).get(officer_id), from_attributes=True
    )


@router.put("/{officer_id}", response_model=OfficerResponse)
def update_officer(
    officer_id: UUID,
    data: OfficerUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("officers.update"))],
) -> OfficerResponse:
    return OfficerResponse.model_validate(
        OfficerService(db).update(officer_id, data), from_attributes=True
    )


@router.delete("/{officer_id}", status_code=204)
def delete_officer(
    officer_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("officers.update"))],
) -> None:
    OfficerService(db).delete(officer_id)
