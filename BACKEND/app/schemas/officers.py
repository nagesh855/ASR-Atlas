from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class OfficerCreate(BaseModel):
    user_id: UUID | None = None
    employee_code: str = Field(min_length=2, max_length=64)
    designation: str = Field(min_length=2, max_length=128)
    department_id: UUID | None = None


class OfficerUpdate(BaseModel):
    user_id: UUID | None = None
    designation: str | None = Field(default=None, min_length=2, max_length=128)
    department_id: UUID | None = None


class OfficerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None
    employee_code: str
    designation: str
    department_id: UUID | None
    created_at: datetime
    updated_at: datetime
