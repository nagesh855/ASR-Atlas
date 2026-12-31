from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ContractorCreate(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    registration_number: str | None = None
    mobile_number: str | None = None


class ContractorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    registration_number: str | None = None
    mobile_number: str | None = None


class ContractorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    registration_number: str | None
    mobile_number: str | None
    created_at: datetime
    updated_at: datetime
