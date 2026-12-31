from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.finance import (
    AgreementCreate,
    AgreementResponse,
    BillCreate,
    BillResponse,
    BillUpdate,
    FinancialSummaryResponse,
    PaymentCreate,
    PaymentResponse,
    SanctionCreate,
    SanctionResponse,
    UncertifiedClaimCreate,
    UncertifiedClaimResponse,
    SanctionUpdate,
    AgreementUpdate,
    UncertifiedClaimUpdate,
)
from app.security.authorization import AuthenticatedUser, require_permission
from app.services.finance import FinanceService

router = APIRouter()


@router.post("/sanctions", response_model=SanctionResponse)
def create_sanction(
    data: SanctionCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> SanctionResponse:
    return SanctionResponse.model_validate(
        FinanceService(db).create_sanction(data, current.user), from_attributes=True
    )


@router.get("/sanctions", response_model=list[SanctionResponse])
def list_sanctions(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    work_id: UUID | None = None,
) -> list[SanctionResponse]:
    items, _ = FinanceService(db).list_sanctions(
        current.user, skip=skip, limit=limit, work_id=work_id
    )
    return [SanctionResponse.model_validate(item, from_attributes=True) for item in items]


@router.put("/sanctions/{sanction_id}", response_model=SanctionResponse)
def update_sanction(
    sanction_id: UUID,
    data: SanctionUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> SanctionResponse:
    return SanctionResponse.model_validate(
        FinanceService(db).update_sanction(sanction_id, data, current.user),
        from_attributes=True,
    )


@router.delete("/sanctions/{sanction_id}", status_code=204)
def delete_sanction(
    sanction_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> None:
    FinanceService(db).delete_sanction(sanction_id, current.user)


@router.post("/agreements", response_model=AgreementResponse)
def create_agreement(
    data: AgreementCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> AgreementResponse:
    return AgreementResponse.model_validate(
        FinanceService(db).create_agreement(data, current.user), from_attributes=True
    )


@router.get("/agreements", response_model=list[AgreementResponse])
def list_agreements(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    work_id: UUID | None = None,
) -> list[AgreementResponse]:
    items, _ = FinanceService(db).list_agreements(
        current.user, skip=skip, limit=limit, work_id=work_id
    )
    return [AgreementResponse.model_validate(item, from_attributes=True) for item in items]


@router.put("/agreements/{agreement_id}", response_model=AgreementResponse)
def update_agreement(
    agreement_id: UUID,
    data: AgreementUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> AgreementResponse:
    return AgreementResponse.model_validate(
        FinanceService(db).update_agreement(agreement_id, data, current.user),
        from_attributes=True,
    )


@router.delete("/agreements/{agreement_id}", status_code=204)
def delete_agreement(
    agreement_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> None:
    FinanceService(db).delete_agreement(agreement_id, current.user)


@router.post("/bills", response_model=BillResponse)
def create_bill(
    data: BillCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> BillResponse:
    return BillResponse.model_validate(
        FinanceService(db).create_bill(data, current.user), from_attributes=True
    )


@router.get("/bills", response_model=list[BillResponse])
def list_bills(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    work_id: UUID | None = None,
) -> list[BillResponse]:
    items, _ = FinanceService(db).list_bills(
        current.user, skip=skip, limit=limit, work_id=work_id
    )
    return [BillResponse.model_validate(item, from_attributes=True) for item in items]


@router.put("/bills/{bill_id}", response_model=BillResponse)
def update_bill(
    bill_id: UUID,
    data: BillUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> BillResponse:
    return BillResponse.model_validate(
        FinanceService(db).update_bill(bill_id, data, current.user), from_attributes=True
    )


@router.delete("/bills/{bill_id}", status_code=204)
def delete_bill(
    bill_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> None:
    FinanceService(db).delete_bill(bill_id, current.user)


@router.post("/payments", response_model=PaymentResponse)
def create_payment(
    data: PaymentCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> PaymentResponse:
    return PaymentResponse.model_validate(
        FinanceService(db).create_payment(data, current.user), from_attributes=True
    )


@router.get("/payments", response_model=list[PaymentResponse])
def list_payments(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    bill_id: UUID | None = None,
) -> list[PaymentResponse]:
    items, _ = FinanceService(db).list_payments(
        current.user, skip=skip, limit=limit, bill_id=bill_id
    )
    return [PaymentResponse.model_validate(item, from_attributes=True) for item in items]


@router.post("/claims", response_model=UncertifiedClaimResponse)
def create_claim(
    data: UncertifiedClaimCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> UncertifiedClaimResponse:
    return UncertifiedClaimResponse.model_validate(
        FinanceService(db).create_claim(data, current.user), from_attributes=True
    )


@router.get("/claims", response_model=list[UncertifiedClaimResponse])
def list_claims(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    work_id: UUID | None = None,
) -> list[UncertifiedClaimResponse]:
    items, _ = FinanceService(db).list_claims(
        current.user, skip=skip, limit=limit, work_id=work_id
    )
    return [
        UncertifiedClaimResponse.model_validate(item, from_attributes=True)
        for item in items
    ]


@router.put("/claims/{claim_id}", response_model=UncertifiedClaimResponse)
def update_claim(
    claim_id: UUID,
    data: UncertifiedClaimUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> UncertifiedClaimResponse:
    return UncertifiedClaimResponse.model_validate(
        FinanceService(db).update_claim(claim_id, data, current.user),
        from_attributes=True,
    )


@router.delete("/claims/{claim_id}", status_code=204)
def delete_claim(
    claim_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.update"))],
) -> None:
    FinanceService(db).delete_claim(claim_id, current.user)


@router.get("/summary/{work_id}", response_model=FinancialSummaryResponse)
def financial_summary(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("finance.read"))],
) -> FinancialSummaryResponse:
    return FinancialSummaryResponse.model_validate(
        FinanceService(db).summary(work_id, current.user), from_attributes=True
    )
