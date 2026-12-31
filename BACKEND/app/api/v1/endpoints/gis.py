from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.gis import (
    ConnectivityRequest,
    GISFeatureResponse,
    ImportResponse,
    LayerRequest,
    NearestRoadRequest,
    SpatialQueryRequest,
)
from app.security.authorization import AuthenticatedUser, require_permission
from app.services.gis import layer_features, nearest_road, spatial_query
from app.services.gis_import import import_file
from app.db.models import ImportRecord

router = APIRouter()


@router.post("/import", response_model=ImportResponse)
async def gis_import(
    target_entity: str,
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.import"))],
) -> ImportResponse:
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File exceeds 50 MB")
    try:
        record = import_file(
            db,
            content=content,
            filename=file.filename or "upload",
            target_entity=target_entity,
            actor_user_id=current.user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ImportResponse(
        import_id=record.id,
        status=record.status,
        source_format=record.source_format,
        target_entity=record.target_entity,
        rows_total=record.rows_total,
        rows_imported=record.rows_imported,
        rows_rejected=record.rows_rejected,
        errors=record.errors or [],
        summary=record.summary or {},
    )


@router.get("/import/{import_id}", response_model=ImportResponse)
def gis_import_history(
    import_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))],
) -> ImportResponse:
    record = db.get(ImportRecord, import_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Import record not found")
    return ImportResponse(
        import_id=record.id,
        status=record.status,
        source_format=record.source_format,
        target_entity=record.target_entity,
        rows_total=record.rows_total,
        rows_imported=record.rows_imported,
        rows_rejected=record.rows_rejected,
        errors=record.errors or [],
        summary=record.summary or {},
    )


@router.post("/layers", response_model=GISFeatureResponse)
def gis_layers(
    request: LayerRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))],
) -> GISFeatureResponse:
    return GISFeatureResponse.model_validate(
        layer_features(db, current.user, request), from_attributes=True
    )


@router.post("/spatial-query", response_model=GISFeatureResponse)
def gis_spatial_query(
    request: SpatialQueryRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))],
) -> GISFeatureResponse:
    try:
        result = spatial_query(db, current.user, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return GISFeatureResponse.model_validate(result, from_attributes=True)


@router.post("/export", response_model=GISFeatureResponse)
def gis_export(
    request: LayerRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.export"))],
) -> GISFeatureResponse:
    return GISFeatureResponse.model_validate(
        layer_features(db, current.user, request), from_attributes=True
    )


@router.post("/nearest-road")
def gis_nearest_road(
    request: NearestRoadRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))],
) -> dict:
    try:
        return nearest_road(db, request, current.user)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/connectivity")
def gis_connectivity(
    request: ConnectivityRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))],
) -> dict:
    habitation = db.get(__import__("app.db.models", fromlist=["Habitation"]).Habitation, request.habitation_id)
    if habitation is None:
        raise HTTPException(status_code=404, detail="Habitation not found")
    if habitation.geom is None:
        return {"connected": False, "reason": "Habitation has no geometry"}
    from geoalchemy2.shape import to_shape
    point = to_shape(habitation.geom)
    nearest = nearest_road(
        db,
        NearestRoadRequest(
            longitude=point.x,
            latitude=point.y,
            max_distance_meters=request.max_distance_meters,
            mandal_id=habitation.gram_panchayat.mandal_id,
        ),
        current.user,
    )
    return {
        "habitation_id": str(habitation.id),
        "connected": nearest["connected"],
        "distance_meters": nearest["distance_meters"],
        "road_id": nearest["road_id"],
    }
