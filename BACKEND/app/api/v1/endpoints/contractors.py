from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.contractors import ContractorCreate, ContractorResponse, ContractorUpdate
from app.security.authorization import AuthenticatedUser, require_permission
from app.services.contractors import ContractorService

router = APIRouter()


@router.post("", response_model=ContractorResponse)
def create_contractor(
    data: ContractorCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("contractors.create"))],
) -> ContractorResponse:
    return ContractorResponse.model_validate(ContractorService(db).create(data), from_attributes=True)


@router.get("", response_model=list[ContractorResponse])
def list_contractors(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("contractors.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[ContractorResponse]:
    items, _ = ContractorService(db).list(skip, limit)
    return [ContractorResponse.model_validate(item, from_attributes=True) for item in items]


@router.get("/{contractor_id}", response_model=ContractorResponse)
def get_contractor(
    contractor_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("contractors.read"))],
) -> ContractorResponse:
    return ContractorResponse.model_validate(
        ContractorService(db).get(contractor_id), from_attributes=True
    )


@router.put("/{contractor_id}", response_model=ContractorResponse)
def update_contractor(
    contractor_id: UUID,
    data: ContractorUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("contractors.update"))],
) -> ContractorResponse:
    return ContractorResponse.model_validate(
        ContractorService(db).update(contractor_id, data), from_attributes=True
    )


@router.delete("/{contractor_id}", status_code=204)
def delete_contractor(
    contractor_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("contractors.update"))],
) -> None:
    ContractorService(db).delete(contractor_id)
