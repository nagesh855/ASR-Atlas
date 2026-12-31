from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DepartmentCreate(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    created_at: datetime
    updated_at: datetime


class WaterJJMCreate(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    asset_type: str = Field(min_length=2, max_length=64)
    status: str = "active"
    mandal_id: UUID | None = None
    gram_panchayat_id: UUID | None = None
    habitation_id: UUID | None = None
    work_id: UUID | None = None
    properties: dict | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class WaterJJMUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    asset_type: str | None = Field(default=None, min_length=2, max_length=64)
    status: str | None = None
    mandal_id: UUID | None = None
    gram_panchayat_id: UUID | None = None
    habitation_id: UUID | None = None
    work_id: UUID | None = None
    properties: dict | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class WaterJJMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    asset_type: str
    status: str
    mandal_id: UUID | None
    gram_panchayat_id: UUID | None
    habitation_id: UUID | None
    work_id: UUID | None
    properties: dict | None
    created_at: datetime
    updated_at: datetime


class TrackingCreate(BaseModel):
    work_id: UUID
    device_uuid: UUID
    device_timestamp: datetime
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    gps_accuracy_meters: float | None = Field(default=None, ge=0, le=10000)
    source: str = "live"


class TrackingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    work_id: UUID
    device_uuid: UUID
    device_timestamp: datetime
    server_receipt_at: datetime
    gps_accuracy_meters: float | None
    source: str


class WeeklyCameraSubmit(BaseModel):
    work_id: UUID
    user_id: UUID
    device_uuid: UUID
    device_timestamp: datetime
    week_start: date
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    gps_accuracy_meters: float | None = Field(default=None, ge=0, le=10000)
    capture_source: str = Field(default="live_camera", pattern="^live_camera$")
    image_checksum: str | None = Field(default=None, pattern="^[A-Fa-f0-9]{64}$")


class WeeklyCameraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    user_id: UUID
    week_start: date
    device_uuid: UUID
    device_timestamp: datetime
    server_receipt_at: datetime
    capture_source: str
    storage_uri: str
    checksum: str
    image_mime_type: str
    image_size_bytes: int
    image_width: int
    image_height: int
    created_at: datetime


class SettingUpsert(BaseModel):
    key: str = Field(min_length=1, max_length=128)
    value: dict


class SettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    key: str
    value: dict
    created_at: datetime
    updated_at: datetime


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_user_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID | None
    old_values: dict | None
    new_values: dict | None
    ip_address: str | None
    created_at: datetime
