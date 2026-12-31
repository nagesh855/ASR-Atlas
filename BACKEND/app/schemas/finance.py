from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SanctionCreate(BaseModel):
    work_id: UUID
    sanction_number: str = Field(min_length=2, max_length=128)
    sanction_date: date
    sanction_amount: Decimal = Field(ge=0)
    source_reference: str | None = None


class AgreementCreate(BaseModel):
    work_id: UUID
    contractor_id: UUID
    agreement_number: str = Field(min_length=2, max_length=128)
    agreement_date: date
    agreement_amount: Decimal = Field(ge=0)


class BillCreate(BaseModel):
    work_id: UUID
    bill_number: str = Field(min_length=2, max_length=128)
    bill_date: date
    bill_amount: Decimal = Field(ge=0)
    status: str = "submitted"
    net_passed_amount: Decimal | None = Field(default=None, ge=0)
    certified_bill_status: str = Field(
        default="uncertified", pattern="^(uncertified|certified)$"
    )
    certified_at: datetime | None = None


class BillUpdate(BaseModel):
    bill_amount: Decimal | None = Field(default=None, ge=0)
    status: str | None = None
    net_passed_amount: Decimal | None = Field(default=None, ge=0)
    certified_bill_status: str | None = Field(
        default=None, pattern="^(uncertified|certified)$"
    )
    certified_at: datetime | None = None


class PaymentCreate(BaseModel):
    bill_id: UUID
    payment_reference: str = Field(min_length=2, max_length=128)
    certified_amount: Decimal = Field(gt=0)
    certified_date: date


class UncertifiedClaimCreate(BaseModel):
    work_id: UUID
    claim_reference: str = Field(min_length=2, max_length=128)
    claim_amount: Decimal = Field(ge=0)
    claim_date: date
    description: str | None = None
    status: str = "submitted"


class SanctionUpdate(BaseModel):
    sanction_date: date | None = None
    sanction_amount: Decimal | None = Field(default=None, ge=0)
    source_reference: str | None = None


class AgreementUpdate(BaseModel):
    agreement_date: date | None = None
    agreement_amount: Decimal | None = Field(default=None, ge=0)


class UncertifiedClaimUpdate(BaseModel):
    claim_amount: Decimal | None = Field(default=None, ge=0)
    claim_date: date | None = None
    description: str | None = None
    status: str | None = None


class SanctionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    sanction_number: str
    sanction_date: date
    sanction_amount: Decimal
    source_reference: str | None
    created_at: datetime


class AgreementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    contractor_id: UUID
    agreement_number: str
    agreement_date: date
    agreement_amount: Decimal
    created_at: datetime


class UncertifiedClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    claim_reference: str
    claim_amount: Decimal
    claim_date: date
    description: str | None
    status: str
    created_at: datetime


class BillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    bill_number: str
    bill_date: date
    bill_amount: Decimal
    status: str
    net_passed_amount: Decimal | None
    certified_bill_status: str
    certified_at: datetime | None
    created_at: datetime


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bill_id: UUID
    payment_reference: str
    certified_amount: Decimal
    certified_date: date
    created_at: datetime


class FinancialSummaryResponse(BaseModel):
    work_id: UUID
    sanction_amount: Decimal
    sanction_record_total: Decimal
    agreement_amount_total: Decimal
    bill_amount_total: Decimal
    net_passed_amount_total: Decimal
    certified_payment_total: Decimal
    pending_certified_payment: Decimal
    uncertified_claim_total: Decimal
    expenditure: Decimal
    financial_progress_percent: Decimal
