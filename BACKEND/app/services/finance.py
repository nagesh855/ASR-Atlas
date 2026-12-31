from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    Agreement,
    Bill,
    CertifiedPayment,
    Contractor,
    Sanction,
    UncertifiedClaim,
    Work,
)
from app.schemas.finance import (
    AgreementCreate,
    BillCreate,
    BillUpdate,
    PaymentCreate,
    SanctionCreate,
    SanctionUpdate,
    AgreementUpdate,
    UncertifiedClaimUpdate,
    UncertifiedClaimCreate,
)
from app.security.work_scope import work_in_scope


class FinanceService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _work(self, work_id: UUID, current_user) -> Work:
        work = self.db.get(Work, work_id)
        if work is None or work.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Work not found")
        if not work_in_scope(self.db, current_user, work):
            raise HTTPException(status_code=403, detail="Work outside your jurisdiction")
        return work

    def create_sanction(self, data: SanctionCreate, current_user) -> Sanction:
        self._work(data.work_id, current_user)
        item = Sanction(**data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Sanction reference exists") from exc
        self.db.refresh(item)
        return item

    def list_sanctions(
        self, current_user, *, skip: int, limit: int, work_id: UUID | None
    ) -> tuple[list[Sanction], int]:
        statement = select(Sanction).where(Sanction.deleted_at.is_(None))
        if work_id:
            statement = statement.where(Sanction.work_id == work_id)
        items = list(self.db.scalars(statement.order_by(Sanction.sanction_date.desc())))
        items = [
            item
            for item in items
            if work_in_scope(self.db, current_user, self.db.get(Work, item.work_id))
        ]
        return items[skip : skip + limit], len(items)

    def update_sanction(
        self, sanction_id: UUID, data: SanctionUpdate, current_user
    ) -> Sanction:
        item = self.db.get(Sanction, sanction_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Sanction not found")
        self._work(item.work_id, current_user)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        self.db.commit()
        self.db.refresh(item)
        return item

    def delete_sanction(self, sanction_id: UUID, current_user) -> None:
        item = self.db.get(Sanction, sanction_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Sanction not found")
        self._work(item.work_id, current_user)
        item.deleted_at = datetime.now(UTC)
        self.db.commit()

    def create_agreement(self, data: AgreementCreate, current_user) -> Agreement:
        self._work(data.work_id, current_user)
        if self.db.get(Contractor, data.contractor_id) is None:
            raise HTTPException(status_code=422, detail="Invalid contractor")
        item = Agreement(**data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Agreement reference exists") from exc
        self.db.refresh(item)
        return item

    def list_agreements(
        self, current_user, *, skip: int, limit: int, work_id: UUID | None
    ) -> tuple[list[Agreement], int]:
        statement = select(Agreement).where(Agreement.deleted_at.is_(None))
        if work_id:
            statement = statement.where(Agreement.work_id == work_id)
        items = list(self.db.scalars(statement.order_by(Agreement.agreement_date.desc())))
        items = [
            item
            for item in items
            if work_in_scope(self.db, current_user, self.db.get(Work, item.work_id))
        ]
        return items[skip : skip + limit], len(items)

    def update_agreement(
        self, agreement_id: UUID, data: AgreementUpdate, current_user
    ) -> Agreement:
        item = self.db.get(Agreement, agreement_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Agreement not found")
        self._work(item.work_id, current_user)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        self.db.commit()
        self.db.refresh(item)
        return item

    def delete_agreement(self, agreement_id: UUID, current_user) -> None:
        item = self.db.get(Agreement, agreement_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Agreement not found")
        self._work(item.work_id, current_user)
        item.deleted_at = datetime.now(UTC)
        self.db.commit()

    def create_bill(self, data: BillCreate, current_user) -> Bill:
        self._work(data.work_id, current_user)
        item = Bill(**data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bill number exists") from exc
        self.db.refresh(item)
        return item

    def update_bill(
        self, bill_id: UUID, data: BillUpdate, current_user
    ) -> Bill:
        bill = self.db.get(Bill, bill_id)
        if bill is None or bill.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Bill not found")
        self._work(bill.work_id, current_user)
        values = data.model_dump(exclude_unset=True)
        if values.get("certified_bill_status") == "certified":
            if values.get("net_passed_amount") is None and bill.net_passed_amount is None:
                raise HTTPException(status_code=422, detail="Net passed amount required")
            if values.get("certified_at") is None and bill.certified_at is None:
                values["certified_at"] = datetime.now(UTC)
        for key, value in values.items():
            setattr(bill, key, value)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bill update conflict") from exc
        self.db.refresh(bill)
        return bill

    def delete_bill(self, bill_id: UUID, current_user) -> None:
        bill = self.db.get(Bill, bill_id)
        if bill is None or bill.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Bill not found")
        self._work(bill.work_id, current_user)
        bill.deleted_at = datetime.now(UTC)
        self.db.commit()

    def create_payment(self, data: PaymentCreate, current_user) -> CertifiedPayment:
        bill = self.db.scalars(
            select(Bill)
            .where(Bill.id == data.bill_id)
            .with_for_update()
        ).first()
        if bill is None or bill.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Bill not found")
        self._work(bill.work_id, current_user)
        if bill.certified_bill_status != "certified" or bill.net_passed_amount is None:
            raise HTTPException(status_code=422, detail="Bill is not certified with net passed amount")
        paid = self.db.scalar(
            select(func.coalesce(func.sum(CertifiedPayment.certified_amount), Decimal("0"))).where(
                CertifiedPayment.bill_id == bill.id,
                CertifiedPayment.deleted_at.is_(None),
            )
        )
        pending = bill.net_passed_amount - paid
        if data.certified_amount > pending:
            raise HTTPException(status_code=422, detail="Payment exceeds pending certified amount")
        item = CertifiedPayment(**data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Payment reference duplicate") from exc
        self.db.refresh(item)
        return item

    def create_claim(self, data: UncertifiedClaimCreate, current_user) -> UncertifiedClaim:
        self._work(data.work_id, current_user)
        item = UncertifiedClaim(**data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Claim reference exists") from exc
        self.db.refresh(item)
        return item

    def list_claims(
        self, current_user, *, skip: int, limit: int, work_id: UUID | None
    ) -> tuple[list[UncertifiedClaim], int]:
        statement = select(UncertifiedClaim).where(UncertifiedClaim.deleted_at.is_(None))
        if work_id:
            statement = statement.where(UncertifiedClaim.work_id == work_id)
        items = list(self.db.scalars(statement.order_by(UncertifiedClaim.claim_date.desc())))
        items = [
            item
            for item in items
            if work_in_scope(self.db, current_user, self.db.get(Work, item.work_id))
        ]
        return items[skip : skip + limit], len(items)

    def update_claim(
        self, claim_id: UUID, data: UncertifiedClaimUpdate, current_user
    ) -> UncertifiedClaim:
        item = self.db.get(UncertifiedClaim, claim_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Claim not found")
        self._work(item.work_id, current_user)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        self.db.commit()
        self.db.refresh(item)
        return item

    def delete_claim(self, claim_id: UUID, current_user) -> None:
        item = self.db.get(UncertifiedClaim, claim_id)
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Claim not found")
        self._work(item.work_id, current_user)
        item.deleted_at = datetime.now(UTC)
        self.db.commit()

    def list_bills(
        self, current_user, *, skip: int, limit: int, work_id: UUID | None
    ) -> tuple[list[Bill], int]:
        statement = select(Bill).where(Bill.deleted_at.is_(None))
        if work_id:
            statement = statement.where(Bill.work_id == work_id)
        items = list(self.db.scalars(statement.order_by(Bill.bill_date.desc())))
        items = [
            item
            for item in items
            if work_in_scope(
                self.db,
                current_user,
                self.db.get(Work, item.work_id),
            )
        ]
        return items[skip : skip + limit], len(items)

    def list_payments(
        self, current_user, *, skip: int, limit: int, bill_id: UUID | None
    ) -> tuple[list[CertifiedPayment], int]:
        statement = select(CertifiedPayment).where(CertifiedPayment.deleted_at.is_(None))
        if bill_id:
            statement = statement.where(CertifiedPayment.bill_id == bill_id)
        items = list(self.db.scalars(statement.order_by(CertifiedPayment.certified_date.desc())))
        result = []
        for item in items:
            bill = self.db.get(Bill, item.bill_id)
            work = self.db.get(Work, bill.work_id)
            if work_in_scope(self.db, current_user, work):
                result.append(item)
        return result[skip : skip + limit], len(result)

    def summary(self, work_id: UUID, current_user) -> dict:
        work = self._work(work_id, current_user)
        sanctions = self.db.scalars(
            select(Sanction).where(Sanction.work_id == work_id, Sanction.deleted_at.is_(None))
        )
        agreements = self.db.scalars(
            select(Agreement).where(Agreement.work_id == work_id, Agreement.deleted_at.is_(None))
        )
        bills = self.db.scalars(
            select(Bill).where(Bill.work_id == work_id, Bill.deleted_at.is_(None))
        )
        claims = self.db.scalars(
            select(UncertifiedClaim).where(
                UncertifiedClaim.work_id == work_id,
                UncertifiedClaim.deleted_at.is_(None),
            )
        )
        sanction_total = sum((item.sanction_amount for item in sanctions), Decimal("0"))
        agreement_total = sum((item.agreement_amount for item in agreements), Decimal("0"))
        bill_amount_total = Decimal("0")
        net_total = Decimal("0")
        certified_payment_total = Decimal("0")
        pending = Decimal("0")
        for bill in bills:
            bill_amount_total += bill.bill_amount
            if bill.net_passed_amount is not None:
                net_total += bill.net_passed_amount
                paid = self.db.scalar(
                    select(func.coalesce(func.sum(CertifiedPayment.certified_amount), Decimal("0"))).where(
                        CertifiedPayment.bill_id == bill.id,
                        CertifiedPayment.deleted_at.is_(None),
                    )
                )
                certified_payment_total += paid
                pending += max(bill.net_passed_amount - paid, Decimal("0"))
        claim_total = sum((item.claim_amount for item in claims), Decimal("0"))
        financial_progress = (
            certified_payment_total / work.sanction_amount * Decimal("100")
            if work.sanction_amount > 0
            else Decimal("0")
        )
        return {
            "work_id": work.id,
            "sanction_amount": work.sanction_amount,
            "sanction_record_total": sanction_total,
            "agreement_amount_total": agreement_total,
            "bill_amount_total": bill_amount_total,
            "net_passed_amount_total": net_total,
            "certified_payment_total": certified_payment_total,
            "pending_certified_payment": pending,
            "uncertified_claim_total": claim_total,
            "expenditure": certified_payment_total,
            "financial_progress_percent": financial_progress,
        }
