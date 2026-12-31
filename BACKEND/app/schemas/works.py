from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ResponsibleOfficerCreate(BaseModel):
    officer_id: UUID
    responsibility_type: str = "responsible"


class WorkCreate(BaseModel):
    work_code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    mandal_id: UUID
    gram_panchayat_id: UUID | None = None
    habitation_id: UUID | None = None
    department_id: UUID
    grant_id: UUID | None = None
    assigned_officer_id: UUID | None = None
    work_type: str = Field(min_length=2, max_length=64)
    status: str = "planned"
    sanction_amount: Decimal = Field(default=Decimal("0"), ge=0)
    start_date: date | None = None
    expected_completion_date: date | None = None
    handover_status: str = "not_handed_over"
    responsible_officers: list[ResponsibleOfficerCreate] = Field(default_factory=list)


class WorkUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    mandal_id: UUID | None = None
    gram_panchayat_id: UUID | None = None
    habitation_id: UUID | None = None
    department_id: UUID | None = None
    grant_id: UUID | None = None
    assigned_officer_id: UUID | None = None
    work_type: str | None = Field(default=None, min_length=2, max_length=64)
    status: str | None = None
    sanction_amount: Decimal | None = Field(default=None, ge=0)
    start_date: date | None = None
    expected_completion_date: date | None = None
    handover_status: str | None = None
    responsible_officers: list[ResponsibleOfficerCreate] | None = None


class WorkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_code: str
    name: str
    mandal_id: UUID
    gram_panchayat_id: UUID | None
    habitation_id: UUID | None
    department_id: UUID
    grant_id: UUID | None
    assigned_officer_id: UUID | None
    work_type: str
    status: str
    sanction_amount: Decimal
    start_date: date | None
    expected_completion_date: date | None
    handover_status: str
    created_at: datetime
    updated_at: datetime


class WorkListResponse(BaseModel):
    items: list[WorkResponse]
    total: int
    skip: int
    limit: int


class WorkProgressCreate(BaseModel):
    progress_date: date
    physical_progress_percent: Decimal = Field(ge=0, le=100)
    physical_progress_description: str | None = None
    is_100_percent_complete: bool = False


class WorkProgressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    progress_date: date
    physical_progress_percent: Decimal
    physical_progress_description: str | None
    is_100_percent_complete: bool
    created_at: datetime


class WorkExtensionCreate(BaseModel):
    extension_reference: str = Field(min_length=2, max_length=128)
    original_expected_completion_date: date
    revised_expected_completion_date: date
    reason: str = Field(min_length=2)
    approved_by: str | None = None
    approved_at: datetime | None = None


class WorkExtensionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    extension_reference: str
    original_expected_completion_date: date
    revised_expected_completion_date: date
    reason: str
    approved_by: str | None
    approved_at: datetime | None


class WorkBottleneckCreate(BaseModel):
    bottleneck_type: str = Field(min_length=2, max_length=64)
    description: str = Field(min_length=2)
    status: str = "open"
    identified_at: datetime
    resolved_at: datetime | None = None


class WorkBottleneckResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    bottleneck_type: str
    description: str
    status: str
    identified_at: datetime
    resolved_at: datetime | None


class WorkActionCreate(BaseModel):
    action_owner_user_id: UUID | None = None
    action_owner_name: str | None = None
    action_description: str = Field(min_length=2)
    deadline: datetime
    status: str = "open"
    completed_at: datetime | None = None


class WorkActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    action_owner_user_id: UUID | None
    action_owner_name: str | None
    action_description: str
    deadline: datetime
    status: str
    completed_at: datetime | None
