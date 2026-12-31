from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DeviceInfo(BaseModel):
    platform: str = Field(min_length=2, max_length=32)
    device_name: str | None = Field(default=None, max_length=128)
    os_version: str | None = Field(default=None, max_length=64)
    app_version: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=128)


class InspectionSubmit(BaseModel):
    inspection_uuid: UUID
    work_id: UUID
    user_id: UUID
    device_uuid: UUID
    device_info: DeviceInfo
    device_timestamp: datetime
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    gps_accuracy_meters: float | None = Field(default=None, ge=0, le=10000)
    remarks: str | None = Field(default=None, max_length=5000)
    visible_progress: bool | None = None
    no_visible_progress_reason: str | None = Field(default=None, max_length=5000)
    image_checksum: str | None = Field(default=None, pattern="^[A-Fa-f0-9]{64}$")
    resubmission_of_inspection_id: UUID | None = None


class InspectionSyncRequest(InspectionSubmit):
    image_base64: str = Field(min_length=100)
    image_mime_type: str = Field(pattern="^(image/jpeg|image/png)$")
    image_filename: str = Field(min_length=1, max_length=255)


class InspectionSyncResponse(BaseModel):
    inspection_uuid: UUID
    status: str
    inspection_id: UUID | None = None
    sync_record_id: UUID | None = None
    server_receipt_at: datetime | None = None
    message: str
    conflict: bool = False


class InspectionImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    image_role: str
    original_filename: str | None
    image_mime_type: str | None
    image_size_bytes: int | None
    image_width: int | None
    image_height: int | None
    checksum: str | None
    captured_at: datetime
    device_timestamp: datetime | None


class InspectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    inspection_uuid: UUID
    work_id: UUID
    inspector_user_id: UUID
    device_uuid: UUID | None
    device_info: dict | None
    device_timestamp: datetime
    server_receipt_at: datetime
    inspection_date: datetime
    remarks: str | None
    visible_progress: bool | None
    no_visible_progress_reason: str | None
    gps_accuracy_meters: float | None
    source: str
    sync_status: str
    sync_error: str | None
    conflict_detected: bool
    images: list[InspectionImageResponse]


class InspectionListResponse(BaseModel):
    items: list[InspectionResponse]
    total: int
    skip: int
    limit: int


class DeviceRegisterRequest(BaseModel):
    device_uuid: UUID
    platform: str = Field(min_length=2, max_length=32)
    device_name: str | None = Field(default=None, max_length=128)
    push_token: str | None = None
    device_info: DeviceInfo


class DeviceRegisterResponse(BaseModel):
    id: UUID
    device_uuid: UUID
    platform: str
    device_name: str | None
    registered_at: datetime
    last_sync_at: datetime | None


class SyncStatusResponse(BaseModel):
    id: UUID
    request_uuid: UUID
    inspection_id: UUID | None
    entity_type: str
    operation: str
    status: str
    attempt_count: int
    last_attempt_at: datetime | None
    last_error: str | None
    server_receipt_at: datetime | None
    conflict_detected: bool
    synced_at: datetime | None
