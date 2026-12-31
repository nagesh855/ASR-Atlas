from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AcceptRequest(BaseModel):
    reviewer_comments: str | None = Field(default=None, max_length=5000)


class ReturnRequest(BaseModel):
    return_reason: str = Field(min_length=2, max_length=5000)
    correction_deadline: datetime
    reviewer_comments: str | None = Field(default=None, max_length=5000)


class ReviewDecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    inspection_id: UUID
    comparison_id: UUID | None
    reviewer_user_id: UUID
    decision: str
    comments: str | None
    return_reason: str | None
    correction_deadline: datetime | None
    reviewer_comments: str | None
    review_status: str
    created_at: datetime


class AIComparisonSummary(BaseModel):
    id: UUID
    result_category: str
    explanation: str | None
    provider: str
    model_version: str | None
    comparison_at: datetime
    viewpoint_match: bool | None
    previous_image_id: UUID | None
    current_image_id: UUID


class ReviewDetailResponse(BaseModel):
    inspection_id: UUID
    inspection_uuid: UUID
    work_id: UUID
    inspector_user_id: UUID
    review_status: str
    correction_deadline: datetime | None
    accepted_at: datetime | None
    returned_at: datetime | None
    resubmission_of_inspection_id: UUID | None
    resubmission_count: int
    device_timestamp: datetime
    server_receipt_at: datetime
    remarks: str | None
    visible_progress: bool | None
    no_visible_progress_reason: str | None
    previous_inspection_id: UUID | None
    previous_inspection_uuid: UUID | None
    previous_device_timestamp: datetime | None
    ai_comparison: AIComparisonSummary | None
    decisions: list[ReviewDecisionResponse]


class ReviewListResponse(BaseModel):
    items: list[ReviewDetailResponse]
    total: int
    skip: int
    limit: int


class ReviewHistoryResponse(BaseModel):
    items: list[ReviewDecisionResponse]
    total: int
    skip: int
    limit: int
