from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ImportResponse(BaseModel):
    import_id: UUID
    status: str
    source_format: str
    target_entity: str
    rows_total: int
    rows_imported: int
    rows_rejected: int
    errors: list[dict]
    summary: dict


class LayerRequest(BaseModel):
    layer: str = Field(
        pattern="^(mandals|gram_panchayats|habitations|roads|buildings|structures|works|source_records)$"
    )
    source_group: str | None = Field(default=None, max_length=40)
    source_layer: str | None = Field(default=None, max_length=128)
    mandal_id: UUID | None = None
    gram_panchayat_id: UUID | None = None
    habitation_id: UUID | None = None
    department_id: UUID | None = None
    grant_id: UUID | None = None
    contractor_id: UUID | None = None
    officer_id: UUID | None = None
    work_type: str | None = None
    work_status: str | None = None
    year: int | None = Field(default=None, ge=1900, le=2100)
    limit: int = Field(default=1000, ge=1, le=20000)


class SpatialQueryRequest(BaseModel):
    geometry: dict
    operation: str = Field(pattern="^(intersects|within|dwithin)$")
    layer: str = Field(pattern="^(roads|buildings|structures|habitations|works)$")
    distance_meters: float | None = Field(default=None, gt=0, le=100000)
    mandal_id: UUID | None = None
    limit: int = Field(default=1000, ge=1, le=10000)


class NearestRoadRequest(BaseModel):
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)
    mandal_id: UUID | None = None
    max_distance_meters: float = Field(default=5000, gt=0, le=100000)


class ConnectivityRequest(BaseModel):
    habitation_id: UUID
    max_distance_meters: float = Field(default=5000, gt=0, le=100000)


class GISFeatureResponse(BaseModel):
    type: str = "FeatureCollection"
    features: list[dict]
    count: int
    generated_at: datetime
