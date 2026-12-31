from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CompareRequest(BaseModel):
    inspection_id: UUID
    force: bool = False


class ImageValidationResponse(BaseModel):
    sha256: str
    width: int
    height: int
    blur_variance: float
    brightness: float
    contrast: float
    blur_ok: bool
    brightness_ok: bool
    contrast_ok: bool
    suitable: bool
    quality_score: float
    perceptual_hash: str


class AIComparisonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    inspection_id: UUID
    previous_image_id: UUID | None
    current_image_id: UUID
    result_category: str
    explanation: str | None
    provider: str
    model_version: str | None
    comparison_at: datetime
    quality_information: dict | None
    previous_sha256: str | None
    current_sha256: str | None
    viewpoint_match: bool | None
    viewpoint_distance_meters: float | None
    perceptual_hash_distance: int | None
    inspection_gap_days: int | None
    previous_signed_url: str | None = None
    current_signed_url: str | None = None
    review_decision: str | None = None


class AIHistoryResponse(BaseModel):
    items: list[AIComparisonResponse]
    total: int
    skip: int
    limit: int
