from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class JurisdictionAssignmentCreate(BaseModel):
    scope_type: str = Field(pattern="^(district|mandal|gram_panchayat|habitation)$")
    jurisdiction_id: UUID | None = None
    mandal_id: UUID | None = None
    gram_panchayat_id: UUID | None = None
    habitation_id: UUID | None = None


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=128, pattern="^[A-Za-z0-9_.-]+$")
    email: EmailStr | None = None
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    mobile_number: str | None = Field(default=None, pattern=r"^\+?[0-9]{10,20}$")
    role_id: UUID
    is_active: bool = True
    jurisdiction_assignments: list[JurisdictionAssignmentCreate] = Field(default_factory=list)


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=12, max_length=128)
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    mobile_number: str | None = Field(default=None, pattern=r"^\+?[0-9]{10,20}$")
    role_id: UUID | None = None
    is_active: bool | None = None
    jurisdiction_assignments: list[JurisdictionAssignmentCreate] | None = None


class JurisdictionAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scope_type: str
    jurisdiction_id: UUID | None
    mandal_id: UUID | None
    gram_panchayat_id: UUID | None
    habitation_id: UUID | None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    email: EmailStr | None
    full_name: str
    mobile_number: str | None
    is_active: bool
    role_id: UUID
    role_code: str
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None
    jurisdiction_assignments: list[JurisdictionAssignmentResponse]


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    skip: int
    limit: int
